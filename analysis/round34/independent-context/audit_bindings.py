"""Independently parse existing parent C/C++ platform ELF binding metadata."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROUND=HERE.parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
READELF=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-readelf.exe")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cstr(d,p):return d[p:d.index(b"\0",p)].decode()
def main():
 guard=[pathlib.Path(__file__).resolve(),BIN,READELF];receipts=[]
 for mode in ("c","cpp"):
  file=ROUND/("stage-image-platform-native-"+mode+".json");j=json.loads(file.read_text(encoding="utf-8-sig"));receipts.append((mode,file,j));guard += [file,pathlib.Path(j["object"])]
  for file2,digest in j["source_sha256"].items():
   path=pathlib.Path(file2);assert sha(path)==digest;guard.append(path)
 before={str(p):sha(p) for p in guard};image=BIN.read_bytes();records=[]
 for mode,file,j in receipts:
  obj=pathlib.Path(j["object"]);assert sha(obj)==j["object_sha256"]
  data=obj.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data);assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
  sections=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])];namestr=sections[h[13]];names=[cstr(data,namestr[4]+s[0]) for s in sections];by={n:i for i,n in enumerate(names)}
  tables={};symbols={};globals_=[];undefined=[];writable=[]
  for i,s in enumerate(sections):
   if s[2]&3==3 and s[5]:writable.append(names[i])
   if s[1]==2:
    table=[];st=sections[s[6]]
    for off in range(s[4],s[4]+s[5],16):
     raw=struct.unpack_from("<IIIBBH",data,off);name=cstr(data,st[4]+raw[0]);sym={"name":name,"value":raw[1],"size":raw[2],"type":raw[3]&15,"section":raw[5]};table.append(sym)
     if name:symbols[name]=sym
     if name and not raw[5]:undefined.append(name)
     if name and raw[5] and raw[3]>>4==1:globals_.append(name)
    tables[i]=table
  relocs=[]
  for s in sections:
   if s[1] in (4,9):
    assert s[1]==4 and s[9]==12
    for off in range(s[4],s[4]+s[5],12):
     place,info,addend=struct.unpack_from("<IIi",data,off);relocs.append({"section":s[7],"offset":place,"type":info&255,"symbol":tables[s[6]][info>>8],"addend":addend})
  expected_und={"__tsl9_data_load","__tsl9_data_start","__tsl9_data_end","__tsl9_bss_start","__tsl9_bss_end","__tsl9_runtime_entry","__tsl9_rom_entry","tsl9_vector_unported_12a34","tsl9_vector_unported_977c"}
  assert set(undefined)==expected_und and len(globals_)==11 and len(relocs)==88 and not writable
  ti=by[".tsl9_vectors"];table_relocs={r["offset"]:r for r in relocs if r["section"]==ti};assert len(table_relocs)==62
  bindings=[]
  for index,name in ((5,"tsl9_context_restore_irq"),(8,"tsl9_context_restore_irq"),(39,"tsl9_exti_5_9_irq"),(57,"tsl9_rtc_alarm_irq")):
   r=table_relocs[index*4];expected=symbols[name];actual=r["symbol"]
   assert r["type"]==1 and r["addend"]==0 and expected["section"]!=0 and expected["type"]==2
   assert actual["name"]==name or (actual["section"]==expected["section"] and actual["value"]+r["addend"]==expected["value"])
   bindings.append({"slot":index,"actual_function":name,"function_section":expected["section"],"function_value":expected["value"],"relocation_symbol":actual["name"],"relocation_type":r["type"],"defined":True})
  assert (bindings[0]["function_section"],bindings[0]["function_value"])==(bindings[1]["function_section"],bindings[1]["function_value"])
  bodies=[]
  for name,start,end in (("tsl9_context_restore_irq",0x8440,0x848e),("tsl9_exti_5_9_irq",0x16d22,0x16d6e)):
   sym=symbols[name];s=sections[sym["section"]];actual=data[s[4]+sym["value"]:s[4]+sym["value"]+sym["size"]]
   assert actual==image[start-0x8000:end-0x8000] and not any(r["section"]==sym["section"] for r in relocs)
   bodies.append({"symbol":name,"bytes":len(actual),"exact_binary_match":True,"sha256":hashlib.sha256(actual).hexdigest()})
  elf=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(file),"object":str(obj),"object_sha256":sha(obj),"object_bytes":len(data),"global_definitions":globals_,"undefined":undefined,"relocations":len(relocs),"writable_allocated":writable,"bindings":bindings,"independently_compared_bodies":bodies,"rtc_binding_only":True,"readelf_sha256":hashlib.sha256(elf.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R34-independent-platform-context-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"parent_artifacts_independently_parsed":True,"original_executed":False,"authored_code_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_irq_abi_verified":False},indent=2))
if __name__=="__main__":main()
