#!/usr/bin/env python3
"""Offline, whole-object incremental provider experiment; never run target code."""
import contextlib, hashlib, io, json, os, re, struct, subprocess, sys, tempfile, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREV = ROOT/'experiments/v4160-b0b0-undefined-provenance-next'
PREV_VERIFY = 'f1db231e7d3e13b6a7cb795604a842de46e6ab2d3b0a392dfc55154e6b596eb6'
PREV_EVIDENCE = 'dac33ea85a755591c70074c4da2fdb51ba713cd3797248f9113154cea2f54c4c'
BATCHES = ['record_dispatch.c', 'state_access.c', 'rom_dependencies.c', 'callback_completion.c', 'scheduler.c', 'callback_table.c', 'callback_providers.c', 'output_dependencies.c', 'action_primitives.c', 'record_actions.c', 'record_predicate.c', 'peripheral_write.c', 'tagged_dispatch.c', 'record_program.c', 'state_leaf_reads.c', 'state_controls.c', 'state_events.c']

def need(ok, msg):
    if not ok: raise ValueError(msg)

def load_prior():
    raw = (PREV/'verify.py').read_bytes()
    need(hashlib.sha256(raw).hexdigest()==PREV_VERIFY, 'prior verifier identity')
    v=types.ModuleType('prior'); v.__file__=str(PREV/'verify.py')
    exec(compile(raw,v.__file__,'exec'),v.__dict__)
    prior=v.pin(PREV/'evidence.json',PREV_EVIDENCE)
    return v, json.loads(prior)

SCAN_SUFFIXES = ('.c', '.h', '.cpp', '.cc', '.S', '.s')

def scan_sources(expected):
    # Exactly the same file selection as prior.sources; preserve verified bytes.
    paths = sorted(p for p in (ROOT/'src').rglob('*') if p.is_file() and p.suffix in SCAN_SUFFIXES)
    names = [p.relative_to(ROOT).as_posix() for p in paths]
    need(names == sorted(expected), 'source scan file inventory')
    result = {}
    for name, path in zip(names, paths):
        raw = path.read_bytes()
        need(hashlib.sha256(raw).hexdigest() == expected[name], 'source scan identity')
        result[name] = raw
    return result

def preflight():
    # The local lock is a reproducibility snapshot, not an external trust root.
    lock=json.loads((HERE/'pins.json').read_bytes())
    pin_local=lambda path,sha: need(hashlib.sha256(path.read_bytes()).hexdigest()==sha, 'snapshot identity')
    pin_local(HERE/'verify.py',lock['verify'])
    pin_local(HERE/'evidence.json',lock['evidence'])
    scan_raw=(HERE/'scan-pins.json').read_bytes()
    need(hashlib.sha256(scan_raw).hexdigest()==lock['scan_pins'], 'scan pins identity')
    scan=scan_sources(json.loads(scan_raw))
    v,old=load_prior()
    v.HERE=HERE  # prior replay writes only into this experiment's temporary directory
    build,manifest,spec,image,ELF=v.inputs()
    v.pin(v.CLANG,v.PINS['clang']); v.pin(v.LLD,v.PINS['lld'])
    v.pin(v.CLANG.parent.parent/'lib/clang/18/include/stdint.h',v.PINS['stdint'])
    for path,sha in v.CANDIDATE_PINS.items(): v.pin(ROOT/path,sha)
    units={u['curated_unit']:u for u in build['native_units']}
    files={x['destination']:x['sha256'] for x in build['files']}
    paths=[v.OWNER,v.DATA,v.PROVIDER]+['src/native/receive/'+s for s in BATCHES]
    need(all(p in units and p in files for p in paths), 'not a manifest native unit')
    content={p:v.pin(ROOT/p,files[p]) for p in paths}
    need(content[v.OWNER].count(v.BLOCK)==1, 'split guard')
    return v,old,build,ELF,units,files,content,scan

def definition_records(label,e):
    rows={}
    for table_index,table in e.symbol_tables.items():
        for symbol_index,s in enumerate(table):
            binding=s['info']>>4
            if not s['name'] or binding not in (1,2) or not 0 < s['index'] < len(e.sections): continue
            row={'object':label,'symbol_table_section_index':table_index,'symbol_index':symbol_index,
                 'binding':'strong' if binding==1 else 'weak','type_number':s['info']&15,
                 'section_index':s['index'],'section':e.sections[s['index']]['name'],
                 'value':s['value'],'size':s['size']}
            rows.setdefault(s['name'],[]).append(row)
    return dict(sorted(rows.items()))

def undefined(e):
    return {s['name'] for s in e.symbols if s['name'] and s['index']==0}

def definitions(e):
    # Only global/weak, actual section definitions; never count ABS or common.
    return sorted({s['name'] for s in e.symbols if s['name'] and s['info']>>4 in (1,2) and 0 < s['index'] < len(e.sections)})

def relocations(objects, targets):
    rows=[]
    for label,e in objects:
        for sec in e.sections:
            if sec['type']!=4: continue
            table=e.symbol_tables[sec['link']]
            for i in range(sec['size']//12):
                pos=sec['offset']+12*i
                off,info,add=struct.unpack_from('<IIi',e.raw,pos)
                sym=table[info>>8]
                if sym['name'] in targets and sym['index']==0:
                    rows.append(dict(object=label,section=e.sections[sec['info']]['name'],offset=off,
                        relocation_section=sec['name'],relocation_index=i,relocation_file_offset=pos,
                        type_number=info&255,name=sym['name'],addend=add))
    need({x['name'] for x in rows}==set(targets), 'unreferenced undefined')
    return rows

def diagnostics(p, kind, directory, objects, expected):
    """Accept only complete LLD blocks; return symbols, never raw diagnostics."""
    need(p.returncode == 1 and p.stdout == b'', 'diagnostic exit or stdout')
    text=p.stderr.decode('utf8').replace(str(directory), '<tmp>')
    blocks=text.splitlines()
    header=re.compile(r'ld\.lld: error: '+kind+r' symbol: ([A-Za-z_][A-Za-z0-9_.$]*)')
    source=re.compile(r'>>> (?:referenced by|defined at) [A-Za-z0-9_.+-]+')
    obj='|'.join(re.escape(x) for x in objects)
    location=re.compile(r'>>> +<tmp>[\\/](?:'+obj+r'):\([A-Za-z0-9_.$+x-]+\)')
    more=re.compile(r'>>> referenced [1-9][0-9]* more times')
    symbols=[]; i=0
    while i < len(blocks):
        m=header.fullmatch(blocks[i]); need(m is not None, 'diagnostic header')
        symbols.append(m.group(1)); i+=1; count=0
        while i < len(blocks) and source.fullmatch(blocks[i]):
            need(blocks[i].startswith('>>> referenced by ' if kind=='undefined' else '>>> defined at '), 'diagnostic source')
            i+=1; need(i < len(blocks) and location.fullmatch(blocks[i]), 'diagnostic location')
            count+=1; i+=1
        need(count >= 1 if kind=='undefined' else count == 2, 'diagnostic references')
        if kind=='undefined' and i < len(blocks) and more.fullmatch(blocks[i]): i+=1
        need(i == len(blocks) or blocks[i] == '', 'diagnostic trailing line')
        if i < len(blocks):
            i+=1; need(i < len(blocks), 'diagnostic trailing blank')
    need(len(symbols)==len(set(symbols)) and set(symbols)==set(expected), 'diagnostic inventory')
    return sorted(symbols)

def object_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def checked_link(inputs, action):
    # Include every original object underlying the ledger, not just LLD's argv.
    def check():
        for path, sha in inputs:
            need(object_sha(path)==sha, 'object identity')
    check()
    try: return action()
    finally: check()

def run():
    lock=(HERE/'pins.json').read_bytes()
    checked=preflight()
    original_run=subprocess.run
    def guarded_run(*args,**kwargs):
        need((HERE/'pins.json').read_bytes()==lock, 'snapshot changed')
        preflight()
        try:
            return original_run(*args,**kwargs)
        finally:
            preflight()
            need((HERE/'pins.json').read_bytes()==lock, 'snapshot changed')
    subprocess.run=guarded_run
    try:
        return replay(*checked)
    finally:
        subprocess.run=original_run
        preflight()
        need((HERE/'pins.json').read_bytes()==lock, 'snapshot changed')

def replay(v,old,build,ELF,units,files,content,scan):
    # Prior.sources consumes only the bytes verified before any subprocess.
    with tempfile.TemporaryDirectory(prefix='.scan-',dir=HERE) as tmp:
        root=Path(tmp)
        for name, raw in scan.items():
            path=root/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(raw)
        original_sources=v.sources
        def checked_sources(names, build):
            def check_copy():
                paths=sorted(p for p in (root/'src').rglob('*') if p.is_file() and p.suffix in SCAN_SUFFIXES)
                need([p.relative_to(root).as_posix() for p in paths]==sorted(scan), 'scan copy inventory')
                need(all(p.read_bytes()==scan[p.relative_to(root).as_posix()] for p in paths), 'scan copy identity')
            check_copy()
            try: return original_sources(names,build,root=root)
            finally: check_copy()
        v.sources=checked_sources
        original_invoke=v.invoke
        def checked_invoke(tool, sha, args, cwd, env, success=True):
            # The prior verifier's negative controls also need complete diagnostics.
            output=Path(args[-1]).name if len(args)>=2 and args[-2]=='-o' else ''
            actual=list(args)
            if not success and output=='duplicate.o': actual.insert(1,'--error-limit=0')
            p=original_invoke(tool,sha,actual,cwd,env,success)
            if not success:
                if output=='strict.elf':
                    expected=next(m['after_provider_undefined'] for m in old['modes'] if m['mode']==cwd.name)
                    diagnostics(p,'undefined',cwd,['with-provider.o'],expected)
                elif output=='missing.elf':
                    diagnostics(p,'undefined',cwd,['missing.o'],['tsl9_record_helpers_provider_bd46'])
                elif output=='duplicate.o':
                    records=definition_records('provider',ELF(cwd/'provider.o'))
                    expected=[n for n,rs in records.items() if any(r['binding']=='strong' for r in rs)]
                    diagnostics(p,'duplicate',cwd,['provider.o'],expected)
                else: need(False,'unexpected prior negative control')
            return p
        v.invoke=checked_invoke
        try: need(v.run()==old, 'prior replay mismatch')
        finally: v.invoke=original_invoke
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH') if k in os.environ}
    output=[]
    with tempfile.TemporaryDirectory(prefix='.work-',dir=HERE) as tmp:
        root=Path(tmp); env.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp)
        inc=root/'include'; inc.mkdir(); (inc/'stdint.h').write_bytes(v.pin(v.CLANG.parent.parent/'lib/clang/18/include/stdint.h',v.PINS['stdint']))
        for mode in ('c','cpp'):
            d=root/mode; d.mkdir()
            objects=[]
            def compile_unit(label,src,flags):
                source=d/(label+'.c'); obj=d/(label+'.o'); source.write_bytes(src)
                p=v.invoke(v.CLANG,v.PINS['clang'],[*flags,'-nostdinc','-isystem',inc,'-H','-c',source,'-o',obj],d,env)
                trace=p.stderr.decode('utf8','replace').splitlines()
                need(len(trace)==1 and trace[0].startswith('. ') and Path(trace[0][2:]).resolve()==(inc/'stdint.h').resolve(),'include trace')
                v.pin(inc/'stdint.h',v.PINS['stdint'])
                e=ELF(obj); need(e.kind==1 and e.flags==1,'object type'); return obj,e
            for label,path in [('split',v.OWNER),('data',v.DATA),('continuations',v.PROVIDER)]:
                src=content[path].replace(v.BLOCK,b'',1) if label=='split' else content[path]
                o,e=compile_unit(label,src,build['code_profiles'][units[path]['profile']][mode]); objects.append((label,o,e))
            lf=v.LEAF_FLAGS+(['-x','c','-std=c11'] if mode=='c' else ['-x','c++','-std=c++17','-fno-exceptions'])
            o,e=compile_unit('leaf',v.LEAF,lf); objects.append(('leaf',o,e))
            hashes={label:hashlib.sha256(e.raw).hexdigest() for label,obj,e in objects}
            def raw_inputs(rows): return [(obj,hashes[label]) for label,obj,e in rows]
            current=d/'baseline.o'
            checked_link(raw_inputs(objects),lambda: v.invoke(v.LLD,v.PINS['lld'],['-r','--no-relax',*[x[1] for x in objects],'-o',current],d,env))
            baseline=ELF(current); current_sha=hashlib.sha256(baseline.raw).hexdigest(); baseline_sha=current_sha
            need(object_sha(current)==current_sha, 'baseline identity')
            before=undefined(baseline)
            expected=set(next(x for x in old['modes'] if x['mode']==mode)['after_provider_undefined'])
            need(before==expected and len(before)==14,'14 baseline')
            stages=[]; ever_introduced=set()
            for i,name in enumerate(BATCHES):
                path='src/native/receive/'+name; label=name[:-2]
                obj,e=compile_unit(label,content[path],build['code_profiles'][units[path]['profile']][mode])
                hashes[label]=hashlib.sha256(e.raw).hexdigest()
                defs=set(definitions(e)); own=undefined(e)
                allobjects=objects+[(label,obj,e)]
                # Link the actual cumulative object and entire actual provider; no GC, aliases, or ABS.
                out=d/('stage%d.o'%i)
                v.pin(v.LLD,v.PINS['lld'])
                p=checked_link(raw_inputs(allobjects)+[(current,current_sha)],lambda: subprocess.run([str(v.LLD),'-r','--no-relax','--error-limit=0',str(current),str(obj),'-o',str(out)],cwd=d,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120))
                v.pin(v.LLD,v.PINS['lld'])
                row={'source':path,'sha256':files[path],'profile':units[path]['profile'],
                     'input_object_sha256':{x[0]:hashes[x[0]] for x in allobjects},
                     'cumulative_input_sha256':current_sha,
                     'flags':build['code_profiles'][units[path]['profile']][mode],
                     'provider_definitions':sorted(defs),'provider_definition_records':definition_records(label,e),
                     'provider_undefined':sorted(own),
                     'provider_undefined_relocations':relocations([(label,e)],own),
                     'before_undefined':sorted(before),'link_exit':p.returncode}
                if p.returncode:
                    strong=lambda e: {n for n,rs in definition_records('input',e).items() if any(r['binding']=='strong' for r in rs)}
                    intersection=sorted(strong(e) & strong(ELF(current)))
                    need(intersection,'unexplained duplicate')
                    found=diagnostics(p,'duplicate',d,[current.name,obj.name],intersection)
                    row.update(status='duplicate',diagnostic_symbols=found,duplicate_intersection=intersection)
                else:
                    need(p.stdout==b'' and p.stderr==b'', 'partial link output')
                    stage=ELF(out); out_sha=hashlib.sha256(stage.raw).hexdigest()
                    need(object_sha(out)==out_sha, 'stage identity')
                    after=undefined(stage)
                    need(after==(before | own)-set(definitions(stage)), 'undefined accounting')
                    ever_introduced |= after-before
                    row.update(status='linked',stage_sha256=out_sha,resolved=sorted(before-after),introduced=sorted(after-before),
                        introduced_union=sorted(ever_introduced),defined_union=definitions(stage),
                        after_undefined=sorted(after),input_relocations=relocations([(x[0],x[2]) for x in allobjects],after))
                    current=out; current_sha=out_sha; before=after; objects=allobjects
                stages.append(row)
            fail=checked_link(raw_inputs(objects)+[(current,current_sha)],lambda: v.invoke(v.LLD,v.PINS['lld'],['--no-relax','--error-limit=0','-e',v.NAME,current,'-o',d/'strict.elf'],d,env,False))
            strict_symbols=diagnostics(fail,'undefined',d,[current.name],before)
            # Repeat each actual provider independently, including any rejected stage.
            negatives=[]
            for name in BATCHES:
                label=name[:-2]; obj=d/(label+'.o'); records=definition_records(label,ELF(obj))
                strong=sorted(n for n,rs in records.items() if any(r['binding']=='strong' for r in rs))
                v.pin(v.LLD,v.PINS['lld'])
                dup=checked_link([(obj,hashes[label])],lambda: subprocess.run([str(v.LLD),'-r','--error-limit=0',str(obj),str(obj),'-o',str(d/'duplicate.o')],cwd=d,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120))
                v.pin(v.LLD,v.PINS['lld'])
                if strong:
                    found=diagnostics(dup,'duplicate',d,[obj.name],strong)
                else:
                    need(dup.returncode==0 and dup.stdout==b'' and dup.stderr==b'', 'provider duplicate outcome')
                    found=[]
                negatives.append({'object':label,'strong_definitions':strong,'weak_definitions':sorted(n for n,rs in records.items() if any(r['binding']=='weak' for r in rs)),
                                  'link_exit':dup.returncode,'duplicate_symbols':found,'status':'duplicate' if strong else 'no_strong_definition'})
            input_definitions={}
            for label,obj,e in objects:
                for name,rows in definition_records(label,e).items(): input_definitions.setdefault(name,[]).extend(rows)
            output.append({'mode':mode,'baseline_object_sha256':{x[0]:hashes[x[0]] for x in objects[:4]},
                'baseline_stage_sha256':baseline_sha,'baseline_undefined':sorted(expected),'stages':stages,
                'input_definitions':dict(sorted(input_definitions.items())),
                'final_undefined':sorted(before),'strict_link_exit':fail.returncode,
                'strict_diagnostic_symbols':strict_symbols,
                'strict_diagnostic_input_label':'cumulative object; not original provenance',
                'strict_input_relocations':relocations([(x[0],x[2]) for x in objects],before),
                'provider_duplicate_negatives':negatives})
    return {'prior_verify_sha256':PREV_VERIFY,'prior_evidence_sha256':PREV_EVIDENCE,'modes':output}

def main():
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()): result=run()
        expected=json.loads((HERE/'evidence.json').read_text(encoding='utf8'))
        need(result==expected,'evidence differs')
        print('INCOMPLETE_FAIL_CLOSED: replay matched; whole-graph strict link failed')
    except Exception as exc:
        # Exceptions and compiler stderr may contain private paths or source text.
        print('INCOMPLETE_FAIL_CLOSED: verification failed (details withheld)',file=sys.stderr)
    return 1
if __name__=='__main__': sys.exit(main())
