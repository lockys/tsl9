"""R35 independently parse parent platform ELF; CAN bodies and two bindings only."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
READELF=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-readelf.exe")
FUNCTIONS=(("tsl9_can_rx0_irq",0x12a34,0x12a68),("tsl9_periph_can_capture_18acc",0x18acc,0x18b70),("tsl9_periph_can_enqueue_129d8",0x129d8,0x12a34))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cstr(d,p):return d[p:d.index(b"\0",p)].decode()
def main():
 guard=[pathlib.Path(__file__).resolve(),BIN,READELF];receipts=[]
 for mode in ("c","cpp"):
  file=ROUND/("stage-image-platform-native-"+mode+".json");j=json.loads(file.read_text(encoding="utf-8-sig"));receipts.append((mode,file,j));guard += [file,pathlib.Path(j["object"])]
  for file2,digest in j["source_sha256"].items():
   path=pathlib.Path(file2);assert sha(path)==digest;guard.append(path)
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 image=BIN.read_bytes();records=[]
 for mode,file,j in receipts:
  obj=pathlib.Path(j["object"]);assert sha(obj)==j["object_sha256"]
  data=obj.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data);assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
  sections=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])];ns=sections[h[13]];names=[cstr(data,ns[4]+s[0]) for s in sections];by={n:i for i,n in enumerate(names)}
  tables={};symbols={};exports=[];undefined=[];writable=[]
  for i,s in enumerate(sections):
   if s[2]&3==3 and s[5]:writable.append(names[i])
   if s[1]==2:
    table=[];st=sections[s[6]]
    for off in range(s[4],s[4]+s[5],16):
     raw=struct.unpack_from("<IIIBBH",data,off);name=cstr(data,st[4]+raw[0]);sym={"name":name,"value":raw[1],"bytes":raw[2],"type":raw[3]&15,"section":raw[5]};table.append(sym)
     if name:symbols[name]=sym
     if name and not raw[5]:undefined.append(name)
     if name and raw[5] and raw[3]>>4==1:exports.append(name)
    tables[i]=table
  relocs=[]
  for s in sections:
   if s[1] in (4,9):
    assert s[1]==4 and s[9]==12
    for off in range(s[4],s[4]+s[5],12):
     place,info,addend=struct.unpack_from("<IIi",data,off);relocs.append({"section":s[7],"offset":place,"type":info&255,"symbol":tables[s[6]][info>>8],"addend":addend})
  expected_und={"__tsl9_data_load","__tsl9_data_start","__tsl9_data_end","__tsl9_bss_start","__tsl9_bss_end","__tsl9_runtime_entry","__tsl9_rom_entry","__tsl9_can_rx_slots","__tsl9_timer_state"}
  assert set(undefined)==expected_und and len(exports)==13 and len(relocs)==134 and not writable and not any(r["type"]==51 for r in relocs)
  ti=by[".tsl9_vectors"];assert sections[ti][5]==82*4
  tr={r["offset"]:r for r in relocs if r["section"]==ti};assert len(tr)==62;bindings=[]
  for index,name in ((36,"tsl9_can_rx0_irq"),(45,"tsl9_timer3_irq")):
   r=tr[index*4];target=symbols[name];actual=r["symbol"]
   assert r["type"]==1 and r["addend"]==0 and target["section"] and target["type"]==2
   assert actual["name"]==name or (actual["section"]==target["section"] and actual["value"]==target["value"])
   bindings.append({"slot":index,"actual_function":name,"defined":True,"type":1,"function_section":target["section"],"function_value":target["value"],"timer_metadata_only":index==45})
  bodies=[];proof=[]
  for name,start,end in FUNCTIONS:
   sym=symbols[name];s=sections[sym["section"]];actual=data[s[4]+sym["value"]:s[4]+sym["value"]+sym["bytes"]];original=image[start-0x8000:end-0x8000]
   assert len(actual)==end-start and sym["type"]==2
   own=[dict(r,relative_offset=r["offset"]-sym["value"]) for r in relocs if r["section"]==sym["section"] and sym["value"]<=r["offset"]<sym["value"]+sym["bytes"]]
   if name=="tsl9_can_rx0_irq":
    targets={20:"tsl9_periph_can_capture_18acc",38:"tsl9_periph_can_enqueue_129d8"};assert len(own)==2;masked=[(20,24),(38,42)]
    for r in own:
     assert r["relative_offset"] in targets and r["type"]==17 and r["addend"]==0
     target=symbols[targets[r["relative_offset"]]];got=r["symbol"]
     assert target["section"] and (got["name"]==target["name"] or (got["section"]==target["section"] and got["value"]==target["value"]))
     assert struct.unpack_from("<I",actual,r["relative_offset"])[0]&0xfff==0xef
     proof.append({"function":name,"offset":r["relative_offset"],"type":17,"actual_target":target["name"],"defined":True})
   elif name=="tsl9_periph_can_enqueue_129d8":
    assert len(own)==2;rs={r["relative_offset"]:r for r in own};hi=rs[10];lo=rs[14];masked=[(10,18)]
    assert hi["type"]==23 and hi["symbol"]["name"]=="__tsl9_can_rx_slots" and not hi["symbol"]["section"] and hi["addend"]==0
    assert lo["type"]==24 and lo["symbol"]["section"]==sym["section"] and lo["symbol"]["value"]==sym["value"]+10 and lo["addend"]==0
    assert struct.unpack_from("<I",actual,10)[0]&0xfff==struct.unpack_from("<I",original,10)[0]&0xfff
    assert struct.unpack_from("<I",actual,14)[0]&0xfffff==struct.unpack_from("<I",original,14)[0]&0xfffff
    proof.append({"function":name,"hi_type":23,"hi_offset":10,"target":"__tsl9_can_rx_slots","lo_type":24,"lo_offset":14,"anchor":lo["symbol"]["value"],"expected_auipc":sym["value"]+10,"undefined_layout":True})
   else:assert not own;masked=[]
   left=bytearray(actual);right=bytearray(original)
   for lo,hi in masked:left[lo:hi]=bytes(hi-lo);right[lo:hi]=bytes(hi-lo)
   assert left==right
   bodies.append({"symbol":name,"bytes":len(actual),"nonrelocated_bytes_match":True,"literal_exact":not masked,"relocation_mask_ranges":masked,"sha256":hashlib.sha256(actual).hexdigest()})
  elf=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(file),"object":str(obj),"object_sha256":sha(obj),"object_bytes":len(data),"exports":exports,"undefined":undefined,"relocations":len(relocs),"writable_allocated":writable,"bindings":bindings,"can_bodies":bodies,"can_relocation_proofs":proof,"readelf_sha256":hashlib.sha256(elf.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R35-independent-platform-CAN-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"parent_artifacts_independently_parsed":True,"timer_body_reviewed":False,"original_executed":False,"authored_code_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_can_or_rom_abi_verified":False},indent=2))
if __name__=="__main__":main()
