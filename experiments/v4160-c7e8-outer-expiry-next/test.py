"""Compile host candidates and compare selected observations with pinned RV32 interpreter."""
import hashlib
import itertools
import re
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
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
    a,b,c,d,e,f,g,change,byte2,outer2,ret8202 = case
    record = bytes([0x31,0x42,byte2,0x64,0x75,0x86,0x97,0xa8,0xb9,0xca,0xdb,0xec])
    require(g == 0x77, 'oracle initial gp284 must be 0x77')
    outer = bytes([0x11,0x22,outer2,0x44,0x55,0x66,0x77,0x88,0x99,0xaa,0xbb,0xcc])
    result = snapshot_run(image, (a,b,c,d,e,f), record, None if change < 0 else change, outer_record=outer, ret8202=ret8202)
    ret, enabled, config, index, count, out, gp, events = result
    tokens = []
    for name, value, snapshot in events:
        state_token = '@' + ','.join(map(str, snapshot))
        if name == 'synthetic 82a8':
            x,y,ptr,data = value
            require(ptr in (oracle.SP - 60, oracle.SP - 28), 'guest copy pointer')
            tokens += ['copyargs:%d,%d' % (x,y), 'copy:' + data.hex(), state_token]
        elif name == 'synthetic fa7c':
            ptr,data = value
            require(ptr == oracle.SP - 28, 'guest outer consumer pointer')
            tokens += ['outerconsume:' + data.hex(), state_token]
        elif name == 'synthetic 12a08':
            ptr,data = value
            require(ptr == oracle.SP - 60, 'guest consumer pointer')
            tokens += ['consume:' + data.hex(), state_token]
        else:
            tokens.append('%s:%d%s' % (name.replace(' ', ''), value, state_token))
    return tokens, (ret,enabled,config,index,count,out,gp)


def compare(exe, cases, expectations, fail_on_mismatch, ignore_snapshots=False):
    data = ''.join(' '.join(map(str, case)) + '\n' for case in cases)
    proc = subprocess.run([str(exe)], input=data, capture_output=True, text=True, check=True)
    lines = proc.stdout.splitlines()
    require(len(lines) == len(cases), 'wrong result count')
    mismatches = []
    for case, line, want in zip(cases, lines, expectations):
        events, state = line.split('|')
        actual = (events.split(), tuple(map(int, state.split())))
        if ignore_snapshots:
            strip = lambda tokens: [re.sub(r'@.*', '', t) for t in tokens if not t.startswith('@')]
            actual = (strip(actual[0]), actual[1])
            want = (strip(want[0]), want[1])
        if actual != want:
            if fail_on_mismatch:
                raise RuntimeError('case %r: host %r != oracle %r' % (case, actual, want))
            mismatches.append(case)
    return mismatches


def main():
    image = oracle.BIN.read_bytes()
    require(hashlib.sha256(image).hexdigest() == oracle.SHA, 'firmware SHA-256 mismatch')
    cases = []
    for enabled, secondary, config, index, count, byte2, outer2, ret, change in itertools.product(
            (0,1), (0,1), (0,4,5,7,255), (0,1,2,255), (0,1,2,255),
            (0,1,255), (0,1,255), (0,1), (-1,0,4)):
        cases.append((enabled,secondary,config,index,count,165,119,change,byte2,outer2,ret))
    expectations = [expected(image, case) for case in cases]
    source = (HERE / 'model.c').read_text(encoding='utf-8')
    mutations = {
        'inverted return': ('!h->call8202(h->context, s)', 'h->call8202(h->context, s)'),
        'inverted outer gate': ('if (outer[2])', 'if (!outer[2])'),
        'inverted nested gate': ('if (record[2])', 'if (!record[2])'),
        'missing outer store': ('s->gp284 = (uint8_t)(next ? 2 : 1);', '(void)next;'),
        'missing outer consumer': ('h->consumefa7c(h->context, outer);', '(void)outer;'),
        'swap outer fixture': ('h->copy82a8(h->context, 0, 1, 8, outer);', 'h->copy82a8(h->context, 1, 1, 8, outer);'),
        'cached config': ('if ((s->config & 4u) && !h->call8202(h->context, s)) {', 'unsigned cached = s->config;\n    if ((s->config & 4u) && !h->call8202(h->context, s)) {'),
        'reordered outer store': ('s->gp284 = (uint8_t)(next ? 2 : 1); emit(h, "gp284", s->gp284);\n            h->consumefa7c(h->context, outer);', 'emit(h, "gp284", next ? 2 : 1);\n            h->consumefa7c(h->context, outer);\n            s->gp284 = (uint8_t)(next ? 2 : 1);'),
        'alternate outer pointer': ('h->consumefa7c(h->context, outer);', '{ uint8_t alt[12]; unsigned i; for (i = 0; i < 12; ++i) alt[i] = outer[i]; h->consumefa7c(h->context, alt); }'),
        'alternate nested pointer': ('h->consume12a08(h->context, record);', '{ uint8_t alt[12]; unsigned i; for (i = 0; i < 12; ++i) alt[i] = record[i]; h->consume12a08(h->context, alt); }'),
        'missing nested enable': ('s->enabled = 0; emit(h, "enable", 0);', 'emit(h, "enable", 0);'),
        'missing nested gp': ('s->gp284 = 0; emit(h, "gp284", 0);', 'emit(h, "gp284", 0);'),
    }
    with tempfile.TemporaryDirectory(prefix='expiry-c-') as tmp:
        directory = Path(tmp)
        for cpp in (False, True):
            exe = build(directory, source, cpp)
            compare(exe, cases, expectations, True)
            i = next(i for i, (tokens, _) in enumerate(expectations) if any('@' in t for t in tokens))
            tokens, state = expectations[i]
            corrupted = ([re.sub(r'@([^,]+)', '@999', t, count=1) if '@' in t else t for t in tokens], state)
            require(compare(exe, cases[i:i+1], [corrupted], False), 'snapshot corruption escaped')
            require(not compare(exe, cases[i:i+1], [corrupted], False, True), 'corruption changed events or state')
            print('PASS: %s snapshot corruption control' % ('C++17' if cpp else 'C11'))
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
                if name == 'reordered outer store':
                    require(not compare(exe, cases, expectations, False, True), 'reorder changed events or final state')
                print('PASS: %s %s rejected (%d mismatches)' % ('C++17' if cpp else 'C11', name, len(mismatches)))
            # Exercise each consumer with no pending copy (including NULL), and
            # with NULL after a copy. Require the explicit rejection marker.
            for label, copy, consumer, buffer in (
                    ('outer', 'h->copy82a8(h->context, 0, 1, 8, outer);', 'consumefa7c', 'outer'),
                    ('nested', 'h->copy82a8(h->context, 1, 1, 8, record);', 'consume12a08', 'record')):
                for kind, old, new in (
                        ('no copy', copy, 'h->%s(h->context, %s); %s' % (consumer, buffer, copy)),
                        ('no copy null', copy, 'h->%s(h->context, NULL); %s' % (consumer, copy)),
                        ('pending null', 'h->%s(h->context, %s);' % (consumer, buffer),
                         'h->%s(h->context, NULL);' % consumer),
                        ('cross consumer', 'h->%s(h->context, %s);' % (consumer, buffer),
                         'h->%s(h->context, %s);' %
                         ('consume12a08' if label == 'outer' else 'consumefa7c', buffer))):
                    require(source.count(old) == 1, 'consumer control anchor ' + label + ' ' + kind)
                    exe = build(directory, source.replace(old, new), cpp)
                    case = (1, 0, 4, 1, 1, 165, 119, -1, 1, 1, 0)
                    proc = subprocess.run([str(exe)], input=' '.join(map(str, case)) + '\n',
                                          capture_output=True, text=True, check=True)
                    require('wrongpointer:1@' in proc.stdout, label + ' ' + kind + ' not rejected')
                    print('PASS: %s %s %s rejected' % ('C++17' if cpp else 'C11', label, kind))


if __name__ == '__main__':
    main()
