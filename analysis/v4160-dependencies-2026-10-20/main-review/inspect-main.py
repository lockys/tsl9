"""Bounded offline main/one-level startup CFG evidence; no firmware execution."""
import ast,hashlib,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
functions=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/clock-review/inspect-clock.py'
tree=ast.parse(functions.read_text(encoding='utf-8'))
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef)],type_ignores=[]),str(functions),'exec'))
raw=FW.read_bytes();assert sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667' and len(raw)==76800
ranges=[('main',0x9008,0x901a),('call_chain_9250',0x9250,0x9290),('loop_dispatch_8180',0x8180,0x81aa)]
views={}
for name,start,end in ranges:
    args=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c',f'e scr.color=0; pDj {end-start} @ {hex(start)}; q',str(FW)]
    p=subprocess.run(args,capture_output=True,check=True);rows=json.loads(p.stdout)
    (OUT/(name+'-r2.json')).write_text(json.dumps(rows,indent=2)+'\n')
    instructions=[];calls=[];edges=[];pos=start
    for op in rows:
        assert op['addr']==pos
        h=int.from_bytes(raw[pos-0x8000:pos-0x8000+2],'little');n=4 if h&3==3 else 2
        b=raw[pos-0x8000:pos-0x8000+n];assert n==op['size'] and b.hex()==op['bytes']
        c=decode_control(b,pos)
        i=dict(VA=pos,file_offset=pos-0x8000,offset=pos-start,size=n,bytes=b.hex(),disassembly=op['disasm'])
        if c:
            i['control']=c
            if 'target' in c:
                if c.get('rd')==1:
                    calls.append(dict(sourcePC=pos,bytes=b.hex(),target=c['target'],return_PC=pos+n,kind=c['kind']))
                    edges.append(dict(source=pos,target=pos+n,kind='callee-return-continuation-conditional'))
                else:edges.append(dict(source=pos,target=c['target'],kind='direct-transfer'))
            elif c['kind']=='c.jalr' or c['kind']=='jalr' and c.get('rd')==1:
                calls.append(dict(sourcePC=pos,bytes=b.hex(),target=None,return_PC=pos+n,kind=c['kind'],runtime_target_unknown=True))
                edges.append(dict(source=pos,target=pos+n,kind='indirect-callee-return-continuation-conditional'))
            elif c.get('return_via_ra'):edges.append(dict(source=pos,target=None,kind='return-via-current-ra'))
            else:edges.append(dict(source=pos,target=None,kind='unknown-indirect-transfer'))
        else:edges.append(dict(source=pos,target=pos+n,kind='fallthrough'))
        instructions.append(i);pos+=n
    assert pos==end
    views[name]=dict(start=start,end_exclusive=end,bytes=end-start,sha256=sha(raw[start-0x8000:end-0x8000]),raw_hex=raw[start-0x8000:end-0x8000].hex(),instruction_count=len(instructions),instructions=instructions,calls=calls,CFG_edges=edges,replay_command=args)
m=views['main'];assert m['raw_hex']=='411106c69124eff02f97b240014541018280' and m['instruction_count']==8
assert [(c['sourcePC'],c['target']) for c in m['calls']]==[(0x900c,0x9250),(0x900e,0x8180)]
assert m['CFG_edges'][-1]['kind']=='return-via-current-ra'
m['direct_data_dependencies']=[];m['boundary_evidence']='Entry9008 from reset mepc; exact two-call linear wrapper ends RET9018. No branch targets at/after901A reachable from this intraprocedural entry.901A begins separate prologue.'
m['recommended_native_relocations']=[dict(offset=4,type_number=45,type='R_RISCV_RVC_JUMP',target_VA=0x9250,preserve_original_C_JAL_link_register=True),dict(offset=6,type_number=17,type='R_RISCV_JAL',target_VA=0x8180)]
c=views['call_chain_9250'];assert len(c['calls'])==14 and c['CFG_edges'][-1]==dict(source=0x928c,target=0x17bf6,kind='direct-transfer')
c['tail_obligation']=dict(sourcePC=0x928c,bytes='6fe0b016',target=0x17bf6,kind='JAL x0 after restoring saved ra/sp',body_not_in_this_view=True,return_to_main_depends_on_tail_callee=True)
c['direct_data_dependencies']=[]
l=views['loop_dispatch_8180'];assert len(l['calls'])==3 and [(q['sourcePC'],q['target']) for q in l['calls']]==[(0x819c,None),(0x819e,0x17002),(0x81a2,0x12c58)]
assert l['CFG_edges'][-1]==dict(source=0x81a8,target=0x8198,kind='direct-transfer')
l['data_dependencies']=[dict(sourcePC=0x818c,bytes='37090020',role='numeric RAM pointer-slot base',address=0x20000000),dict(sourcePC=0x8198,bytes='83270900',role='32-bit pointer load feeding JALR819C',address=0x20000000,contents_unknown=True),dict(sourcePC=0x81a6,bytes='80c0',role='32-bit MMIO store',address=0x40003000,value=0xaaaa,physical_peripheral_identity_unknown=True)]
l['boundary_evidence']='Exact closed intraprocedural loop through8198..81A8; no RET.81AA is separate entry not reached by fallthrough from unconditional81A8 jump. No proof of interprocedural termination or external asynchronous behavior.'
report=dict(schema='independent-ID2966-main-and-one-level-CFG-v1',passed=True,source_path=str(FW),firmware_bytes=len(raw),firmware_sha256=sha(raw),format='raw RV32 variable-width instruction image, address model base0x8000 inherited from prior raw-vector/reset evidence; r2 -m alone is not physical-mapping proof',views=views,next_safe_native_component=dict(name='main wrapper',entry=0x9008,end_exclusive=0x901a,bytes=18,required_direct_code_providers=[0x9250,0x8180],direct_data_providers=[],source_generation_performed=False),roles=dict(main='Two-call wrapper, then conditional normal-return epilogue; high-level application role inferred from reset mepc target',call_chain_9250='Ordered call chain before loop dispatch; initialization role is a sequencing inference, individual callee roles unproved',loop_dispatch_8180='Repeated RAM0-indirect call, two direct callees and numeric MMIO store; does not prove scheduler/event semantics'),unknowns=['Main call-return continuation is retained conservatively; 8180 visible CFG loops forever if all its calls return','Direct callees listed by source PC/raw bytes only; their bodies/data/transitive closure not supplied by this report','9250 tail17BF6 must not be confused with fallthrough into9290','RAM0 pointer runtime value/body/ABI and resident ROM remain unknown','Previous four dynamic platform pointer sites remain unresolved; this layer adds RAM0 dynamic call819C','Physical memory/MMIO identity, IRQ ABI, stack validity, whole-firmware closure and OTA are unproved'],tools=dict(r2_path=str(R2),r2_sha256=sha(R2.read_bytes())),network=False,target_execution=False,emulation=False,hardware=False,D_mutation=False)
handoff=raw[0x18724-0x8000:0x18734-0x8000]
assert handoff.hex()=='9712ffff9382428e739012346f70120d'
report['startup_handoff_evidence']=dict(start=0x18724,raw_hex=handoff.hex(),main_address_pair_PC=[0x18724,0x18728],main_numeric_target=0x9008,mepc_write_PC=0x1872c,mepc_raw_word='73901234',resident_ROM_transfer_PC=0x18730,resident_ROM_raw_word='6f70120d',resident_ROM_target=0x40000,link_register='x0: no new ra written by transfer',ROM_body_and_handoff_ra_contract_unknown=True,main_RET_target='original entry-time ra preserved by wrapper, not proved host main-return ABI')
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'main_sha256':m['sha256'],'main_bytes':18,'report_sha256':sha((OUT/'review.json').read_bytes()),'callchain_direct_count':len(c['calls']),'loop_bytes':l['bytes']},indent=2))
