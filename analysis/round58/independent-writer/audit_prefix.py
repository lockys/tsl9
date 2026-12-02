"""Independent five-instruction decode of the explicitly admitted 14-byte prefix.
Only [19736,19744) is read from the original Runtime. No original data or other
instruction byte is opened; full-image identity is inherited from sealed/current
parent metadata, not claimed as an independent whole-file hash in this pass.
"""
import hashlib,json,pathlib,struct
OWN=pathlib.Path(__file__).resolve().parent
ROUND=OWN.parent
ROOT=OWN.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
PREFIX=ROUND/'provider-prefix.json'
EXPECTED='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v
def main():
 parent=json.loads(PREFIX.read_text('utf-8'));assert parent['passed'] and parent['runtime_sha256']==EXPECTED
 start=0x19736;end=0x19744
 with BIN.open('rb')as f:f.seek(start-0x8000);raw=f.read(end-start)
 assert len(raw)==14
 rows=[x for x in parent['rows']if start<=x['addr'] and x['addr']+x['size']<=end]
 assert [(x['addr'],x['size'])for x in rows]==[(0x19736,4),(0x1973a,2),(0x1973c,2),(0x1973e,2),(0x19740,4)]
 assert raw.hex()==''.join(x['bytes']for x in rows)
 w=struct.unpack_from('<I',raw,0)[0];assert w&127==55 and (w>>7)&31==15 and w&0xfffff000==0x20000000
 a=struct.unpack_from('<H',raw,4)[0];assert a&3==0 and a>>13==2
 rd=8+((a>>2)&7);rs1=8+((a>>7)&7);offset=(((a>>10)&7)<<3)|(((a>>6)&1)<<2)|(((a>>5)&1)<<6)
 assert(rd,rs1,offset)==(15,15,8)
 a=struct.unpack_from('<H',raw,6)[0];assert a&3==1 and a>>13==3 and(a>>7)&31==2
 delta=sx((((a>>12)&1)<<9)|(((a>>6)&1)<<4)|(((a>>5)&1)<<6)|(((a>>3)&3)<<7)|(((a>>2)&1)<<5),10);assert delta==-96
 a=struct.unpack_from('<H',raw,8)[0];assert a&3==2 and a>>13==6
 rs2=(a>>2)&31;offset=(((a>>9)&15)<<2)|(((a>>7)&3)<<6);assert(rs2,offset)==(8,88)
 w=struct.unpack_from('<I',raw,10)[0];assert w&127==35 and(w>>12)&7==2
 rs1=(w>>15)&31;rs2=(w>>20)&31;offset=sx(((w>>25)<<5)|((w>>7)&31),12);assert(rs1,rs2,offset)==(3,15,384)
 result=dict(schema='R58-independent-14-byte-provider-writer',passed=True,start=start,end_exclusive=end,bytes=raw.hex(),window_sha256=hashlib.sha256(raw).hexdigest(),original_file=str(BIN),runtime_image_expected_sha256=EXPECTED,full_image_hash_independently_recomputed=False,identity_basis='parent fixed-image digest plus exact admitted-window equality only',parent_prefix_sha256=sha(PREFIX),instructions=[dict(pc=0x19736,opcode='LUI',rd='a5',value=0x20000000),dict(pc=0x1973a,opcode='C.LW',rd='a5',base='a5',offset=8,memory_width=4,result='unread RAM[20000008] word'),dict(pc=0x1973c,opcode='C.ADDI16SP',rd='sp',delta=-96),dict(pc=0x1973e,opcode='C.SWSP',source='s0',offset_from_updated_sp=88,memory_width=4),dict(pc=0x19740,opcode='SW',source='a5',base='gp',offset=384,memory_width=4)],RAM8_to_GP384_word_transfer=True,load_to_store_a5_unchanged=True,GP_unmodified_in_window=True,no_ROM_or_external_call_in_window=True,conditional_numeric_destination=0x20004180,entry_GP_required=0x20004000,callable_pointer_or_provider_value_proved=False,RAM8_population_or_ROM_implementation_proved=False,complete_function_claim=False,other_original_bytes_or_initialized_data_read=False,target_executed=False,emulated=False,network=False,hardware=False,source_sha256={str(pathlib.Path(__file__).resolve()):sha(pathlib.Path(__file__).resolve()),str(PREFIX):sha(PREFIX)})
 p=OWN/'prefix-evidence.json';p.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,output=str(p),sha256=sha(p),bytes=p.stat().st_size,window=raw.hex(),writer_pc='0x19740')))

if __name__=='__main__':main()
