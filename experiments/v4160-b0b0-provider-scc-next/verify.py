#!/usr/bin/env python3
"""Offline extension of the pinned 17-unit replay. Never execute target output."""
import contextlib, hashlib, io, json, os, re, subprocess, sys, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREV = ROOT/'experiments/v4160-b0b0-next-real-providers'
PINS = {
    'verify.py': 'aab98b6aca8aad6348673fbc9f94f60fc19313975c8c9487d7ebb59c22fea02e',
    'evidence.json': '8a5402b15f28a0e6574fe527beaa37bd2cfcd24c3292bb9c690f21a39b9729ed',
    'pins.json': '5952a90e228e1599ffbd399598cc653db50f28116ed99ca39b83fda1e896ccbc',
    'scan-pins.json': '23b042a13b510b66d0a852526a7a8a1dfa239fe0ab589943207366dc990a3b8b',
}
EVIDENCE_SHA = '92c301c7c9948ba45de632dace3dfdb382adc67f48f75695c57b28ec03bbbfbf'
CLOSURE = ROOT/'experiments/v4160-b0b0-providers-closure-next'
CLOSURE_PINS = {'verify.py':'fa61b0b209eed6bcb2993f77dfb5e37b8e27303344e6ab75de8db00fb13427e5',
                'evidence.json':'14db1b3a8ebb02aba3a633a942b82b927ea0bacf143d86b2b56f3f37d2ab5435'}
EXTRA = [
    ('src/native/receive/queue_small_providers.c', '40fe794b59002d80057b0e4f70d3b0e51f528378bd5de6ca5cf81600411b7a13'),
    ('src/native/receive/state_output_dependencies.c', 'd943aab366225ca45fa67cc3f1759266526331c2a09ef3080f96789541a683a3'),
    ('src/native/receive/callback_flow.c', '6b0665e8e98736e6cc4726961be911dd60be4d73a45c497397f881b9abd6d13e'),
    ('src/native/receive/callback_gate_family.c', 'fb52eaa4968287db1f723917e6136f672ab1d85cff6b81c7254dee71eb6e1c0b'),
    ('src/native/receive/fill_provider.c', 'f0581a4eb5590f7fd393cb2020d595de0f563aa16922720ac52517895381fab0'),
]

def need(ok, message):
    if not ok: raise ValueError(message)

def pin(path, sha):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == sha, 'identity')
    return raw

def load_previous():
    raws = {name: pin(PREV/name, sha) for name, sha in PINS.items()}
    original = raws['verify.py'].decode('utf8')
    # Exact, unique hooks in the hashed verifier; all original replay checks remain.
    hooks = [
        ("            stages=[]; ever_introduced=set()", "            observe(locals(), 'baseline')\n            stages=[]; ever_introduced=set()"),
        ("                stages.append(row)", "                need(row['status']=='linked', 'prior stage duplicate')\n                observe(locals(), 'stage')\n                stages.append(row)"),
        ("            fail=checked_link(raw_inputs(objects)+[(current,current_sha)]", "            extend(locals())\n            fail=checked_link(raw_inputs(objects)+[(current,current_sha)]"),
    ]
    for old, new in hooks:
        need(original.count(old) == 1, 'hook identity')
        original = original.replace(old, new, 1)
    p = types.ModuleType('pinned_previous'); p.__file__ = str(PREV/'verify.py')
    exec(compile(original, 'pinned_previous.py', 'exec'), p.__dict__)
    return p, json.loads(raws['evidence.json'])

def run():
    p, expected = load_previous()
    closure = {name:pin(CLOSURE/name, sha) for name,sha in CLOSURE_PINS.items()}
    closure_expected = json.loads(closure['evidence.json'])
    pin(HERE/'verify.py', SELF_SHA)
    pin(HERE/'evidence.json', EVIDENCE_SHA)
    for path, sha in EXTRA: pin(ROOT/path, sha)
    # Prior preflight reads only its own snapshots, but temporary files go here.
    prior_preflight = p.preflight
    def preflight():
        for name, sha in PINS.items(): pin(PREV/name, sha)
        for name, sha in CLOSURE_PINS.items(): pin(CLOSURE/name, sha)
        pin(HERE/'verify.py', SELF_SHA)
        pin(HERE/'evidence.json', EVIDENCE_SHA)
        pin(HERE/'pins.json', PINS['pins.json'])
        for path, sha in EXTRA: pin(ROOT/path, sha)
        p.HERE = PREV
        try:
            result = prior_preflight()
            result[0].HERE = HERE
            return result
        finally: p.HERE = HERE
    p.preflight = preflight
    p.HERE = HERE
    # run() guards HERE/pins.json across every subprocess. This byte-for-byte
    # copy is separately checked against the literal previous pin.
    pin(HERE/'pins.json', PINS['pins.json'])
    counts = {'c': [], 'cpp': []}
    additions = {'c': [], 'cpp': []}
    def strict(state, current, current_sha, objects, before, label):
        v, d, env = state['v'], state['d'], state['env']
        checks = state['raw_inputs'](objects)+[(current,current_sha)]
        out = d/('strict-'+label+'.elf')
        proc = p.checked_link(checks, lambda: v.invoke(v.LLD, v.PINS['lld'],
            ['--no-relax','--error-limit=0','-e',v.NAME,current,'-o',out],d,env,False))
        found = p.diagnostics(proc, 'undefined', d, [current.name], before)
        return {'label':label,'input_sha256':current_sha,'exit':proc.returncode,
                'undefined':sorted(before),'diagnostic_symbols':found,
                'input_relocations':p.relocations([(a,c) for a,b,c in objects],before)}
    def observe(state, phase):
        label = 'baseline' if phase == 'baseline' else 'prior-%02d' % (state['i']+1)
        counts[state['mode']].append(strict(state,state['current'],state['current_sha'],state['objects'],state['before'],label))
    def extend(state):
        v, d, env = state['v'], state['d'], state['env']
        objects = list(state['objects']); before = set(state['before'])
        current, current_sha = state['current'], state['current_sha']
        build, units, files = state['build'], state['units'], state['files']
        hashes = state['hashes']
        for index, (path, sha) in enumerate(EXTRA):
            need(path in units and files[path] == sha, 'manifest membership')
            src = pin(ROOT/path,sha)
            label = Path(path).stem
            obj, elf = state['compile_unit'](label,src,build['code_profiles'][units[path]['profile']][state['mode']])
            hashes[label] = hashlib.sha256(elf.raw).hexdigest()
            defs = p.definition_records(label,elf); own = p.undefined(elf)
            need(before.intersection(defs), 'provider does not resolve prior undefined')
            allobjects = objects+[(label,obj,elf)]
            out = d/('extra%d.o'%index)
            proc = p.checked_link(state['raw_inputs'](allobjects)+[(current,current_sha)], lambda: v.invoke(
                v.LLD,v.PINS['lld'],['-r','--no-relax','--error-limit=0',current,obj,'-o',out],d,env))
            need(proc.stdout==b'' and proc.stderr==b'', 'partial diagnostics')
            stage = state['ELF'](out); out_sha=hashlib.sha256(stage.raw).hexdigest()
            need(p.object_sha(out)==out_sha, 'stage identity')
            after = p.undefined(stage)
            need(after == (before | own)-set(p.definitions(stage)), 'undefined accounting')
            # Actual missing control: omit this object from a full raw-input partial
            # link, then verify strict diagnostics and all original relocations.
            missing = d/('missing-extra%d.o'%index)
            m = p.checked_link(state['raw_inputs'](objects)+[(current,current_sha)], lambda: v.invoke(
                v.LLD,v.PINS['lld'],['-r','--no-relax',*[x[1] for x in objects],'-o',missing],d,env))
            need(m.stdout==b'' and m.stderr==b'', 'missing partial diagnostics')
            missing_elf=state['ELF'](missing); missing_sha=hashlib.sha256(missing_elf.raw).hexdigest()
            need(p.undefined(missing_elf)==before, 'missing inventory')
            missing_strict=strict(state,missing,missing_sha,objects,before,'missing-%d'%index)
            strong=sorted(n for n, rs in defs.items() if any(r['binding']=='strong' for r in rs))
            need(strong, 'no strong definitions')
            dup=p.checked_link([(obj,hashes[label])],lambda: subprocess.run(
                [str(v.LLD),'-r','--error-limit=0',str(obj),str(obj),'-o',str(d/'duplicate-extra.o')],
                cwd=d,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120))
            duplicate=p.diagnostics(dup,'duplicate',d,[obj.name],strong)
            row={'source':path,'source_sha256':sha,'profile':units[path]['profile'],
                 'flags':build['code_profiles'][units[path]['profile']][state['mode']],
                 'object_sha256':hashes[label], 'input_objects_sha256':{a:hashes[a] for a,b,c in allobjects},
                 'cumulative_input_sha256':current_sha,'stage_sha256':out_sha,
                 'definition_records':defs,'provider_undefined':sorted(own),
                 'provider_undefined_relocations':p.relocations([(label,elf)],own),
                 'before_undefined':sorted(before),'resolved':sorted(before-after),
                 'introduced':sorted(after-before),'after_undefined':sorted(after),
                 'missing_negative':missing_strict,
                 'duplicate_negative':{'exit':dup.returncode,'strong_definitions':strong,'diagnostic_symbols':duplicate},
                 'strict':strict(state,out,out_sha,allobjects,after,'extra-%d'%index)}
            additions[state['mode']].append(row)
            current,current_sha,objects,before=out,out_sha,allobjects,after
    p.observe=observe; p.extend=extend
    actual=p.run()
    need(actual==expected, 'prior replay differs')
    need(all(len(counts[mode])==18 and len(additions[mode])==len(EXTRA) for mode in counts), 'stage count')
    for old in closure_expected['modes']:
        mode=old['mode']
        need(counts[mode]==old['prior_strict_stages'] and additions[mode][:2]==old['extra_stages'], 'closure replay differs')
        need(len(additions[mode][1]['after_undefined'])==63, 'closure inventory')
    # Conservative textual candidates; absence is not proof of no provider.
    scan=p.scan_sources(json.loads(pin(PREV/'scan-pins.json',PINS['scan-pins.json'])))
    names=closure_expected['modes'][0]['extra_stages'][-1]['after_undefined']
    mapping={name:[] for name in names}
    for path,raw in scan.items():
        for line_no,line in enumerate(raw.decode('utf8').splitlines(),1):
            for name in names:
                if re.search(r'\b'+re.escape(name)+r'\s*\([^;]*\)\s*(?:\{|$)',line) and not line.lstrip().startswith(('//','*','#')):
                    mapping[name].append({'path':path,'line':line_no})
    return {'prior_verify_sha256':PINS['verify.py'],'prior_evidence_sha256':PINS['evidence.json'],
            'closure_verify_sha256':CLOSURE_PINS['verify.py'],'closure_evidence_sha256':CLOSURE_PINS['evidence.json'],
            'owner_candidates':mapping,
            'modes':[{'mode':mode,'prior_strict_stages':counts[mode], 'extra_stages':additions[mode]} for mode in ('c','cpp')]}

def main():
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            actual=run()
            need(actual==json.loads(pin(HERE/'evidence.json', EVIDENCE_SHA)), 'evidence differs')
        print('INCOMPLETE_FAIL_CLOSED: replay matched; strict links failed')
    except Exception:
        print('INCOMPLETE_FAIL_CLOSED: verification failed (details withheld)',file=sys.stderr)
    return 1
if __name__=='__main__': sys.exit(main())
