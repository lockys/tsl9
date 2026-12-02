"""Read-only R57 metadata witness extraction. Never opens an original BIN/data span.

The only decoded instruction bytes are existing authored ET_REL functions.
No compiler, linker, emulator, target, network, or destination build is invoked.
"""
import collections, hashlib, json, pathlib, re, struct

OWN = pathlib.Path(__file__).resolve().parent
FH = OWN.parents[1]
PRODUCT = pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
R56 = FH/'fifty-sixth-round'
R51 = FH/'fifty-first-round/independent-boot-memory'
GP = 0x20004000
REGS = ['zero','ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6']
INPUTS = {}

def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p, expected=None):
    p=pathlib.Path(p); h=sha(p)
    if expected is not None: assert h==expected,(str(p),h,expected)
    INPUTS[str(p)]=h
    return p
def load(p, expected=None): return json.loads(pin(p,expected).read_text('utf-8'))
def sx(v,n): return v-(1<<n) if v&(1<<(n-1)) else v
def cstr(b,n): return b[n:b.index(0,n)].decode('ascii')

def elf(p,expected):
    p=pin(p,expected);b=p.read_bytes();h=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
    assert h[0][:6]==b'\x7fELF\x01\x01' and h[1]==1 and h[2]==243 and h[4]==0
    sh=[struct.unpack_from('<10I',b,h[6]+40*i) for i in range(h[12])]
    names=b[sh[h[13]][4]:sh[h[13]][4]+sh[h[13]][5]]
    sec=[dict(index=i,name=cstr(names,s[0]),type=s[1],flags=s[2],offset=s[4],size=s[5],link=s[6],info=s[7],entsize=s[9]) for i,s in enumerate(sh)]
    symbols=[];tables={}
    for s in sec:
        if s['type']!=2:continue
        st=sec[s['link']];strings=b[st['offset']:st['offset']+st['size']];tab=[]
        for off in range(s['offset'],s['offset']+s['size'],16):
            a=struct.unpack_from('<IIIBBH',b,off);v=dict(name=cstr(strings,a[0]),value=a[1],size=a[2],bind=a[3]>>4,type=a[3]&15,section=a[5]);tab.append(v)
            if v['name']:symbols.append(v)
        tables[s['index']]=tab
    rel=[]
    for s in sec:
        if s['type']!=4:continue
        for off in range(s['offset'],s['offset']+s['size'],12):
            pos,info,add=struct.unpack_from('<IIi',b,off);v=tables[s['link']][info>>8]
            rel.append(dict(section=s['info'],offset=pos,type=info&255,symbol=v['name'],addend=add,symbol_section=v['section'],symbol_value=v['value']))
    return dict(path=str(p),data=b,sections=sec,symbols=symbols,relocations=rel)

def body(o,name):
    hits=[x for x in o['symbols'] if x['name']==name];assert len(hits)==1,('function symbol',name)
    s=hits[0];t=o['sections'][s['section']]
    return o['data'][t['offset']+s['value']:t['offset']+s['value']+s['size']]

def gp_instructions(b):
    out=[];off=0
    while off<len(b):
        a=int.from_bytes(b[off:off+2],'little');n=4 if a&3==3 else 2
        if n==4:
            w=int.from_bytes(b[off:off+4],'little');op=w&127;rd=(w>>7)&31;f=(w>>12)&7;rs1=(w>>15)&31;rs2=(w>>20)&31
            if rs1==3 and op in (3,35):
                widths={0:1,1:2,2:4,4:1,5:2};assert f in widths
                imm=sx(w>>20,12) if op==3 else sx(((w>>25)<<5)|((w>>7)&31),12)
                out.append(dict(offset=off,kind='read' if op==3 else 'write',reg=REGS[rd if op==3 else rs2],gp_offset=imm,bytes=widths[f]))
            elif op==19 and f==0 and rs1==3:
                out.append(dict(offset=off,kind='address',reg=REGS[rd],gp_offset=sx(w>>20,12),bytes=0))
        elif a&3==2 and a>>12==8 and (a>>2)&31==3 and (a>>7)&31:
            out.append(dict(offset=off,kind='address',reg=REGS[(a>>7)&31],gp_offset=0,bytes=0))
        off+=n
    assert off==len(b)
    return out

def memory_instruction(b,off):
    """Decode only a load/store's width/base/constant displacement, never execute."""
    if off>=len(b):return None
    a=int.from_bytes(b[off:off+2],'little')
    if a&3==3:
        w=int.from_bytes(b[off:off+4],'little');op=w&127;f=(w>>12)&7
        if op not in (3,35):return None
        width={0:1,1:2,2:4,4:1,5:2}.get(f)
        if width is None:return None
        return dict(use='read' if op==3 else 'write',bytes=width,rs1=(w>>15)&31,reg=(w>>7)&31 if op==3 else (w>>20)&31,displacement=sx(w>>20,12) if op==3 else sx(((w>>25)<<5)|((w>>7)&31),12),instruction_bytes=4)
    # C.LW and C.SW: unsigned word offset and compressed register bank.
    if a&3==0 and a>>13 in (2,6):
        return dict(use='read' if a>>13==2 else 'write',bytes=4,rs1=8+((a>>7)&7),reg=8+((a>>2)&7),displacement=(((a>>10)&7)<<3)|(((a>>6)&1)<<2)|(((a>>5)&1)<<6),instruction_bytes=2)
    return None

def pair_use(b,p):
    hi=int.from_bytes(b[p['hi_offset']:p['hi_offset']+4],'little');assert hi&127==23
    lo=p['lo_offset'];w=int.from_bytes(b[lo:lo+4],'little');assert (w>>15)&31==(hi>>7)&31
    m=memory_instruction(b,lo)
    if m:return dict(use=m['use'],bytes=m['bytes'],register=REGS[m['reg']],direct_LO_access=True)
    assert w&127==19 and (w>>12)&7==0,('unsupported LO',p,hex(w))
    return dict(use='address',bytes=0,register=REGS[(w>>7)&31],direct_LO_access=False)

def fixed_window(address,n,layouts,**extra):
    r=dict(address=address,bytes=n,**extra)
    r['regions']={k:classify(address,n,v) for k,v in layouts.items()}
    return r

def classify(address,n,layout):
    def point(a):
        if layout['data_start']<=a<layout['data_end']:return 'data'
        if layout['bss_start']<=a<layout['bss_end']:return 'bss'
        return 'outside'
    p='wrap' if address==0xffffffff else point(address)
    if not n:return dict(point_region=p,window_region='empty')
    # Match the existing RML API: a one-past endpoint that cannot itself fit
    # uint32 is classified wrap. This is deliberately conservative at FFFFFFFF.
    if address+n>0xffffffff:return dict(point_region=p,window_region='wrap')
    q=point(address+n-1)
    # A window spanning an entire classified range is cross even if both endpoints outside.
    crosses=any(address<e and address+n>s for s,e in [(layout['data_start'],layout['data_end']),(layout['bss_start'],layout['bss_end'])])
    w=p if p==q and (p!='outside' or not crosses) else 'cross'
    return dict(point_region=p,window_region=w)

def parse_gp_asm(text):
    t=text.strip().strip('"').replace('\\n','').split('#')[0].strip()
    m=re.fullmatch(r'(lbu|lhu|lw|lb|lh|sb|sh|sw)\s+(\w+),\s*(-?(?:0x[0-9a-fA-F]+|\d+))\(gp\)',t)
    if m:
        op,reg,imm=m.groups();return dict(kind='write' if op[0]=='s' else 'read',reg=reg,gp_offset=int(imm,0),bytes={'b':1,'h':2,'w':4}[op[1]],opcode=op)
    m=re.fullmatch(r'addi\s+(\w+),\s*gp,\s*(-?(?:0x[0-9a-fA-F]+|\d+))',t)
    if m:return dict(kind='address',reg=m[1],gp_offset=int(m[2],0),bytes=0,opcode='addi')
    m=re.fullmatch(r'mv\s+(\w+),\s*gp',t)
    if m:return dict(kind='address',reg=m[1],gp_offset=0,bytes=0,opcode='mv')
    assert re.fullmatch(r'li\s+gp,\s*0x20004000',t),t
    return None

def walk(v):
    if isinstance(v,dict):
        yield v
        for x in v.values():yield from walk(x)
    elif isinstance(v,list):
        for x in v:yield from walk(x)

def main():
    pin(__file__)
    inv=load(R56/'independent-link-readiness/inventory-120.json','5f41a0e882c42cf975c22257579fed63b9b15f65d1fb37e66d3b85309cf90ea5')
    load(R56/'independent-link-readiness/final-audit.json','5d70dd2a6222aa55f6d112c927a4cc0744199fa91e47f7ee24994a0cde2a1c2e')
    prior=load(R51/'final-audit.json','8a46879c8fc71fdd42caea8a090f2343308ec53cbe67159772269536566ca98d')
    static_path=R51/'static-evidence.json'
    records=prior['package_files_excluding_generated_native_and_this_receipt']
    found=next(x for x in records if pathlib.Path(x.get('path',x.get('file',''))).name=='static-evidence.json')
    static=load(static_path,found['sha256']);layouts=static['observed_layouts']
    manifest=load(PRODUCT/'export-manifest.json','4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08')
    pin(PRODUCT/'verification-local.json','39c5c7e7cb53422adfbe60ba9fe2b6cd91f4474d6dc00875a815cb1a2adcb41b')
    assert manifest['round']==56 and len(manifest['files'])==315 and manifest['source_model_inputs']==224
    platform=load(R56/'platform-c.json');o=elf(platform['object'],platform['object_sha256'])
    cpp_profile=load(R56/'platform-cpp.json');cpp=elf(cpp_profile['object'],cpp_profile['object_sha256'])
    for profile in (platform,cpp_profile):
        assert len(profile['components'])==26
        for component in profile['components']:pin(component['object'],component['object_sha256'])
    assert len([s for s in o['symbols'] if s['name'] and not s['section']])==118
    originals={x['name']:x['original_va'] for x in walk(platform) if 'name'in x and 'original_va'in x}
    srcpaths={pathlib.Path(p).name:(pathlib.Path(p),h) for p,h in platform['source_sha256'].items() if pathlib.Path(p).suffix=='.c'}
    gp_rows=[];setup=[];texts={};source_guards=[];header_aliases={};fn_source={}
    for hp,hh in platform['source_sha256'].items():
        if pathlib.Path(hp).suffix!='.h':continue
        p=PRODUCT/'experiments/tsl9-contract-model/src'/pathlib.Path(hp).name;pin(p,hh)
        header_aliases.update(re.findall(r'\b(\w+)\s*\([^;{}]*\)\s*__asm__\("([^"]+)"\)',p.read_text('utf-8')))
    for name,(staged,h) in sorted(srcpaths.items()):
        p=PRODUCT/'experiments/tsl9-contract-model/src'/name;pin(p,h);text=p.read_text('utf-8');texts[name]=text
        source_guards.append(dict(path=str(p),sha256=h))
        aliases={**header_aliases,**dict(re.findall(r'\b(\w+)\s*\([^;{}]*\)\s*__asm__\("([^"]+)"\)',text))}
        defs=list(re.finditer(r'\b(?:void|unsigned|int|uint32_t)\s+(\w+)\s*\([^;{}]*\)\s*\{',text))
        groups=collections.defaultdict(list)
        for n,line in enumerate(text.splitlines(),1):
            if not re.search(r'"[^"\n]*\bgp\b',line):continue
            a=parse_gp_asm(line)
            if a is None:setup.append(dict(source_file=str(p),line=n,opcode='li gp,0x20004000',address=GP,proof='R51 original reset metadata; current source constant'));continue
            pos=sum(len(z)+1 for z in text.splitlines()[:n-1]);d=next(x for x in reversed(defs) if x.start()<pos);fn=aliases.get(d[1],d[1])
            groups[fn].append((n,line,a))
        for fn,group in groups.items():
            decoded=gp_instructions(body(o,fn));assert len(group)==len(decoded),(name,fn,len(group),len(decoded))
            assert decoded==gp_instructions(body(cpp,fn)),('C/C++ GP instructions',fn)
            assert fn in originals,(name,fn)
            for (line,asm,a),b in zip(group,decoded):
                assert all(a[k]==b[k] for k in ('kind','reg','gp_offset','bytes')),(fn,a,b)
                pc=originals[fn]+b['offset'];m=re.search(r'# original (0x[0-9a-fA-F]+)',asm)
                if m:assert pc==int(m[1],16),(fn,pc,m[1])
                address=GP+a['gp_offset'];row=dict(address=address&0xffffffff,bytes=a['bytes'],gp_offset=a['gp_offset'],gp_relative=True,use=a['kind'],original_pc=pc,source_file=str(p),line=line,opcode=a['opcode'],register=a['reg'],function=fn,pc_basis='existing exact-body metadata + authored ELF offset',gp_wrapped=not(0<=address<1<<32),pointer_provider_required=False)
                row['regions']={k:classify(row['address'],row['bytes'],v) for k,v in layouts.items()}
                gp_rows.append(row)
        for i,d in enumerate(defs):
            fn_source[aliases.get(d[1],d[1])]=(str(p),text,d.start(),defs[i+1].start() if i+1<len(defs) else len(text))
    gp_rows.sort(key=lambda r:(r['source_file'],r['line']))
    assert len(gp_rows)==130 and len(setup)==1
    assert collections.Counter(x['use'] for x in gp_rows)==dict(read=41,write=33,address=56)
    result=dict(schema='R57-memory-witness-v1',passed=True,product_identity=dict(round=56,files=315,model_inputs=224,manifest_sha256=INPUTS[str(PRODUCT/'export-manifest.json')]),layouts=layouts,gp_base=GP,gp_rows=gp_rows,gp_setup=setup,counts=dict(gp_rows=len(gp_rows),direct_memory=74,address_only=56),source_guards=source_guards,source_sha256=INPUTS,original_data_read=False,original_executed=False,target_executed=False,emulated=False,network=False,hardware=False,compiled=False)
    identities={e['symbol']:dict(symbol=e['symbol'],original_base=int(e['original_base_candidates'][0],16),HI_addends_observed=[],pairs=[],minimum_fixed_window=None,dynamic_extent_unknown=True,allocation_proved=False) for e in inv['entries'] if e['category']=='original_numeric_data_identity'}
    pair_keys=set()
    for d in walk(platform):
        if 'original_va'not in d or 'name'not in d:continue
        fn=d['name'];b=body(o,fn);s=next(s for s in o['symbols'] if s['name']==fn)
        for p in d.get('pc_relative_pairs',[]):
            name=p['symbol']
            if name not in identities:continue
            key=(fn,p['hi_offset']);assert key not in pair_keys;pair_keys.add(key)
            target=p['original_target'];base=identities[name]['original_base'];assert target==base+p['addend']
            hi=[r for r in o['relocations'] if r['section']==s['section'] and r['offset']==s['value']+p['hi_offset']];lo=[r for r in o['relocations'] if r['section']==s['section'] and r['offset']==s['value']+p['lo_offset']]
            assert len(hi)==len(lo)==1 and hi[0]['type']==23 and hi[0]['symbol']==name and hi[0]['addend']==p['addend']
            assert lo[0]['type']==p['lo_type'] and lo[0]['symbol_section']==s['section'] and lo[0]['symbol_value']+lo[0]['addend']==s['value']+p['hi_offset']
            cs=next(v for v in cpp['symbols'] if v['name']==fn)
            chi=[r for r in cpp['relocations'] if r['section']==cs['section'] and r['offset']==cs['value']+p['hi_offset']];clo=[r for r in cpp['relocations'] if r['section']==cs['section'] and r['offset']==cs['value']+p['lo_offset']]
            assert len(chi)==len(clo)==1 and chi[0]['type']==23 and chi[0]['symbol']==name and chi[0]['addend']==p['addend']
            assert clo[0]['type']==p['lo_type'] and clo[0]['symbol_section']==cs['section'] and clo[0]['symbol_value']+clo[0]['addend']==cs['value']+p['hi_offset']
            assert pair_use(body(cpp,fn),p)==pair_use(b,p)
            use=pair_use(b,p);file,text,start,end=fn_source[fn]
            # Tie each source occurrence to the function's exact original PC comment,
            # or the function's own local HI anchor for older source style.
            pc=d['original_va']+p['hi_offset'];source_lines=text.splitlines();matches=[];position=0
            for ln,t in enumerate(source_lines,1):
                if start<=position<end and re.search(r'%pcrel_hi\('+re.escape(name)+r'(?=[+\-)])',t):matches.append(ln)
                position+=len(t)+1
            siblings=sorted((q for q in d.get('pc_relative_pairs',[]) if q['symbol']==name),key=lambda q:q['hi_offset'])
            assert len(matches)==len(siblings),(fn,name,len(matches),len(siblings))
            source_line=matches[next(i for i,q in enumerate(siblings) if q['hi_offset']==p['hi_offset'])]
            comment=re.search(r'# original (0x[0-9a-fA-F]+)',source_lines[source_line-1])
            if comment:assert int(comment[1],16)==pc
            row=fixed_window(target,use['bytes'],layouts,symbol=name,addend=p['addend'],function=fn,original_hi_pc=pc,original_lo_pc=d['original_va']+p['lo_offset'],hi_type=23,lo_type=p['lo_type'],own_anchor_verified=True,source_file=file,source_line=source_line,source_line_candidates=matches,**{k:v for k,v in use.items() if k!='bytes'})
            identities[name]['pairs'].append(row)
    assert len(identities)==36 and all(v['pairs'] for v in identities.values())
    for e in identities.values():
        e['HI_addends_observed']=sorted(set(p['addend'] for p in e['pairs']))
        e['original_base_regions']={k:classify(e['original_base'],0,v) for k,v in layouts.items()}
        windows=[p for p in e['pairs'] if p['bytes']]
        if windows:
            a=min(p['address'] for p in windows);z=max(p['address']+p['bytes'] for p in windows)
            covered=set(q for p in windows for q in range(p['address'],p['address']+p['bytes']))
            e['minimum_fixed_window']=dict(start=a,end_exclusive=z,span_bytes=z-a,distinct_observed_bytes=len(covered),contains_unobserved_gaps=len(covered)<z-a,meaning='envelope of direct LO accesses only; never an allocation')
    derived=[]
    for r in gp_rows:
        if r['use']!='address':continue
        b=body(o,r['function']);off=r['original_pc']-originals[r['function']];n=4 if int.from_bytes(b[off:off+2],'little')&3==3 else 2;m=memory_instruction(b,off+n)
        if not m or REGS[m['rs1']]!=r['register']:continue
        address=(r['address']+m['displacement'])&0xffffffff
        # The loaded scalar may itself be a pointer; only the GP384 callback
        # cell and GP84 callback-record pointer are proven by their consumers.
        pointer=r['gp_offset'] in (84,384) and m['use']=='read'
        use='pointer-load' if pointer else m['use']
        derived.append(fixed_window(address,m['bytes'],layouts,gp_offset=address-GP,gp_relative=True,use=use,original_pc=r['original_pc']+n,address_producer_pc=r['original_pc'],source_file=r['source_file'],address_producer_line=r['line'],source_line=r['line']+1,function=r['function'],pointer_provider_required=pointer,gp_wrapped=False,proof='immediately following authored load/store with same address register; no intervening instruction',dynamic_target_extent_unknown=pointer))
    low_ram=[]
    for fn,offset,address,file,line in [('tsl9_entry_main_8180',0x18,0x20000000,'target_runtime_entry.c',78),('tsl9_ble_bb_irq',4,0x20000004,'target_irq.c',14)]:
        b=body(o,fn);m=memory_instruction(b,offset);assert m and m['use']=='read' and m['bytes']==4
        low_ram.append(fixed_window(address,4,layouts,use='pointer-load',gp_relative=False,gp_offset=0,original_pc=originals[fn]+offset,source_file=str(PRODUCT/'experiments/tsl9-contract-model/src'/file),source_line=line,function=fn,pointer_provider_required=True,proof='existing exact body constant LUI base and word load',provider_population_unverified=True))
    linker=[]
    for name,field in [('__tsl9_data_load','data_load'),('__tsl9_data_start','data_start'),('__tsl9_data_end','data_end'),('__tsl9_bss_start','bss_start'),('__tsl9_bss_end','bss_end'),('__tsl9_rom_entry','rom_entry')]:
        linker.append(dict(symbol=name,role='ROM control transfer' if field=='rom_entry' else 'reset copy/clear linker boundary',original_values={k:v[field] for k,v in layouts.items()},original_metadata_only=True,new_image_binding_proved=False,point_classification={k:classify(v[field],0,v) for k,v in layouts.items()}))
    coincidences=[]
    for e in identities.values():
        for p in e['pairs']:
            for f in identities.values():
                if e['symbol']!=f['symbol'] and p['address']==f['original_base']:
                    row=dict(address=p['address'],from_symbol=e['symbol'],addend=p['addend'],equals_symbol_base=f['symbol'],original_hi_pc=p['original_hi_pc'],ownership_or_allocation_proved=False)
                    if row not in coincidences:coincidences.append(row)
    witness=dict(schema='R57-numeric-and-linker-witness-v1',passed=True,product_identity=result['product_identity'],layouts=layouts,numeric_identities=list(identities.values()),linker_contracts=linker,gp_fixture=dict(path=str(OWN/'gp-rows.json'),rows=130,direct_memory=74,address_only=56),derived_gp_fixed_windows=derived,low_RAM_observed_pointer_cells=low_ram,synthetic_negative_control=dict(address=0x20000008,bytes=4,original_pc=None,observed_native_access=False,provider_or_reservation_decided=False,provenance='R51 host range-classifier synthetic negative fixture only'),numeric_point_coincidences=coincidences,C790_shared_identity=dict(symbol='__tsl9_config_records',original_base=0x2000c790,alias_allocated=False,structure_or_ownership_proved=False),C91C_raw_ROM_operand=dict(symbol='__tsl9_feature_state_c91c',address=0x2000c91c,bytes=0,use='address',raw_a2=52,raw_units_known=False,ROM_target=0x40048,original_address_producer_pc=0x1837a,conditional_byte_unit_endpoint=0x2000c950,equals_original_Runtime_BSS_end=True,actual_write_span_proved=False,allocation_proved=False),limits=['No initialized data, callback table, RF lookup, opaque constant or new original instruction bytes opened.','Fixed windows are observations, never allocations, whole structures, lifetimes, pointer-provider initialization, physical RAM, ROM identity, stack capacity or final linker proof.','BOOT and Runtime metadata differ; neither supplies an automatic new-image binding.'],source_sha256=INPUTS,original_executed=False,target_executed=False,emulated=False,network=False,hardware=False,compiled=False)
    assert all(sha(p)==h for p,h in INPUTS.items())
    out=OWN/'gp-rows.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    wout=OWN/'witness.json';wout.write_text(json.dumps(witness,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,gp_output=str(out),gp_sha256=sha(out),gp_bytes=out.stat().st_size,counts=result['counts'],witness_output=str(wout),witness_sha256=sha(wout),witness_bytes=wout.stat().st_size,numeric_identities=36,linker_contracts=6,HI_LO_pairs=len(pair_keys),derived_GP_windows=len(derived))))

if __name__=='__main__':main()
