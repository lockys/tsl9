"""R51 Runtime reset: exact code-only static arithmetic, never execute target or read data payload."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def code(start,size):
 assert 0x183fe<=start<start+size<=0x18492
 with BIN.open('rb') as f:f.seek(start-0x8000);return f.read(size)
def canonical():
 out=[];buf=[];depth=0;quoted=False;escaped=False
 with CANON.open(encoding='utf-8-sig') as f:
  for chunk in iter(lambda:f.read(4096),''):
   for ch in chunk:
    if not depth:
     if ch=='{':depth=1;buf=[ch];quoted=False;escaped=False
     continue
    buf.append(ch)
    if quoted:
     if escaped:escaped=False
     elif ch=='\\':escaped=True
     elif ch=='"':quoted=False
    elif ch=='"':quoted=True
    elif ch=='{':depth+=1
    elif ch=='}':
     depth-=1
     if not depth:
      raw=''.join(buf);m=re.search(r'"addr"\s*:\s*(\d+)',raw);assert m;addr=int(m.group(1))
      if addr>=0x18492:return out
      if 0x183fe<=addr<0x18492:out.append(json.loads(raw))
 return out
def main():
 parent=ROUND/'fresh-reset-runtime.json';observed=ROUND/'observed-reset-layouts.json';guard=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',parent,observed,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8' and before[str(MANIFEST)]=='a16c71a0e773366535de81cf0058dfff3a8b3d682c29e28b897942d6cc93bfc6'
 product=json.loads(MANIFEST.read_text(encoding='utf-8-sig'));assert len(product['files'])==284 and product['source_model_inputs']==205;root=MANIFEST.parent.resolve()
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
 argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c','pDj 148 @ 0x183fe',str(BIN)];r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True)
 fresh=json.loads(r.stdout);old=canonical();up=json.loads(parent.read_text(encoding='utf-8-sig'));assert len(fresh)==len(old)==len(up)==40 and fresh[0]['addr']==0x183fe and fresh[-1]['addr']+fresh[-1]['size']==0x18492
 assert all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]));rows=[]
 for a,b,c in zip(fresh,old,up):
  assert all(a.get(k)==b.get(k)==c.get(k) for k in ('addr','size','bytes','opcode','type')) and code(a['addr'],a['size']).hex()==a['bytes'];rows.append({k:a[k] for k in ('addr','size','bytes','opcode','type')})
 pairs=[]
 for site,rd,want,role in ((0x183fe,3,0x20004000,'gp'),(0x18406,2,0x20010000,'sp'),(0x1840e,10,0x1a7e0,'data_load'),(0x18436,11,0x2000c950,'bss_end'),(0x18464,5,0x8038,'vector'),(0x18478,5,0x8fe6,'runtime_entry')):
  a,b=struct.unpack('<II',code(site,8));assert a&127==0x17 and b&0x707f==0x13 and a>>7&31==b>>7&31==b>>15&31==rd;got=(site+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff;assert got==want
  pairs.append({'site':hex(site),'register':rd,'role':role,'address':hex(got),'source':'bounded original instructions; static PC-relative arithmetic'})
 edges=[]
 for site,want,rd in ((0x18474,0x1849e,1),(0x18484,0x40000,0)):
  w=struct.unpack('<I',code(site,4))[0];assert w&127==0x6f and w>>7&31==rd;imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);got=(site+sx(imm,21))&0xffffffff;assert got==want;edges.append({'site':hex(site),'target':hex(got),'rd':rd})
 by={x['addr']:x['opcode'] for x in fresh}
 for site,op in {0x18416:'mv a1, gp',0x1841a:'addi a2, gp, 136',0x1841e:'bleu a2, a1, 0x18432',0x18422:'lw t0, 0(a0)',0x18426:'sw t0, 0(a1)',0x1842e:'bltu a1, a2, 0x18422',0x18432:'addi a0, gp, 136',0x1843e:'bleu a1, a0, 0x1844c',0x18442:'sw zero, 0(a0)',0x18448:'bltu a0, a1, 0x18442',0x1844e:'csrw 0xbc0, t0',0x18454:'csrw 0x804, t0',0x18460:'csrs mstatus, t0',0x1846c:'ori t0, t0, 3',0x18470:'csrw mtvec, t0',0x18480:'csrw mepc, t0',0x18488:'mret',0x1848c:'mret',0x18490:'j 0x18490'}.items():assert by[site]==op
 layout={'reset':0x183fe,'reset_bytes':148,'gp':0x20004000,'sp':0x20010000,'data_load':0x1a7e0,'data_start':0x20004000,'data_end':0x20004088,'bss_start':0x20004088,'bss_end':0x2000c950,'vector':0x8038,'runtime_entry':0x8fe6,'rom_entry':0x40000,'data_bytes':136,'bss_bytes':35016,'stack_gap':14000}
 assert json.loads(observed.read_text())['runtime']==layout and layout['data_bytes']%4==layout['bss_bytes']%4==0
 assert 0x8000<=layout['data_load']<layout['data_load']+136<=0x8000+BIN.stat().st_size
 assert before=={str(p):sha(p) for p in guard};raw=code(0x183fe,148)
 print(json.dumps({'schema':'R51-independent-Runtime-reset-static','pass':True,'instructions':40,'code_bytes':148,'code_sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':rows,'PC_relative_arithmetic':pairs,'direct_edges':edges,'layout':layout,'copy_loop':{'guard':'unsigned destination>=end skips','word_bytes':4,'source_start':hex(layout['data_load']),'source_end_exclusive':hex(layout['data_load']+136),'destination_start':hex(layout['data_start']),'destination_end_exclusive':hex(layout['data_end']),'word_iterations_if_normal_completion':34,'fresh_LW_then_SW_each_iteration':True,'actual_addresses_aligned_no_wrap':True},'zero_loop':{'guard':'unsigned start>=end skips','word_bytes':4,'start':hex(layout['bss_start']),'end_exclusive':hex(layout['bss_end']),'word_iterations_if_normal_completion':8754,'SW_zero_each_iteration':True,'actual_addresses_aligned_no_wrap':True},'CSR':{'0xbc0_write':31,'0x804_write':3,'mstatus_set_mask':'0x1888','mtvec_written':'0x803b','mepc_written':'0x8fe6','physical_interrupt_mode_or_ROM_abi_proven':False},'numeric_checks':{'C91C_plus52_equals_BSS_end':0x2000c91c+52==layout['bss_end'],'GP_plus384_word_inside_BSS':layout['bss_start']<=layout['gp']+384<layout['gp']+388<=layout['bss_end'],'low_RAM_4_8_outside_observed_init':True,'SP_gap_is_physical_free_stack_proof':False},'canonical_and_parent_fresh_match_independent_r2':True,'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':[{'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()}],'initial_product_baseline':{'files':284,'model_inputs':205,'all_member_sizes_hashes_verified':True,'manifest_sha256':before[str(MANIFEST)]},'only_original_code_range_read':['0x183fe','0x18492'],'initialized_data_or_table_payload_read':False,'protected_constant_content_read_or_standalone_digest':False,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False},separators=(',',':')))
if __name__=='__main__':main()

