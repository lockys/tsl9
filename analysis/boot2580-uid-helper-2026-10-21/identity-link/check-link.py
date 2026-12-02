"""Offline raw/source link checker. No UID data, packet or target execution."""
import argparse, copy, hashlib, json, struct, subprocess, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BOOT=ROOT/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin'
APK=ROOT/'publish-tsl9/artifacts/apk/安卓-TSL电子模块-1.2.7-1.apk'
BSHA='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'
ASHA='10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee'
PKGSHA='6476a038c1861a431c5039b1644774cb60c338ce64ec64802955f069e19c37e3'
RANGES=[(0x1c4a,122),(0x2a28,120),(0x2ad0,142),(0x1848,234),(0x21be,414)]
NAMES=['BLE.init','index.onLoad','index.rxCallback','index.updater_require_context','device.getinfo','app.getUidUint8Array','updater.GetUidUint8Array','app.Dec2Hex']
sha=lambda b:hashlib.sha256(b).hexdigest()
sx=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
enc=lambda j:(json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
def need(v,m):
 if not v:raise AssertionError(m)
def u(b,pc,n=4):return int.from_bytes(b[pc-0x1000:pc-0x1000+n],'little')
def addi(b,p):
 x=u(b,p);need(x&0x707f==0x13,'ADDI opcode');return((x>>7)&31,(x>>15)&31,sx(x>>20,12))
def lui(b,p):
 x=u(b,p);need(x&127==0x37,'LUI opcode');return((x>>7)&31,x&0xfffff000)
def lw(b,p):
 x=u(b,p);need(x&0x707f==0x2003,'LW opcode');return((x>>7)&31,(x>>15)&31,sx(x>>20,12))
def clw(b,p):
 x=u(b,p,2);need(x&0xe003==0x4000,'C.LW opcode');return(8+((x>>2)&7),8+((x>>7)&7),((x>>10)&7)*8+((x>>6)&1)*4+((x>>5)&1)*64)
def cli(b,p):
 x=u(b,p,2);need(x&0xe003==0x4001,'C.LI opcode');return((x>>7)&31,sx(((x>>12)&1)*32+((x>>2)&31),6))
def cmv(b,p):
 x=u(b,p,2);need(x&0xf003==0x8002 and ((x>>2)&31)!=0,'C.MV opcode');return((x>>7)&31,(x>>2)&31)
def spmem(b,p,store=False):
 x=u(b,p,2);need(x&0xe003==(0xc002 if store else 0x4002),'SP word opcode')
 if store:return((x>>2)&31,((x>>9)&15)*4+((x>>7)&3)*64)
 return((x>>7)&31,((x>>12)&1)*32+((x>>4)&7)*4+((x>>2)&3)*64)
def spadd(b,p):
 x=u(b,p,2)
 if x&0xef83==0x6101:
  return sx(((x>>12)&1)*512+((x>>6)&1)*16+((x>>5)&1)*64+((x>>3)&3)*128+((x>>2)&1)*32,10)
 need(x&0xef83==0x0101,'C.ADDI SP opcode');return sx(((x>>12)&1)*32+((x>>2)&31),6)
def direct(b,p):
 x=u(b,p);h=x&65535
 if x&127==0x6f:
  d=((x>>31)&1)*0x100000+((x>>21)&1023)*2+((x>>20)&1)*0x800+((x>>12)&255)*0x1000
  return((x>>7)&31,p+sx(d,21))
 need(h&0xe003 in (0x2001,0xa001),'C.J/C.JAL opcode')
 d=((h>>12)&1)*2048+((h>>11)&1)*16+((h>>9)&3)*256+((h>>8)&1)*1024+((h>>7)&1)*64+((h>>6)&1)*128+((h>>3)&7)*2+((h>>2)&1)*32
 return(1 if h&0xe003==0x2001 else 0,p+sx(d,12))
def branch(b,p):
 x=u(b,p);need(x&127==0x63,'branch opcode');d=((x>>31)&1)*4096+((x>>25)&63)*32+((x>>8)&15)*2+((x>>7)&1)*2048
 return((x>>12)&7,(x>>15)&31,(x>>20)&31,p+sx(d,13))
def raw_gate(b):
 need(lui(b,0x1c4e)==(9,0x40000) and lui(b,0x1c56)==(8,0x1ffff000),'base addresses')
 need(clw(b,0x1c52)==(15,9,76) and lw(b,0x1c6e)==(6,9,76),'two fresh nominal slot loads')
 need(addi(b,0x1c5e)==(11,8,2028) and cli(b,0x1c62)==(12,8),'copy1 source/count')
 need(addi(b,0x1c68)==(11,8,2024) and addi(b,0x1c76)==(10,18,8) and cli(b,0x1c7c)==(12,6),'copy2 source/destination/count')
 need(cmv(b,0x1c64)==(18,10) and u(b,0x1c66,2)==0x9782 and u(b,0x1c80,2)==0x8302,'first linked/second tail indirect calls')
 need(spadd(b,0x1c4a)==-16 and spadd(b,0x1c7e)==16,'builder stack')
 for p,r,o in [(0x1c4c,9,4),(0x1c54,8,8),(0x1c5a,18,0),(0x1c5c,1,12)]:need(spmem(b,p,True)==(r,o),'builder save')
 for p,r,o in [(0x1c6c,8,8),(0x1c72,1,12),(0x1c74,9,4),(0x1c7a,18,0)]:need(spmem(b,p)==(r,o),'builder restore before tail')
 need(cli(b,0x1c82)==(15,14) and branch(b,0x1c84)==(1,11,15,0x1cc0),'len14 early reject')
 need(spadd(b,0x1c88)==-32 and spadd(b,0x1cb8)==32,'comparator stack')
 need(spmem(b,0x1c8a,True)==(8,24) and spmem(b,0x1c90,True)==(1,28),'comparator saves')
 need(direct(b,0x1c92)==(1,0x1c4a) and cli(b,0x1c96)==(13,14),'builder return and loop bound')
 need(u(b,0x1c9c)&0x707f==0x4003 and u(b,0x1ca4)&0x707f==0x4003,'input then expected LBU width')
 need(branch(b,0x1ca8)==(1,12,14,0x1cbc) and branch(b,0x1cae)==(1,15,13,0x1c98),'mismatch/loop branches')
 need(cli(b,0x1cb2)==(10,0) and cli(b,0x1cbc)==cli(b,0x1cc0)==(10,1),'raw0equal/raw1mismatch')
 need(spmem(b,0x1cb4)==(1,28) and spmem(b,0x1cb6)==(8,24) and u(b,0x1cba,2)==0x8082,'comparator return restore')
 need(cli(b,0x2a3a)==(10,18) and u(b,0x2a3c,2)==0x9782,'deviceinfo allocation18')
 need(cli(b,0x2a4c)==(12,18) and cli(b,0x2a4e)==(11,0),'deviceinfo nominal zero18')
 need(addi(b,0x2a58)==(10,8,4) and direct(b,0x2a70)==(1,0x1c4a),'builder into info+4')
 need(cmv(b,0x2a76)==(12,8) and cli(b,0x2a78)==(13,18) and addi(b,0x2a7a)==(11,0,160) and direct(b,0x2a7e)==(1,0x1848),'A0 response pointer/length')
 need(branch(b,0x2b04)==(0,11,14,0x2b16) and direct(b,0x2b1c)==(0,0x2a28),'normal A0 route')
 need(direct(b,0x22da)==(1,0x1c82) and direct(b,0x22ac)==(1,0x1c82),'S/U identity callsites')
 return True
def package(apk):
 data=apk.read_bytes();need(sha(data)==ASHA,'Original APK identity')
 with zipfile.ZipFile(apk) as z:
  inf=z.getinfo('assets/SaaA_embed/release_2_wx64f19032ca1ea79e.wxapkg');need(inf.file_size<2*1024*1024,'bounded package');p=z.read(inf)
 need(sha(p)==PKGSHA and p[0]==190 and p[13]==237,'package hash/header')
 index,body=struct.unpack_from('>II',p,5);n=struct.unpack_from('>I',p,14)[0];at=18;files={}
 for _ in range(n):
  size=struct.unpack_from('>I',p,at)[0];at+=4;need(size<4096 and at+size+8<=14+index,'index name bound');name=p[at:at+size].decode();at+=size;o,l=struct.unpack_from('>II',p,at);at+=8;need(name not in files and o>=14+index and o+l<=len(p),'member bound');files[name]=p[o:o+l]
 need(n==76 and at==14+index and 14+index+body==len(p),'all76 index extent')
 return files
def js_gate(rows):
 r={x['name']:x['source_utf8'] for x in rows}
 required={
 'BLE.init':['a.rxvar.buf=new Uint8Array(a.rxvar.len)','a.rxvar.buf[a.rxvar.index++]=i','t(a.rxvar.type,a.rxvar.buf)'],
 'index.onLoad':['a.init(this.rxCallback,this.connCallback,this.notifyCallback)'],
 'index.updater_require_context':['a=require("../../BDB12361BD32C12FDBD74B66CADFC052.js")','t=require("../../7FE9D4A3BD32C12F198FBCA429EFC052.js")'],
 'index.rxCallback':['case 160:case 161:case 163:','t.getinfo(i)'],
 'device.getinfo':['if(!(s.length<18))','this.deviceinfo.buf=s','this.deviceinfo.id=i.Dec2Hex(s.slice(4,16))','new Uint8Array(Object.values(this.deviceinfo.buf))'],
 'app.getUidUint8Array':['t.length>=18?t.slice(4,18):new Uint8Array(14)'],
 'app.Dec2Hex':['Array.prototype.map.call(t','("00"+t.toString(16)).substr(-2).toUpperCase()','.join(e)'],
 'updater.GetUidUint8Array':['i.getUidUint8Array(this.update.deviceinfo.buf)']}
 for name,ts in required.items():
  for t in ts:need(t in r[name],name+' source token')
 return True
def derive(boot,apk,source_root):
 b=boot.read_bytes();need(len(b)==12288 and sha(b)==BSHA,'BOOT2580 identity');raw_gate(b)
 sm=json.loads((HERE/'source-map.json').read_bytes());files=package(apk)
 for span in sm['native_spans']:
  p,n=span['originalVA'],span['bytes'];raw=b[p-0x1000:p-0x1000+n];need(sha(raw)==span['sha256'],'whole native source span')
  need(sum(r['width'] for r in span['instructions'])==n,'raw disassembly extent')
  for row in span['instructions']:need(b[row['pc']-0x1000:row['pc']-0x1000+row['width']].hex()==row['raw_hex'],'raw row')
 for r in sm['JS_sections']:
  text=files[r['package_member']].decode('utf8');s=text[r['original_start_codepoint']:r['original_end_codepoint']]
  need(s==r['source_utf8'] and sha(s.encode())==r['sha256'],'original literal source '+r['name'])
  need(text.count('\n',0,r['original_start_codepoint'])+1==r['original_line'],'literal line')
 js_gate(sm['JS_sections'])
 bc=(source_root/'boot_command.c').read_text(encoding='utf8');need('request(BC_IDENTITY,pc,0x1c82,2)' in bc and 'word((length-1u)&255u)' in bc,'current BC helper interface')
 source_offsets=list(range(4,12))+list(range(0,6))
 need(source_offsets[12:14]==source_offsets[0:2],'conditional repeated bytes mapping')
 negatives=[]
 for label,pc,value,width in [('copy1-length7',0x1c62,0x461d,2),('copy2-length5',0x1c7c,0x4615,2),('builder-second-source-shift',0x1c68,u(b,0x1c68)^0x100000,4),('comparator-length13',0x1c82,0x47b5,2),('builder-at-info-plus5',0x2a58,u(b,0x2a58)^0x100000,4),('response-length17',0x2a78,0x46c5,2),('wrong-success-one',0x1cb2,0x4505,2)]:
  bad=bytearray(b);bad[pc-0x1000:pc-0x1000+width]=value.to_bytes(width,'little');rejected=False
  try:raw_gate(bad)
  except AssertionError:rejected=True
  need(rejected,'actual raw gate mutant '+label);negatives.append({'name':label,'PC':pc,'rejected':True})
 bad=copy.deepcopy(sm['JS_sections']);next(r for r in bad if r['name']=='app.getUidUint8Array')['source_utf8']='getUidUint8Array:function(t){return t.slice(4,16)}'
 rejected=False
 try:js_gate(bad)
 except AssertionError:rejected=True
 need(rejected,'JS12byte mutant');negatives.append({'name':'control-helper-dropped-last2','rejected':True})
 return {'schema':'BOOT2580-original-deviceinfo-identity-link-v1','passed':True,'blocking_findings':[],
 'inputs':{'BOOT_bytes':12288,'BOOT_sha256':BSHA,'APK_sha256':ASHA,'wxapkg_sha256':PKGSHA,'current_boot_command_sha256':sha((source_root/'boot_command.c').read_bytes()),'source_map_sha256':sha((HERE/'source-map.json').read_bytes())},
 'BOOT_copy_requests':[{'PC':0x1c66,'nominal_slot':0x4004c,'source':0x1ffff7ec,'length':8,'destination':'output','continuation':0x1c68,'linked':True},{'PC':0x1c80,'nominal_slot':0x4004c,'source':0x1ffff7e8,'length':6,'destination':'output+8','continuation':'inherited caller RA (1C94 for comparator caller)','linked':False,'fresh_slot_load_PC':0x1c6e}],
 'conditional_symbolic_mapping':{'origin':0x1ffff7e8,'source_offset_for_output_index':source_offsets,'output12_13_equal_output0_1_only_under_pure_copy_and_stable_source':True,'actual_identity_bytes_used':False},
 'normal_info_link':{'command':160,'dispatch_branch_PC':0x2b04,'tail_PC':0x2b1c,'builder_entry':0x2a28,'nominal_allocator_slot':0x40070,'allocation_length':18,'identity_destination_offset':4,'identity_call_PC':0x2a70,'response_call_PC':0x2a7e,'response_entry':0x1848,'response_payload_bytes':18,'nominal_free_tail_PC':0x2a92,'nominal_free_slot':0x40068,'source_byte_link_conditional_on_provider_return_and_buffer_stability':True},
 'APK_link':{'BLE_payload_callback':'t(rxvar.type,rxvar.buf) after frame checksum; no transport header in buf','index_route':'A0/A1/A3 -> device.getinfo(i)','display':'Dec2Hex(s.slice(4,16)): first12 of14 source-builder bytes,24hex characters','control':'getUidUint8Array(deviceinfo.buf): s.slice(4,18),14bytes for ordinary buffer length>=18','short_buffer':'returns zero14; undefined/nonarray/alias/cache behavior not globally closed','display24hex_alone_sufficient_unconditionally':False,'live_route_proved':False},
 'bridge_contract':{'command_sp':'B=current body_sp at22DA/22AC; body_sp is after command48-byte prologue','bad_length':'input length !=14 -> raw1 at1CC0 with no helper frame/copy','comparator_frame':{'SP':'B-32','expected_bytes':'[B-32,B-18)','saved_s0_offset':24,'saved_RA_offset':28,'builder_call_PC':0x1c92,'builder_return_PC':0x1c94},'builder_frame':{'SP':'B-48','bytes':16,'saved_register_offsets':{'s2':0,'s1':4,'s0':8,'ra':12},'first_copy_return':0x1c68,'second_copy_tail':0x1c80,'tail_SP':'B-32','tail_RA':0x1c94},'local_comparator':'input LBU1C9C before expected LBU1CA4 per byte, bound14, raw0 equal/raw1 mismatch; provider copy scalar ignored','final_return':'restoreRA1CB4/s01CB6/SP+32 at1CB8/RET1CBA; no implicit resume after providerHALT/TRANSFER','required_host_assumptions':['callee-preserved s0/s1/s2 and live SP/RA continuation explicitly modeled','nominal4004C loaded twice and target knownness/lowbit handling retained','valid stack memory and 14-byte input/source aliases modeled by caller','ROM copy effects must be explicit; emitting a tail request is not a return','partial effects survive providerHALT/TRANSFER; unknown bytes do not become equal by default'],'actual_ROM_ABI_closed':False},
 'negative_cases':negatives,'limits':['No original resident40000 carrier/actual nominal4004C behavior established by this artifact.','Pure copy/stable source permits symbolic repeat relation, but source mapping alone is not actual identifier acquisition.','Device-info allocation, nominal zero/free, reply buffer stability, delivery and callback scheduling remain conditional providers.','APK cached deviceinfo/alias/dynamic execution may differ; no live device or actual info packet observed.','No packet or actual UID generated/read/logged; original firmware bytes are code only.'],'target_execution':False,'JS_executed':False,'network':False,'hardware':False,'UID_packet_created':False}
def write_sources(boot):
 b=boot.read_bytes();need(sha(b)==BSHA,'BOOT identity before focused r2')
 spans=[]
 for pc,n in RANGES:
  cp=subprocess.run(['C:/Users/locky/Tools/radare2/bin/r2.exe','-q','-a','riscv','-b','32','-m','0x1000','-c',f'pDj {n} @ {pc};q',str(boot)],capture_output=True,text=True,check=True,timeout=45)
  rows=json.loads(cp.stdout);clean=[{'pc':r['addr'],'width':r['size'],'raw_hex':r['bytes'],'opcode':r['opcode']} for r in rows]
  spans.append({'originalVA':pc,'bytes':n,'sha256':sha(b[pc-0x1000:pc-0x1000+n]),'instructions':clean})
 prior=json.loads((ROOT/'apk-analysis/tsl9-v4160-ota-handoff-2026-10-21/updater-flow/literal-sources.json').read_bytes())
 rows=[r for r in prior['sections'] if r['name'] in NAMES]
 app=package(APK)['/appservice.app.js'].decode('utf8')
 formatter='Dec2Hex:function(t,e){return"number"==typeof t?("00"+t.toString(16)).substr(-2).toUpperCase():(e||(e=""),Array.prototype.map.call(t,(function(t){return("00"+t.toString(16)).substr(-2).toUpperCase()})).join(e))}'
 need(app.count(formatter)==1,'original formatter literal unique');start=app.index(formatter);end=start+len(formatter)
 rows.append({'name':'app.Dec2Hex','package_member':'/appservice.app.js','module':'app.js','original_start_codepoint':start,'original_end_codepoint':end,'original_start_utf8_byte':len(app[:start].encode()),'original_end_utf8_byte':len(app[:end].encode()),'original_line':app.count('\n',0,start)+1,'source_bytes':len(formatter.encode()),'sha256':sha(formatter.encode()),'source_utf8':formatter})
 need(len(rows)==len(NAMES),'eight exact source rows')
 (HERE/'source-map.json').write_bytes(enc({'schema':'BOOT2580-identity-source-map-v1','native_spans':spans,'JS_sections':rows,'JS_executed':False}))
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--write-sources',action='store_true');p.add_argument('--firmware',type=Path,default=BOOT);p.add_argument('--apk',type=Path,default=APK);p.add_argument('--source-root',type=Path,default=ROOT/'experiments/tsl9-boot2580-command-adapter/src');a=p.parse_args()
 if a.write_sources:write_sources(a.firmware)
 report=derive(a.firmware,a.apk,a.source_root)
 if a.check:
  need(json.loads((HERE/'review.json').read_bytes())==report,'report exact replay');s=json.loads((HERE/'seal.json').read_bytes());need(s['passed'],'seal passed')
  need({x['path'] for x in s['members']}=={q.relative_to(HERE).as_posix() for q in HERE.rglob('*') if q.is_file() and q.name!='seal.json'},'exact member set')
  for x in s['members']:q=HERE/x['path'];need(q.stat().st_size==x['bytes'] and sha(q.read_bytes())==x['sha256'],'sealed member')
 else:(HERE/'review.json').write_bytes(enc(report))
 print(json.dumps({'passed':True,'readonly':a.check,'native_spans':len(RANGES),'JS_sections':len(NAMES),'negative_cases':len(report['negative_cases']),'target_execution':False,'UID_packet_created':False}))
if __name__=='__main__':main()
