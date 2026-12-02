"""R73 independent metadata/code audit. No compiler, linker or target execution.

The imported sealed ELF reader rejects initialized-data payload selection. Only
admitted captured instructions, executable sections, relocation/symbol metadata
and already admitted readonly table sections are selected. Artifact SHA is an
opaque whole-file identity, not a claim about provider values.
"""
import argparse, collections, hashlib, json, pathlib, re, runpy, struct, sys
OWN = pathlib.Path(__file__).resolve().parent
R = OWN.parent
W = R.parents[2]
P = R.parent / 'seventy-second-round'
M = R / 'model-root/experiments/tsl9-contract-model'
OLD = R / 'prior-product/experiments/tsl9-contract-model'
D = pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
GUARDS = {}

def sha(p):
    h = hashlib.sha256()
    with pathlib.Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()

def pin(p, expected=None):
    p = pathlib.Path(p); h = sha(p)
    if expected is not None: assert h == expected, (str(p), h, expected)
    GUARDS[str(p)] = h
    return p

def read(p, expected=None):
    return json.loads(pin(p, expected).read_text('utf-8-sig'))

reader = P / 'independent-implementation-review/auditor.py'
reader_seal = read(P / 'independent-implementation-review/final-audit.json',
    '9a2c170ad63a7fa7e842017aa0316ef41aaf14913c5cb1566fbd9b022485932d')
pin(reader, next(x['sha256'] for x in reader_seal['members'] if x['file'] == 'auditor.py'))
helpers = runpy.run_path(str(reader))  # definitions only; no audit/seal entrypoint
ELF, mapping, origin, relocations = (helpers[n] for n in ('ELF','mapping','origin','relocations'))

def artifact(q):
    assert q['passed'] and not q.get('native_bin',False) and not q.get('linked_image',False)
    p = pin(q['object'], q['object_sha256'])
    assert p.stat().st_size == q['object_bytes']
    return ELF(p)

def und(e):
    return {s['name'] for s in e.symbols if s['name'] and not s['index']}

def sx(v, bits): return (v & ((1 << (bits-1))-1)) - (v & (1 << (bits-1)))

def direct(row):
    b = bytes.fromhex(row['bytes']); w = int.from_bytes(b,'little'); pc = row['addr']
    if len(b) == 4 and w & 127 == 0x6f:
        imm = ((w>>31)<<20) | (((w>>12)&255)<<12) | (((w>>20)&1)<<11) | (((w>>21)&1023)<<1)
        return dict(pc=pc, bytes=4, rd=(w>>7)&31, target=(pc+sx(imm,21))&0xffffffff)
    if len(b) == 2 and w & 3 == 1 and w>>13 in (1,5):
        imm = (((w>>12)&1)<<11) | (((w>>11)&1)<<4) | (((w>>9)&3)<<8) | (((w>>8)&1)<<10) | (((w>>7)&1)<<6) | (((w>>6)&1)<<7) | (((w>>3)&7)<<1) | (((w>>2)&1)<<5)
        return dict(pc=pc,bytes=2,rd=1 if w>>13==1 else 0,target=(pc+sx(imm,12))&0xffffffff)
    return None

def masked(raw, spec):
    b = bytearray(raw)
    for c in spec['calls']:
        o,n = c['offset'],c['width']; w=int.from_bytes(b[o:o+n],'little')
        b[o:o+n]=(w & (0xfff if n==4 else 0xe003)).to_bytes(n,'little')
    for p in spec['pairs']:
        for o,mask in ((p['offset'],0xfff),(p['lo_offset'],0xfffff if p['lo_type']==24 else 0x01fff07f)):
            w=int.from_bytes(b[o:o+4],'little');b[o:o+4]=(w&mask).to_bytes(4,'little')
    return bytes(b)

def serialize_artifact(q):
    return dict(path=q['object'],bytes=q['object_bytes'],sha256=q['object_sha256'])

def audit():
    pin(__file__);pin(sys.executable)
    prior = read(R/'prior-product/export-manifest.json',
        '1a4aec9ab80b05e4715f1fa09a66d464c98c5a0293116958da8c7a6632a98751')
    assert (prior['round'],len(prior['files']),prior['source_model_inputs'])==(72,403,264)
    sealed=R/'independent-callback-contract'
    oldseal=read(sealed/'final-audit.json','69760d1f24369c174920fd4146985580c93f66767c1e6f696e2b9e87988db276')
    for x in oldseal['members']:pin(sealed/x['file'],x['sha256'])
    spec=read(W/'exports/re-tsl9-r73/native-spec.json')
    capture=read(R/'callback-direct-closure-code.json')
    initial=read(R/'callback-cluster-code.json','244ae8694cfd71fb9f12cee7fdb879a95ede78bf0c4ff8cc7cdf401eaf4beddf')
    assert capture['passed'] and initial['passed']
    caps={r['start']:r for r in capture['callbacks']}
    assert len(caps)==len(spec['specs'])==30
    assert sum(x['bytes'] for x in caps.values())==2064
    assert sum(len(x['rows']) for x in caps.values())==708
    for x in initial['callbacks']:assert x['rows']==caps[x['start']]['rows']
    layout=read(M/'layout/known-runtime-layout.json')
    oldlayout=read(OLD/'layout/known-runtime-layout.json')
    memory=read(M/'layout/runtime-memory.json')
    oldmemory=read(OLD/'layout/runtime-memory.json')
    # The schema/producer fingerprint/UND counts legitimately change phase.
    # A first checker run incorrectly required complete JSON equality here;
    # no review receipt had been written. Compare allocation/binding contracts.
    metadata_changes={'schema','baseline_platform_sha256','baseline_undefined','remaining_undefined'}
    assert {k:v for k,v in memory.items() if k not in metadata_changes}=={k:v for k,v in oldmemory.items() if k not in metadata_changes}
    assert len(memory['aliases'])==38
    origins={x['name']:x['origin'] for x in memory['aliases']}
    sources=[]
    for owner in sorted({x['owner'] for x in spec['aliases']}):
        name='target_'+owner+'.c'; a=pin(OLD/'src'/name);b=pin(M/'src'/name)
        original=a.read_bytes(); current=b.read_bytes();assert current.startswith(original)
        suffix=current[len(original):].decode('utf-8')
        aliases=[x for x in spec['aliases'] if x['owner']==owner]
        for x in aliases:
            assert ('extern void '+x['name']+'(void)') in suffix
            assert ('alias("'+x['target']+'"),visibility("hidden"),used') in suffix
        assert suffix.count('alias("')==len(aliases) and '__asm__' not in suffix and 'section(' not in suffix
        member=next(x for x in prior['files'] if x['file']=='experiments/tsl9-contract-model/src/'+name)
        assert (len(original),sha(a))==(member['bytes'],member['sha256'])
        sources.append(dict(file=name,prior_bytes=len(original),prior_sha256=sha(a),
            source_prefix_equal=True,appended_bytes=len(current)-len(original),aliases=[x['name']for x in aliases]))
    assert len(sources)==6 and len(spec['aliases'])==7
    assert next(x for x in spec['aliases'] if x['va']==0x8294)['owner']=='dispatch_layout'
    for n in ('target_startup_callbacks.c','target_startup_callbacks.h'):pin(M/'src'/n)
    code_rows={}
    body_evidence=[]; calls=[]; pairs=[]
    for s in spec['specs']:
        c=caps[s['start']]; raw=bytes.fromhex(''.join(x['bytes'] for x in c['rows']))
        assert len(raw)==s['bytes']==c['bytes'] and hashlib.sha256(raw).hexdigest()==c['raw_scope_sha256']
        cursor=s['start']
        for row in c['rows']:
            assert row['addr']==cursor and row['size']==len(bytes.fromhex(row['bytes']))
            cursor+=row['size'];code_rows[row['addr']]=row
        assert cursor==c['end_exclusive']
        expected={s['start']+x['offset']:x for x in s['calls']}
        for row in c['rows']:
            d=direct(row)
            if d is None:continue
            # Every linking JAL and every jump leaving this exact body is symbolic.
            symbolic=d['rd']!=0 or not s['start']<=d['target']<cursor
            assert (row['addr'] in expected)==symbolic,(s['name'],d)
            if symbolic:
                x=expected[row['addr']];assert (d['target'],d['bytes'],d['rd'])==(x['target'],x['width'],x['rd'])
                calls.append(dict(**d,symbol=x['name'],relocation=17 if x['width']==4 else 45,body=s['name']))
        body_evidence.append(dict(name=s['name'],original_va=s['start'],bytes=len(raw),instructions=len(c['rows']),
            raw_sha256=hashlib.sha256(raw).hexdigest(),nonrelocated_sha256=hashlib.sha256(masked(raw,s)).hexdigest()))
    assert len(calls)==69
    for p in spec['pairs']:
        hi=int.from_bytes(bytes.fromhex(code_rows[p['hi']]['bytes']),'little')
        lo=int.from_bytes(bytes.fromhex(code_rows[p['lo']]['bytes']),'little')
        assert hi&127==0x17 and ((hi>>7)&31)==((lo>>15)&31)
        if p['lo_type']==25:
            assert lo&127==0x23; imm=((lo>>25)<<5)|((lo>>7)&31)
        else:
            assert p['lo_type']==24 and lo&127 in (0x03,0x13);imm=lo>>20
        target=(p['hi']+(hi&0xfffff000)+sx(imm,12))&0xffffffff
        assert target==p['target']
        if p['symbol'] in origins:assert origins[p['symbol']]+p['addend']==target
        pairs.append(dict(hi=p['hi'],lo=p['lo'],symbol=p['symbol'],addend=p['addend'],original_target=target,
            lo_type=p['lo_type'],lo_own_hi_anchor_required=True,ram_origin=origins.get(p['symbol']),
            access=code_rows[p['lo']]['opcode'],allocation_or_extent_proved=False))
    assert len(pairs)==20 and sum(x['lo_type']==25 for x in pairs)==1
    records=[]
    for lang in ('c','cpp'):
        q={k:read(R/f'{k}-{lang}.json') for k in ('unit','platform','layout','memory','host')}
        oq=read(P/f'platform-{lang}.json'); omq=read(P/f'memory-{lang}.json')
        old,oldmem=artifact(oq),artifact(omq)
        unit,now,lay,mem=(artifact(q[k]) for k in ('unit','platform','layout','memory'))
        maps=[mapping(old,oldlayout),mapping(oldmem,oldlayout,True,oldmemory),
            mapping(now,layout),mapping(lay,layout,True),mapping(mem,layout,True,memory)]
        um=collections.defaultdict(list)
        for s in spec['specs']:
            f=unit.named(s['name']);um[f['index']].append((f['value'],f['size'],s['start']))
            raw=bytes.fromhex(''.join(x['bytes'] for x in caps[s['start']]['rows']))
            for e in (unit,now,lay,mem):
                t=e.named(s['name']);assert(t['size'],t['type'],t['binding'],t['visibility'])==(s['bytes'],2,1,0)
                assert masked(e.body(t),s)==masked(raw,s),(lang,s['name'],'nonrelocated bits')
        ur=relocations(unit,um)
        def expected_added(e,m):
            out=[]
            def target(name,num,add=0):
                f=e.named(name)
                if f['index']:
                    actual=origin(e,m,f['index'],f['value'])+add;assert actual==num
                    return ('D',actual)
                return ('U',name,add)
            for c in calls:out.append((c['pc'],c['relocation'],target(c['symbol'],c['target'])))
            for p in pairs:
                out.extend([(p['hi'],23,target(p['symbol'],p['original_target'],p['addend'])),
                    (p['lo'],p['lo_type'],('D',p['hi']))])
            return sorted(out,key=repr)
        assert ur==expected_added(unit,um) and len(ur)==109
        assert len(old.physical)==286 and len(old.functions)==330
        newnames={x['name'] for x in spec['specs']}|{x['name']for x in spec['aliases']}
        assert set(now.functions)==set(lay.functions)==set(mem.functions)==set(old.functions)|newnames
        assert len(now.physical)==len(lay.physical)==len(mem.physical)==316
        for n,f in old.functions.items():
            for e in (now,lay,mem):
                t=e.named(n);assert all(f[k]==t[k] for k in ('size','type','binding','visibility'))
                assert old.body(f)==e.body(t),(lang,n,'old code bytes')
        for x in spec['aliases']:
            for e,m in ((now,maps[2]),(lay,maps[3]),(mem,maps[4])):
                f,t=e.named(x['name']),e.named(x['target'])
                assert all(f[k]==t[k] for k in ('index','value','size','type'))
                assert (f['binding'],f['visibility'],f['size'],origin(e,m,f['index'],f['value']))==(1,2,x['bytes'],x['va'])
        for component in q['platform']['components']:pin(component['object'],component['object_sha256'])
        counts=lambda v:collections.Counter(x['object_sha256'] for x in v['components'])
        assert len(oq['components'])==34 and len(q['platform']['components'])==35
        assert sum((counts(oq)&counts(q['platform'])).values())==28
        # Prove actual alias ownership in the raw component, independent of receipt names.
        owners=[]
        for owner in sorted({x['owner'] for x in spec['aliases']}):
            part=[x for x in q['platform']['components'] if pathlib.Path(x['object']).name.startswith('target_'+owner+'-')]
            assert len(part)==1,(owner,len(part));e=ELF(part[0]['object'])
            for x in (x for x in spec['aliases'] if x['owner']==owner):
                a,t=e.named(x['name']),e.named(x['target']);assert all(a[k]==t[k] for k in ('index','value','size','type'))
                assert a['binding']==1 and a['visibility']==2 and a['size']==x['bytes']
            owners.append(dict(owner=owner,object_sha256=part[0]['object_sha256']))
        ro=0
        for g in oldlayout['groups']:
            if g['kind']!='readonly':continue
            member=g['members'][0];data=old.data(old.section_names.index(member['input_section']));assert len(data)==g['bytes'];ro+=len(data)
            for e,output in ((now,False),(lay,True),(oldmem,True),(mem,True)):
                assert e.data(e.section_names.index(g['output_section'] if output else member['input_section']))==data
        assert ro==1441
        vector_group=next(g for g in oldlayout['groups'] if g['kind']=='readonly' and g['original_va']==0x8038)
        vector=old.data(old.section_names.index(vector_group['members'][0]['input_section']))
        assert len(vector)==328 and len(struct.unpack('<82I',vector))==82
        br,omr,nr,lr,mr=[relocations(e,m) for e,m in zip((old,oldmem,now,lay,mem),maps)]
        def translate(rs,e,m):
            out=[];changed=[]
            names={x['name']:x for x in e.symbols if x['name']}
            for pc,t,v in rs:
                if v[0]=='U' and v[1] in names and names[v[1]]['index']:
                    f=names[v[1]];new=('D',origin(e,m,f['index'],f['value'])+v[2]);changed.append((pc,t,v,new));v=new
                out.append((pc,t,v))
            return sorted(out,key=repr),changed
        tn,changes=translate(br,now,maps[2]);tm,mchanges=translate(omr,mem,maps[4])
        assert sorted(tn+expected_added(now,maps[2]),key=repr)==nr==lr and len(nr)==1949
        assert sorted(tm+expected_added(mem,maps[4]),key=repr)==mr and len(mr)==1949
        assert len(br)==len(omr)==1840 and len(und(unit))==32 and len(und(now))==202
        added_address={'tsl9_runtime_unported_9e8e'}
        consumed=und(old)&{x['name']for x in spec['specs']}
        assert len(consumed)==17 and len(und(old))==218
        assert und(now)==(und(old)-consumed)|added_address
        assert len(und(oldmem))==180 and len(und(mem))==164
        assert und(mem)==(und(oldmem)-consumed)|added_address
        assert und(lay)==und(now) and und(mem)==und(now)-set(origins)
        for x in memory['aliases']:
            a,b=oldmem.named(x['name']),mem.named(x['name'])
            assert all(a[k]==b[k] for k in ('value','size','type','binding','visibility'))
            sec=memory[x['section']];idx=mem.section_names.index(sec['output_section'])
            assert(b['index'],b['value'],b['size'],b['type'])==(idx,x['offset'],x['bytes'],x['type'])
        for e in (oldmem,mem):
            for k,t,fl,n in (('ram',8,3,35152),('initializer',1,2,136)):
                sec=e.sections[e.section_names.index(memory[k]['output_section'])]
                assert(sec[1],sec[2],sec[3],sec[5],sec[8])==(t,fl,0,n,4)
        diag=pin(q['memory']['strict_diagnostic'],q['memory']['strict_diagnostic_sha256'])
        missing=set(re.findall(r'undefined symbol: ([^\r\n]+)',diag.read_text('utf-8')))
        assert missing==und(mem) and q['memory']['strict_final_link_rejected'] and not q['memory']['stack_top_bound']
        host=q['host'];assert host['passed'] and host['exit_code']==0 and host['result']['checks']==2540 and host['result']['failures']==0
        pin(host['exe'],host['exe_sha256'])
        for receipt in q.values():
            for p,h in receipt.get('source_sha256',{}).items():
                if pathlib.Path(p).suffix.lower() in ('.c','.h','.ps1','.json'):pin(p,h)
        selected=set().union(*(e.payload_sections_selected for e in (old,oldmem,unit,now,lay,mem)))
        assert not selected&{'.tsl9_runtime_initializer','.rodata.tsl9_init_image'}
        records.append(dict(language=lang,artifacts={k:serialize_artifact(q[k])for k in ('unit','platform','layout','memory')},
            independent=dict(new_bodies=30,new_bytes=2064,new_instructions=708,calls=dict(R17=68,R45=1,rd0=6,rd1=63),
                pairs=dict(HI23=20,LO24=19,LO25=1),unit_relocations=109,unit_UND=32,
                old_physical_preserved=286,old_FUNC_names_preserved=330,old_hidden_aliases_preserved=44,
                physical=316,FUNC_names=len(now.functions),new_same_body_aliases=7,
                public_exports=sum(x['binding']==1 and x['visibility']==0 for x in now.functions.values()),
                hidden_aliases=sum(x['binding']==1 and x['visibility']==2 for x in now.functions.values()),
                old_RO_bytes_equal=ro,vector_words=82,vector_R32_refs=sum(t==1 and 0x8038<=pc<0x8180 for pc,t,v in nr),
                old_raw_components_SHA_equal=28,total_components=35,relocations=1949,platform_UND=202,memory_UND=164,
                old_RAM_bindings_preserved=38,initializer_bytes_metadata_only=136,initializer_payload_selected=False,
                strict_diagnostic_matches_actual_UND=True,old_U_to_D=changes,memory_old_U_to_D=mchanges,alias_component_owners=owners,
                UND_removed=sorted(und(old)-und(now)),UND_added_address_only=sorted(und(now)-und(old))),
            retained_producer=dict(host_checks=2540,host_executable_hashed_not_run=True,
                initializer_payload_preservation_claim=q['memory']['opaque_initializer_preserved'],
                initializer_equality_not_independently_selected=True)))
    assert all(sha(p)==h for p,h in GUARDS.items())
    out=dict(schema='R73-independent-implementation-review',passed=True,findings=[],target_ready=False,
        phase='read-only workspace stage ET_REL audit; historical R72 inputs bound to R73/prior-product',
        historical_baseline=dict(round=72,files=403,inputs=264,manifest_sha256='1a4aec9ab80b05e4715f1fa09a66d464c98c5a0293116958da8c7a6632a98751'),
        source_guards=GUARDS,source_prefixes=sources,body_evidence=body_evidence,calls=calls,pairs=pairs,languages=records,
        checker_corrections=[dict(initial_precondition='memory JSON fully equal to prior JSON',result='assertion failure before output',
            correction='Compare all contract fields except four explicitly changed schema/producer/UND metadata fields',
            changed_fields=sorted(metadata_changes),parent_source_or_oracle_modified=False),
            dict(initial_precondition='Guessed readonly vector input-section name',result='ValueError before output',
                correction='Use retained layout readonly group at original VA 0x8038 to select exact input-section name',
                parent_source_or_oracle_modified=False),
            dict(initial_precondition='New UND set is a subset of old UND set',result='assertion failure before output',
                correction='Actual ELF removes 17 defined entries and adds one address-only 9E8E obligation; check exact set equation',
                parent_source_or_oracle_modified=False)],
        limits=['164 actual memory UND remain fatal, including opaque providers; no final BIN or hardware readiness',
            'Comparison masks only symbolic immediate bits; all remaining instruction bits and exact function sizes are independently equal',
            'ROM indirect calls, callback invocation, memory allocation/ownership and physical timing remain unproved',
            '136B initializer payload never separately selected, decoded or hashed; metadata and opaque artifact/source identities only',
            'Host tests are retained producer results; this worker hashes receipts/executable and does not rerun them'],
        safety=dict(new_original_BIN_canonical_or_payload_read=False,compiler_or_linker_invoked=False,target_executed=False,
            emulation=False,network=False,hardware=False,product_parentstage_oldseal_helpers_modified=False))
    p=OWN/'review.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,path=str(p),bytes=p.stat().st_size,sha256=sha(p),languages=[x['independent']|{'old_U_to_D':len(x['independent']['old_U_to_D']),'memory_old_U_to_D':len(x['independent']['memory_old_U_to_D'])}for x in records]),separators=(',',':')))

def seal():
    names=['auditor.py','review.json','README.md'];assert set(x.name for x in OWN.iterdir())==set(names)
    r=json.loads((OWN/'review.json').read_text());assert r['passed'] and r['findings']==[] and not r['target_ready']
    for p,h in r['source_guards'].items():assert sha(p)==h,(p,'drift')
    live=read(D/'export-manifest.json')
    snapshot=dict(round=live['round'],files=len(live['files']),inputs=live['source_model_inputs'],manifest_sha256=sha(D/'export-manifest.json'),
        delivery_verified_by_worker=False)
    members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names]
    out=dict(schema='R73-independent-implementation-final-audit',passed=True,sealed=True,findings=[],target_ready=False,
        phase=r['phase'],historical_baseline=r['historical_baseline'],live_product_snapshot=snapshot,members=members,
        source_guards=r['source_guards'],languages=r['languages'],limitations=r['limits'],safety=r['safety'],
        original_six_file_contract_seal_unchanged=True,non_build_file_count=4,seal_policy='Read back once, stop directory writes')
    p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    assert json.loads(p.read_text())==out and set(x.name for x in OWN.iterdir())==set(names+['final-audit.json'])
    assert all(sha(x['path'])==x['sha256'] for x in members)
    print(json.dumps(dict(passed=True,sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=4,snapshot=snapshot)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--seal',action='store_true');a=parser.parse_args()
    seal() if a.seal else audit()
