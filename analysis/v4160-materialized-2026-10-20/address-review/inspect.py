"""Raw PCREL candidate scan plus exact caller-use evidence, no execution/emulation."""
import hashlib,json,struct,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2]
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
raw=FW.read_bytes();assert len(raw)==76800 and SHA(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
def data(va,n):return raw[va-0x8000:va-0x8000+n]
targets={0x8614,0x8c82,0x9ad2,0x16f00,0x172b6,0x19dec,0x19dfc,0x1ab34};hits=[]
for off in range(0,len(raw)-7,2):
    hi,lo=struct.unpack_from('<II',raw,off)
    if hi&127!=0x17 or hi>>7&31==0 or hi>>7&31!=lo>>15&31 or lo&127 not in (3,0x13,0x23):continue
    imm=SX(((lo>>25)<<5)|((lo>>7)&31),12) if lo&127==0x23 else SX(lo>>20,12)
    va=0x8000+off;addr=(va+SX(hi&0xfffff000,32)+imm)&0xffffffff
    if addr in targets:hits.append(dict(highPC=va,lowPC=va+4,target=addr,high_word=hi,low_word=lo,raw_hex=raw[off:off+8].hex(),raw_candidate_only=True))
assert len(hits)==12
known={0x8614:[0x8ec8,0x8f82,0x8f98],0x8c82:[0x8ff0],0x9ad2:[0x9b08,0x9b6e],0x16f00:[0x1705e],0x172b6:[0x173bc],0x19dec:[0x8db4,0x8ee8],0x19dfc:[0x8fbc],0x1ab34:[0x8f44]}
assert {v:sorted(h['highPC'] for h in hits if h['target']==v) for v in targets}==known
slices=[('main_init',0x8e88,0x9008),('argument_9ad2',0x9b4e,0x9b8e),('argument_16f00',0x17040,0x17070),('argument_172b6',0x173a2,0x173ca),('dispatch_store',0x9124,0x9180),('dispatch_read',0x901a,0x907a),('additional_19dec_caller',0x8da6,0x8dc4),('additional_9ad2_caller',0x9b02,0x9b36)]
replays=[]
for name,start,end in slices:
    args=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c',f'e scr.color=0; pDj {end-start} @ {hex(start)}; q',str(FW)]
    p=subprocess.run(args,capture_output=True,check=True);ops=json.loads(p.stdout)
    for op in ops:assert bytes.fromhex(op['bytes'])==data(op['addr'],op['size'])
    (ROOT/(name+'-r2.json')).write_text(json.dumps(ops,indent=2)+'\n');replays.append(args)
# Concrete index chain: source byte &3; skip==3; ADD to base; signed LB.
assert data(0x8f32,12).hex()=='938741059c430d4783c77700'
assert data(0x8f3e,6).hex()=='8d8b638fe700'
assert data(0x8f44,14).hex()=='17270100130707bfba9783850700'
assert data(0x8f58,6).hex()=='c205c1818297'
assert {v&3 for v in range(256) if (v&3)!=3}=={0,1,2}
view=data(0x1ab34,3)
rows=[dict(address=0x8614,PCREL_highPC=[0x8ec8,0x8f82,0x8f98],use='a0 passed to indirect calls8ED0/8F8A/8FA0 loaded from ROM-slot0x40080; returned a0 stored GP+157/+148/+152',classification='materialized address argument; caller alone does not prove callback/code/data semantics or body',extent_proved=None),dict(address=0x8c82,PCREL_highPC=[0x8ff0],use='a0 to indirect call8FF8 from ROM-slot40080; returned a0 stored GP+144',classification='opaque address argument; code entry independently delegated',extent_proved=None),dict(address=0x9ad2,PCREL_highPC=[0x9b6e],use='a0 to direct9124 with a1=0,a2=5000,a3=0;9124 stores this a0 as record+4 and901A reads/calls record+4 indirectly',classification='callback-address use chain supported locally, but actual body/ABI delegated',extent_proved=None),dict(address=0x16f00,PCREL_highPC=[0x1705e],use='a0 to indirect1706A from ROM-slot40080; returned a0 stored GP+363',classification='opaque address argument; body/ABI not proved by ROM registration pattern',extent_proved=None),dict(address=0x172b6,PCREL_highPC=[0x173bc],use='a0 to indirect173C4 from ROM-slot40080; returned a0 stored GP+365',classification='opaque address argument; body/ABI not proved by caller',extent_proved=None),dict(address=0x19dec,PCREL_highPC=[0x8ee8],use='a2 address, a1=13, a0=774 passed to8EF6 via runtime pointer atROM-slot40174',classification='address argument only;13 is argument value, not proved byte count',caller_local_loads_from_target=[],extent_proved=None,proposed_13_byte_slice_sha256=SHA(data(0x19dec,13)),pointer_or_literal_roles='not established by caller; no provider generated'),dict(address=0x19dfc,PCREL_highPC=[0x8fbc],use='a3 address,a2=16,a1=4,a0=GP passed to8FCC via runtime pointer atROM-slot40130',classification='address argument only;16/4 units and callback structure semantics unproved',caller_local_loads_from_target=[],extent_proved=None,proposed_16_byte_slice_sha256=SHA(data(0x19dfc,16)),pointer_or_literal_roles='word-looking values alone do not prove pointer roles; no provider generated'),dict(address=0x1ab34,PCREL_highPC=[0x8f44],use='8F3A LBU runtime source;8F3E ANDI3;8F40 branch skips3;8F4C base+index;8F4E signed LB intoa1;8F58/5A retain low16bits then8F5C pass toa0=25 ROM-slot40154',classification='bounded caller-local readonly byte lookup view',index_domain=[0,1,2],signed_load=True,extent_proved=dict(start=0x1ab34,end_exclusive=0x1ab37,bytes=3,scope='minimum enclosing view for all reachable local index values, not original object extent'),bytes_hex=view.hex(),sha256=SHA(view),pointer_or_literal_roles='literal byte values loaded directly; no pointer-word relocation')]
for row in rows:row['PCREL_highPC']=known[row['address']]
next(r for r in rows if r['address']==0x19dec)['additional_use']='8DB4/8DB8 also forms a2=19DEC;8DBC a1=13,8DBE a0=774;8DC2 C.JALR via ROM-slot40174. Same unproved ROM read extent.'
next(r for r in rows if r['address']==0x9ad2)['additional_use']='9B08/9B0C forms a0=9AD2;9B12 direct90B0 compares it against record+4 entries for removal. Raw pointer identity use, no direct execution here.'
report=dict(schema='ID2966-eight-opaque-caller-use-evidence-v1',source_path=str(FW),source_sha256=SHA(raw),model_base=0x8000,raw_two_aligned_AUIPC_candidates=hits,rows=rows,only_bounded_data_provider=dict(address=0x1ab34,bytes=3,sha256=SHA(view)),replay_commands=replays,r2_sha256=SHA(R2.read_bytes()),limits=['Raw candidate scan covers only adjacent AUIPC+I/S pairs at2-byte offsets, not every possible reference mechanism','Matched raw candidates validated against retained caller code; no unbounded code enumeration','Unknown ROM pointer values/body/ABI/read-write effects remain unknown','No original data-object length/type, hardware mapping or physical flash readonly proof','3B is caller-local read-view bound; unknownROM consuming resulting scalar does not enlarge this local memory read'],network=False,target_execution=False,emulation=False,hardware=False,D_mutation=False)
(ROOT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(PCREL_candidates=len(hits),bounded_data_bytes=3,bounded_data_hex=view.hex(),review_sha256=SHA((ROOT/'review.json').read_bytes())),indent=2))
