"""Compile host candidates and compare selected observations with pinned RV32 interpreter."""
import hashlib
import itertools
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'v4160-c7e8-expiry-next'))
import oracle

# Add observation only to an in-memory copy of the interpreter: read guest RAM at
# each existing event, independently of the event's supplied name and value.
_oracle_source = Path(oracle.__file__).read_text(encoding='utf-8')
_anchor = '        events.append((kind, value))'
if _oracle_source.count(_anchor) != 1:
    raise RuntimeError('oracle snapshot anchor changed')
_instrumented = _oracle_source.replace(_anchor, '''        events.append((kind, value, (ram[0x2000bf26], ram[CFG + 1],
                                    ram[INDEX], ram[COUNT], ram[OUT], ram[GP + 284])))''')
_oracle_namespace = dict(vars(oracle))
exec(compile(_instrumented, oracle.__file__, 'exec'), _oracle_namespace)
snapshot_run = _oracle_namespace['run']

VCVARS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def build(directory, source, cpp):
    (directory / 'model.c').write_text(source, encoding='utf-8')
    (directory / 'model.h').write_bytes((HERE / 'model.h').read_bytes())
    (directory / 'driver.c').write_bytes((HERE / 'driver.c').read_bytes())
    mode = '/TP /std:c++17' if cpp else '/TC /std:c11'
    cmd = 'call "{}" >nul && cd /d "{}" && cl /nologo /W4 /WX /D_CRT_SECURE_NO_WARNINGS {} model.c driver.c /Fe:model.exe'.format(VCVARS, directory, mode)
    batch = directory / 'build.cmd'
    batch.write_text('@echo off\n' + cmd + '\n', encoding='utf-8')
    result = subprocess.run(['cmd', '/d', '/c', str(batch)], capture_output=True)
    require(result.returncode == 0, 'compiler failed: ' + (result.stdout + result.stderr).decode(errors='replace'))
    return directory / 'model.exe'


def expected(image, case):
    a,b,c,d,e,f,g,change,byte2 = case
    record = bytes([0x31,0x42,byte2,0x64,0x75,0x86,0x97,0xa8,0xb9,0xca,0xdb,0xec])
    require(g == 0x77, 'oracle initial gp284 must be 0x77')
    result = snapshot_run(image, (a,b,c,d,e,f), record, None if change < 0 else change)
    ret, enabled, config, index, count, out, gp, events = result
    tokens = []
    for name, value, snapshot in events:
        state_token = '@' + ','.join(map(str, snapshot))
        if name == 'synthetic 82a8':
            x,y,ptr,data = value
            require(ptr == oracle.SP - 60, 'guest copy pointer')
            tokens += ['copyargs:%d,%d' % (x,y), 'copy:' + data.hex(), state_token]
        elif name == 'synthetic 12a08':
            ptr,data = value
            require(ptr == oracle.SP - 60, 'guest consumer pointer')
            tokens += ['consume:' + data.hex(), state_token]
        else:
            tokens.append('%s:%d%s' % (name.replace(' ', ''), value, state_token))
    return tokens, (ret,enabled,config,index,count,out,gp)


def compare(exe, cases, expectations, fail_on_mismatch):
    data = ''.join(' '.join(map(str, case)) + '\n' for case in cases)
    proc = subprocess.run([str(exe)], input=data, capture_output=True, text=True, check=True)
    lines = proc.stdout.splitlines()
    require(len(lines) == len(cases), 'wrong result count')
    mismatches = []
    for case, line, want in zip(cases, lines, expectations):
        events, state = line.split('|')
        actual = (events.split(), tuple(map(int, state.split())))
        if actual != want:
            if fail_on_mismatch:
                raise RuntimeError('case %r: host %r != oracle %r' % (case, actual, want))
            mismatches.append(case)
    return mismatches


def main():
    image = oracle.BIN.read_bytes()
    require(hashlib.sha256(image).hexdigest() == oracle.SHA, 'firmware SHA-256 mismatch')
    cases = []
    for enabled, secondary, config, index, count, byte2 in itertools.product(
            (0,1,2), (0,1), (0,1,2,3,4,5,6,7,252,255),
            (0,1,2,254,255), (0,1,2,255), (0,1,255)):
        cases.append((enabled,secondary,config,index,count,165,119,-1,byte2))
        if config & 4:
            for change in (0,4):
                cases.append((enabled,secondary,config,index,count,165,119,change,byte2))
    expectations = [expected(image, case) for case in cases]
    source = (HERE / 'model.c').read_text(encoding='utf-8')
    mutations = {
        'missing enable store': ('s->enabled = 0; emit(h, "enable", 0);', 'emit(h, "enable", 0);'),
        'missing gp284 store': ('s->gp284 = 0; emit(h, "gp284", 0);', 'emit(h, "gp284", 0);'),
        'missing countdown store': ('--s->countdown; emit(h, "count", s->countdown);', 'emit(h, "count", s->countdown - 1u);'),
        'missing output store': ('s->out = 1; emit(h, "out", 1);\n    return next', 'emit(h, "out", 1);\n    return next'),
        'inverse record test': ('if (record[2]) h->consume12a08', 'if (!record[2]) h->consume12a08'),
        'delayed enable store': ('s->enabled = 0; emit(h, "enable", 0);\n            emit(h, "faf8", 0);', 'emit(h, "enable", 0);\n            emit(h, "faf8", 0);\n            s->enabled = 0;'),
        'reordered gp284 store': ('s->enabled = 0; emit(h, "enable", 0);\n            emit(h, "faf8", 0);\n            s->gp284 = 0; emit(h, "gp284", 0);', 's->gp284 = 0; s->enabled = 0; emit(h, "enable", 0);\n            emit(h, "faf8", 0);\n            emit(h, "gp284", 0);'),
        'delayed index store': ('s->index = (uint8_t)next; emit(h, "index", next);\n    if (s->config & 4u) h->call8202(h->context, s);', 'emit(h, "index", next);\n    if (s->config & 4u) h->call8202(h->context, s);\n    s->index = (uint8_t)next;'),
        'missing disabled output store': ('s->out = 1; emit(h, "out", 1);\n        return 1;', 'emit(h, "out", 1);\n        return 1;'),
        'cached config': ('if (s->config & 4u) h->call8202(h->context, s);', 'unsigned cached = s->config;\n    if (s->config & 4u) h->call8202(h->context, s);'),
    }
    with tempfile.TemporaryDirectory(prefix='expiry-c-') as tmp:
        directory = Path(tmp)
        for cpp in (False, True):
            exe = build(directory, source, cpp)
            compare(exe, cases, expectations, True)
            print('PASS: %s %d differential scenarios' % ('C++17' if cpp else 'C11', len(cases)))
            for name, (old,new) in mutations.items():
                require(source.count(old) == 1, 'mutation anchor ' + name)
                mutated = source.replace(old,new)
                if name == 'cached config':
                    nested = 'if (s->config & 4u) {\n                h->copy82a8'
                    require(mutated.count(nested) == 1, 'mutation anchor cached config nested')
                    mutated = mutated.replace(nested, 'if (cached & 4u) {\n                h->copy82a8')
                exe = build(directory, mutated, cpp)
                mismatches = compare(exe, cases, expectations, False)
                require(bool(mismatches), 'mutation escaped: ' + name)
                print('PASS: %s %s rejected (%d mismatches)' % ('C++17' if cpp else 'C11', name, len(mismatches)))


if __name__ == '__main__':
    main()
