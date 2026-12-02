"""Bounded static decode of only the two explicitly admitted R58 code ranges.
No target execution, CPU emulation, callee/data read, or package operation.
"""
import hashlib,json,pathlib,struct
OWN=pathlib.Path(__file__).resolve().parent
ROUND=OWN.parent;ROOT=OWN.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
EXPECTED='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v
def cj(a):return sx(((a>>12)&1)<<11|((a>>11)&1)<<4|((a>>9)&3)<<8|((a>>8)&1)<<10|((a>>7)&1)<<6|((a>>6)&1)<<7|((a>>3)&7)<<1|((a>>2)&1)<<5,12)
def cb(a):return sx(((a>>12)&1)<<8|((a>>10)&3)<<3|((a>>5)&3)<<6|((a>>3)&3)<<1|((a>>2)&1)<<5,9)
def decode(raw,start):
 rows=[];off=0
 while off<len(raw):
  a=int.from_bytes(raw[off:off+2],'little');n=4 if a&3==3 else 2;pc=start+off;r=dict(pc=pc,bytes=raw[off:off+n].hex(),size=n)
  if n==4:
   w=int.from_bytes(raw[off:off+n],'little');op=w&127;rd=(w>>7)&31;rs1=(w>>15)&31;rs2=(w>>20)&31;f=(w>>12)&7
   if op==111:
    im=sx(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21);r.update(kind='direct-jump',rd=rd,target=(pc+im)&0xffffffff)
   elif op==99:
    im=sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13);r.update(kind='branch',rs1=rs1,rs2=rs2,funct3=f,target=(pc+im)&0xffffffff)
   elif op in (23,55):r.update(kind='AUIPC'if op==23 else'LUI',rd=rd,immediate=w&0xfffff000)
   elif op==19 and f==0:r.update(kind='ADDI',rd=rd,rs1=rs1,immediate=sx(w>>20,12))
   elif op in (3,35):r.update(kind='read'if op==3 else'write',register=rd if op==3 else rs2,base=rs1,memory_width={0:1,1:2,2:4,4:1,5:2}[f],immediate=sx(w>>20,12)if op==3 else sx((w>>25)<<5|(w>>7)&31,12))
  else:
   q=a&3;f=a>>13
   if q==1 and f in(1,5):r.update(kind='direct-jump',rd=1 if f==1 else 0,target=(pc+cj(a))&0xffffffff)
   elif q==1 and f in(6,7):r.update(kind='branch-zero',rs1=8+((a>>7)&7),equal=f==6,target=(pc+cb(a))&0xffffffff)
   elif q==2 and f==4 and(a>>2)&31==0:
    r.update(kind='indirect-jump',rd=1 if(a>>12)&1 else 0,rs1=(a>>7)&31)
   elif q==0 and f in(2,6):r.update(kind='read'if f==2 else'write',register=8+((a>>2)&7),base=8+((a>>7)&7),memory_width=4,immediate=((a>>10)&7)<<3|((a>>6)&1)<<2|((a>>5)&1)<<6)
   elif q==2 and f==6:r.update(kind='write',register=(a>>2)&31,base=2,memory_width=4,immediate=((a>>9)&15)<<2|((a>>7)&3)<<6)
  rows.append(r);off+=n
 assert off==len(raw)
 return rows
def capture(name,start,end,count):
 p=ROUND/name;d=json.loads(p.read_text('utf-8'));assert d['passed']and d['runtime_sha256']==EXPECTED and(d['start'],d['end_exclusive'])==(start,end)
 with BIN.open('rb')as f:f.seek(start-0x8000);raw=f.read(end-start)
 decoded=decode(raw,start);assert len(decoded)==count
 assert [(r['pc'],r['size'],r['bytes'])for r in decoded]==[(r['addr'],r['size'],r['bytes'])for r in d['rows']]
 return dict(start=start,end_exclusive=end,code_bytes=len(raw),instructions=count,code_sha256=hashlib.sha256(raw).hexdigest(),source_packet=str(p),source_packet_sha256=sha(p)),decoded
def main():
 hal,rows=capture('hal-init-code-candidate.json',0x19736,0x1986a,106)
 helper,helperrows=capture('hal-irq-helper-code-candidate.json',0x18e5a,0x18e78,12)
 by={r['pc']:r for r in rows};hb={r['pc']:r for r in helperrows}
 direct=[r for r in rows if r.get('kind')=='direct-jump'];assert [(r['pc'],r['rd'],r['target'])for r in direct]==[(0x1975c,0,0x1975c),(0x19808,1,0x18caa),(0x19834,0,0x19834),(0x19844,0,0x19844),(0x1984c,1,0x18e5a)]
 branches=[r for r in rows if r.get('kind')in('branch','branch-zero')]
 assert [(r['pc'],r['target'])for r in branches]==[(0x1975a,0x1975e),(0x19822,0x19812),(0x19828,0x19834),(0x19830,0x19836),(0x19842,0x19846)]
 assert all(hal['start']<=r['target']<hal['end_exclusive']for r in branches)
 assert [(r['pc'],r['rd'],r['rs1'])for r in rows if r.get('kind')=='indirect-jump']==[(0x19758,1,15),(0x1978c,1,15),(0x19840,1,15),(0x19868,0,1)]
 pairs=[]
 expected=[(0x19750,0x1a7a0,'opaque version address only'),(0x1978e,0x2000418c,'numeric heap address only'),(0x197ca,0x194ee,'opaque callback address only'),(0x197d4,0x19512,'opaque callback address only'),(0x197e6,0x19544,'opaque callback address only'),(0x197f8,0x1950c,'existing exact shared callback body')]
 for pc,target,role in expected:
  hi=by[pc];lo=by[pc+4];assert hi['kind']=='AUIPC'and lo['kind']=='ADDI'and hi['rd']==lo['rd']==lo['rs1']
  actual=(pc+hi['immediate']+lo['immediate'])&0xffffffff;assert actual==target
  pairs.append(dict(hi_pc=pc,lo_pc=pc+4,original_target=actual,register=hi['rd'],role=role,new_allocation_or_physical_binding=False))
 assert by[0x19740]['kind']=='write'and(by[0x19740]['register'],by[0x19740]['base'],by[0x19740]['immediate'],by[0x19740]['memory_width'])==(15,3,384,4)
 assert(by[0x1973a]['register'],by[0x1973a]['base'],by[0x1973a]['immediate'],by[0x1973a]['memory_width'])==(15,15,8,4)
 assert by[0x19816]['kind']=='read'and by[0x19816]['memory_width']==1
 assert by[0x1981e]['kind']=='write'and by[0x1981e]['memory_width']==1 and by[0x1981e]['immediate']==23
 # Check the helper's only branch and both word-wide register writes.
 assert hb[0x18e5a]['kind']=='branch-zero'and hb[0x18e5a]['target']==0x18e68
 assert [(r['pc'],r['immediate'],r['memory_width'])for r in helperrows if r.get('kind')in('read','write')]==[(0x18e60,20,4),(0x18e64,20,4),(0x18e6c,20,4),(0x18e74,20,4)]
 assert all(r['rs1']==1 and r['rd']==0 for r in helperrows if r.get('kind')=='indirect-jump')
 events=[dict(pc=0x19740,event='RAM8 word copied to GP+384; entry GP required'),dict(pc=0x19758,event='ROM4003C call; raw a0=word loaded40034, a1=1A7A0, a2=21; zero result loops'),dict(pc=0x19762,event='fresh 4002202C RMW #1, mask8FFFFFFF'),dict(pc=0x1976e,event='fresh 4002202C RMW #2, OR30000000'),dict(pc=0x1977c,event='fresh 4002202C RMW #3, OR03000000'),dict(pc=0x1978c,event='ROM40048 call with a0=SP+16,a1=0,a2=64; units/effects unknown'),dict(pc=0x197c8,event='fresh ROM4007C word stored at SP+52, not called here'),dict(pc=0x19808,event='opaque18CAA called with a0=SP+8; body/data not read'),dict(pc=0x19812,event='six byte transfers from SP+8..13 to SP+40..45; actual contents unread'),dict(pc=0x19826,event='check SP+16 nonzero and unsigned halfword SP+20 >=1000hex; failure loops19834'),dict(pc=0x19840,event='fresh ROM400A4 call with a0=SP+16; nonzero result loops19844'),dict(pc=0x1984c,event='local helper18E5A(64,1): RMW40021014 OR40hex'),dict(pc=0x1985c,event='word write E000E104=80000000 after RA/s0 restoration'),dict(pc=0x19862,event='word write E000E108=1; thenSP+=96 andRET')]
 result=dict(schema='R58-independent-HAL-ordered-contract',passed=True,hal=hal,helper=helper,all_original_bytes_read=338,full_image_hash_independently_recomputed=False,fixed_Runtime_digest_from_source_packets=EXPECTED,direct_edges=direct,conditional_edges=branches,pc_relative_pairs=pairs,ordered_events=events,frame=dict(bytes=96,s0_save_pc=0x1973e,s0_offset=88,ra_save_pc=0x1974c,ra_offset=92,restore_before_final_MMIO=True,partial_configuration_initialization=True,ROM64_operand_not_proved_bytecount=True),heap_raw_fields=dict(address=0x2000418c,raw_halfword_at_SP20=0x7000,conditional_byte_unit_endpoint=0x2000b18c,equals_existing_BLE_state_numeric_base=True,allocation_or_units_proved=False),helper_contract=dict(a1_nonzero='W32[40021014]=freshR32[40021014] OR raw_a0',a1_zero='W32[40021014]=freshR32[40021014] AND bitwiseNOT(raw_a0)',priority_or_physical_peripheral_identity_proved=False),unknowns=['Actual RAM8 contents/populator/callability and entry GP/stack/ROM/callee-saved retention.','No new initialized/version/identity data or 18CAA/194EE/19512/19544 bodies read.','ROM raw return/memory effects and parameter units remain opaque.','Conditional loops may not terminate; this is no physical initialization or final ELF/BIN proof.'],source_sha256={str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),hal['source_packet']:hal['source_packet_sha256'],helper['source_packet']:helper['source_packet_sha256']},target_compiled=False,target_executed=False,emulated=False,network=False,hardware=False,complete_18CAA_or_identity_logic_reconstructed=False)
 p=OWN/'hal-contract.json';p.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,output=str(p),bytes=p.stat().st_size,sha256=sha(p),body_bytes=338,instructions=118,pairs=6,direct_calls=2,self_loops=3)))

if __name__=='__main__':main()
