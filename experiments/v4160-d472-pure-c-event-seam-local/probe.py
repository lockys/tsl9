#!/usr/bin/env python3
"""Offline, bounded ET_REL caller seam; never execute target code."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PINS = {
 'experiments/v4160-d472-event-alias-reloc-local/probe.py': '09bdc1eb58e7ce7b774edf5393c2cd03283653d12a370c1dac9b72d150a80b5e',
 'experiments/v4160-d472-unit-split-local/probe.py': '3188981f7e9e8d1ac7b492165d9852204af7c987f8369d0c83e311079bed3658',
 'experiments/v4160-d472-codemodel-local/probe.py': '4f604c54f131cf85f3c090f053037854d75ad10c4bfb0aa722901fb0e4de7d96',
 'experiments/v4160-d472-split-reloc-link-local/combined.py': '9ed692af70fd9155d262c03fefbbcef11ea2555794f0d943445a1d26d9d93c7c',
}
def need(ok, message):
    if not ok: raise ValueError(message)

def load(path):
    raw = (ROOT / path).read_bytes()
    need(hashlib.sha256(raw).hexdigest() == PINS[path], 'module hash mismatch: ' + path)
    module = types.ModuleType('pinned'); module.__file__ = str(ROOT / path)
    exec(compile(raw, module.__file__, 'exec'), module.__dict__)
    return module

def initialize():
    global event, split, model, combined
    event, split, model, combined = (load(p) for p in PINS)

def digest_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def tool_environment(tmp):
    env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
    env.update(TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp))
    return env

def run_command(args, cwd, env, commands):
    argv = [str(x) for x in args]
    p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
    commands.append({'argv': argv, 'cwd': str(cwd), 'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr})
    need(p.returncode == 0, 'command failed: '+repr(args)+'\n'+p.stdout+p.stderr)

def checked_dependencies(text, path, resource):
    paths = event.dependency_paths(text, [path, resource])
    need({str(Path(p).resolve()).lower() for p in paths} == {str(p.resolve()).lower() for p in (path, resource)}, 'unexpected dependency closure')
    return [{'path': str(Path(p).resolve()), 'sha256': digest_file(p)} for p in paths]

def identity(e, s):
    return {**{k: s[k] for k in ('index','name','section','value','size','info','other')},
            'section_name': e.sections[s['section']]['name']}

def relocation_evidence(e, r, ref, word):
    caller = event.symbol(e, event.CALLER)
    target = event.symbol(e, event.TARGET)
    return {'caller': identity(e, caller), 'offset': r['offset'], 'type': r['type'],
            'addend': r['addend'], 'referenced_symbol': identity(e, ref),
            'effective_target': {'section': ref['section'], 'section_name': e.sections[ref['section']]['name'],
                                 'value': ref['value'] + r['addend']},
            'bytes': word.to_bytes(4, 'little').hex()}, identity(e, target)

def candidate(e):
    need(e.header[0] == 1 and not e.program_headers, 'not ET_REL')
    s = event.symbol(e, event.TARGET)
    need((s['info'], s['other'], s['value']) == (0x12, 0, 0), 'candidate provider identity')
    sec = e.section(combined.SECTION)
    need(s['section'] == sec['index'] and s['size'] == sec['size'], 'candidate provider section')
    need(tuple(sec[k] for k in ('type','flags','size','align','entsize','address','link','info')) == combined.EXPECTED_METADATA, 'candidate section metadata')
    need(e.data(sec) == combined.EXPECTED_BYTES, 'candidate section bytes')
    w = event.symbol(e, 'witness')
    need((w['section'],w['value'],w['size'],w['info'],w['other']) == (0,0,0,0x10,2), 'witness identity')
    rs = [r for r in e.relocations if r['section'] == sec['index']]
    need([(r['offset'],r['type'],r['addend'],r['symbol']) for r in rs] == [(0,26,0,w['index']),(4,27,0,w['index'])], 'candidate witness relocations')
    return [{'offset':r['offset'],'type':r['type'],'addend':r['addend'],'symbol':'witness'} for r in rs]

def mappings(e):
    rows = []
    for s in e.symbols:
        if not s['name'].startswith(('$x.', '$d.')): continue
        i = s['section']
        need(i in (0, 0xfff1) or 0 < i < len(e.sections), 'mapping owner bound')
        owner = 'UND' if i == 0 else 'ABS' if i == 0xfff1 else e.sections[i]['name']
        refs = [{'section':e.sections[r['section']]['name'],'offset':r['offset'],'type':r['type'],'addend':r['addend']} for r in e.relocations if r['symbol'] == s['index']]
        rows.append({**{k:s[k] for k in ('index','name','section','value','size','info','other')},'owner':owner,'references':refs})
    return rows

def main():
    need(len(sys.argv) == 1, 'no arguments')
    initialize()
    event.check_pins()
    raw, leaf_flags, ELF = split.inputs()
    manifest = json.loads((ROOT / event.MAN).read_bytes())
    for name, path, profile, regs in [('state-events',event.EVENT,'ring-bank',[1,2,3,4,5,7,8,9,*range(18,28),29,30,31]), ('state-leaf-reads',event.LEAF,'queue-consumer-a0-a5',[*range(1,10),*range(16,32)])]:
        need([u for u in manifest['native_units'] if u.get('name') == name or u.get('curated_unit') == path] == [{'curated_unit':path,'name':name,'profile':profile}], 'unit selection')
        need([f for f in manifest['files'] if f.get('destination') == path] == [{'destination':path,'sha256':event.PINS[path]}], 'manifest source')
        need(manifest['code_profiles'][profile]['c'] == event.flags(regs, False), 'C profile flags')
    need(json.loads((ROOT / event.LAY).read_bytes())['candidate_aliases'].get(event.ALIAS) == event.TARGET, 'alias map')
    source = model.CANDIDATE.read_bytes()
    need(model.digest(source) == model.PINS[model.CANDIDATE], 'candidate hash')
    need(source.count(b'uint32_t leaf(void)') == 1 and source.count(b'section(".leaf")') == 1, 'candidate shape')
    source = source.replace(b'uint32_t leaf(void)', ('uint32_t '+event.TARGET+'(void)').encode()).replace(b'section(".leaf")', ('section("'+combined.SECTION+'")').encode())
    with tempfile.TemporaryDirectory(prefix='seam-', dir=HERE) as tmp:
        d = Path(tmp); env = tool_environment(tmp)
        commands, dependencies = [], []
        def command(args):
            run_command(args, d, env, commands)
        for tool in (event.CLANG, event.LD): command([tool, '--version'])
        (d/'split.c').write_bytes(split.split(raw)); (d/'candidate.c').write_bytes(source)
        objs = [d/(n+'.o') for n in ('event','split','candidate')]
        for path, flags, obj in [(ROOT/event.EVENT,manifest['code_profiles']['ring-bank']['c'],objs[0]),(d/'split.c',leaf_flags['c'],objs[1]),(d/'candidate.c',leaf_flags['c'],objs[2])]:
            dep = obj.with_suffix('.d')
            command([event.CLANG,*flags,'-c','-MD','-MF',dep,'-MT','unit.o',path,'-o',obj])
            dependencies.append(checked_dependencies(dep.read_text(), path, event.RESOURCE))
        ev, sp, ca = [ELF(p.read_bytes()) for p in objs]
        event.original(ev); need(not any(s['name'] == event.TARGET for s in sp.symbols), 'split provider present'); candidate(ca)
        un, out, wrong = (d/n for n in ('un.o','out.o','wrong.o'))
        command([event.LD,'-m','elf32lriscv','-r','--no-relax',*objs,'-o',un])
        ue = ELF(un.read_bytes()); event.original(ue); candidate(ue)
        command([event.LD,'-r','--no-relax','--defsym='+event.ALIAS+'='+event.TARGET,un,'-o',out])
        final = ELF(out.read_bytes()); r, ref, word = event.linked(final); witness = candidate(final)
        controls = []
        missing = ELF(out.read_bytes()); event.symbol(missing,event.TARGET)['section'] = 0
        controls.append(event.negative('absent-candidate','provider not defined global',lambda: event.linked(missing)))
        command([event.LD,'-r','--no-relax','--defsym='+event.ALIAS+'='+event.CALLER,un,'-o',wrong])
        controls.append(event.negative('wrong-alias','alias/provider mismatch',lambda: event.linked(ELF(wrong.read_bytes()))))
        for mode in ('deleted-JAL','type-mutated-JAL'):
            mutant = ELF(out.read_bytes()); mr, _, _ = event.linked(mutant)
            if mode == 'deleted-JAL': mutant.relocations.remove(mr)
            else: mr['type'] = 18
            controls.append(event.negative(mode,'caller JAL relocation count',lambda: event.linked(mutant)))
        mutant = ELF(out.read_bytes()); sec = mutant.section(combined.SECTION)
        next(x for x in mutant.relocations if x['section'] == sec['index'] and x['offset'] == 0)['type'] = 27
        controls.append(event.negative('changed-witness-relocation','candidate witness relocations',lambda: candidate(mutant)))
        relocation, provider = relocation_evidence(final, r, ref, word)
        pinned = {str(ROOT / p): {'observed_sha256': digest_file(ROOT / p), 'expected_sha256': h} for p, h in {**PINS, **event.PINS}.items()}
        pinned[str(model.CANDIDATE)] = {'observed_sha256': digest_file(model.CANDIDATE), 'expected_sha256': model.PINS[model.CANDIDATE]}
        artifacts = {str(p): digest_file(p) for p in [d/'split.c', d/'candidate.c', *objs, un, out, wrong]}
        provenance = {'probe': {'path': str(Path(__file__).resolve()), 'sha256': digest_file(__file__)},
                      'pinned_inputs': pinned, 'generated_sha256': artifacts, 'dependencies': dependencies,
                      'commands': commands, 'environment': env, 'python': sys.version, 'optimization': sys.flags.optimize}
        result = {'status':'BOUNDED_SEAM_OBSERVED','retained_projection':'UNPROVEN_FAIL_CLOSED','linked_sha256':digest_file(out), 'caller_relocation':relocation,'provider':provider,'witness_relocations':witness,'undefined':sorted(s['name'] for s in final.symbols if s['section'] == 0 and s['name']),'negative_controls':controls,'mapping_inventory':{name:mappings(obj) for name,obj in [('event',ev),('split',sp),('candidate',ca),('unaliased',ue),('linked',final)]}, 'provenance':provenance}
        need((d/'split.c').read_bytes() == split.split(raw) and (d/'candidate.c').read_bytes() == source, 'temporary source changed')
        need(model.digest(model.CANDIDATE.read_bytes()) == model.PINS[model.CANDIDATE], 'candidate changed')
        event.check_pins(); split.inputs()
        for group in dependencies:
            for item in group: need(digest_file(item['path']) == item['sha256'], 'dependency changed: ' + item['path'])
        for p in PINS: load(p)
        return result

if __name__ == '__main__':
    try: print(json.dumps(main(), indent=2))
    except Exception as exc:
        print(json.dumps({'status':'ERROR_FAIL_CLOSED','error_type':type(exc).__name__,'error':str(exc)}), file=sys.stderr)
        sys.exit(1)
