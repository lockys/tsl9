"""Independent RV32 vector relocation/primitive/entry audit; compile and inspect only."""
import argparse,hashlib,json,pathlib,struct,subprocess,sys,uuid
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
CLANG=TOOLS/"clang.exe";READELF=TOOLS/"llvm-readelf.exe"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cstr(blob,off):return blob[off:blob.index(b"\0",off)].decode()
def run(args):
 r=subprocess.run([str(a) for a in args],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False)
 assert r.returncode==0,r.stderr[:2000];return r.stdout
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--source-root",type=pathlib.Path,required=True);ap.add_argument("--dependency-root",type=pathlib.Path);ap.add_argument("--cpp",action="store_true");ap.add_argument("--red",action="store_true");a=ap.parse_args()
 model=a.source_root.resolve();deps=(a.dependency_root or a.source_root).resolve()
 guard=[model/("src/"+n) for n in ("target_vectors.c","target_vectors.h")]+[deps/("src/"+n) for n in ("target_irq.h","target_reset.h")]+[BIN,pathlib.Path(__file__).resolve(),HERE/"static-evidence.json",CLANG,READELF]
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 evidence=json.loads((HERE/"static-evidence.json").read_text());image=BIN.read_bytes()
 build=HERE/("build-red" if a.red else "build-green");build.mkdir(exist_ok=True);obj=build/("vectors-"+("cpp" if a.cpp else "c")+"-"+uuid.uuid4().hex+".o")
 flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
 flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if a.cpp else ["-x","c","-std=c11"]
 run([CLANG,*flags,"-I",deps/"src","-c",model/"src/target_vectors.c","-o",obj])
 data=obj.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data);assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
 sections=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])];strings=sections[h[13]]
 names=[cstr(data,strings[4]+s[0]) for s in sections];by={n:i for i,n in enumerate(names)};tables={};allsyms={};undefined=[];exports=[];writable=[]
 for i,s in enumerate(sections):
  if s[2]&3==3 and s[5]:writable.append(names[i])
  if s[1]==2:
   table=[];strings2=sections[s[6]]
   for off in range(s[4],s[4]+s[5],16):
    raw=struct.unpack_from("<IIIBBH",data,off);name=cstr(data,strings2[4]+raw[0]);sym={"name":name,"value":raw[1],"size":raw[2],"binding":raw[3]>>4,"type":raw[3]&15,"section":raw[5]};table.append(sym)
    if name:allsyms[name]=sym
    if name and not raw[5]:undefined.append(name)
    if name and raw[5] and raw[3]>>4==1:exports.append(name)
   tables[i]=table
 relocs=[]
 for i,s in enumerate(sections):
  if s[1] in (4,9):
   assert s[1]==4 and s[9]==12
   for off in range(s[4],s[4]+s[5],12):
    where,info,addend=struct.unpack_from("<IIi",data,off);sym=tables[s[6]][info>>8]
    relocs.append({"section":s[7],"offset":where,"type":info&255,"symbol":sym,"addend":addend})
 def body(name):
  i=by[name];s=sections[i];return data[s[4]:s[4]+s[5]]
 expected_und={"tsl9_reset_entry","tsl9_ble_bb_irq","tsl9_ble_lle_irq"}|{"tsl9_vector_unported_"+hex(v)[2:] for v in (0x8440,0x977c,0x12a34,0x16d22,0x19928)}
 assert set(undefined)==expected_und and not writable
 assert set(exports)=={"tsl9_image_entry","__tsl9_vector_table"}
 table_index=by[".tsl9_vectors"];table=body(".tsl9_vectors");assert len(table)==328 and table==bytes(328) and sections[table_index][8]==4
 table_relocs={r["offset"]:r for r in relocs if r["section"]==table_index};assert len(table_relocs)==62
 mapping=[]
 for slot in evidence["slots"]:
  va=int(slot["target"],16);index=slot["index"];r=table_relocs.get(index*4)
  if not va:assert r is None;continue
  if slot["kind"]=="image_entry":target="tsl9_image_entry"
  elif slot["kind"] in ("self_loop","mret"):target="tsl9_default_irq_"+hex(va)[2:]
  elif slot["kind"] in ("bb","lle"):target="tsl9_ble_"+slot["kind"]+"_irq"
  else:target="tsl9_vector_unported_"+hex(va)[2:]
  assert r and r["type"]==1 and r["addend"]==0
  expected=allsyms[target];actual=r["symbol"]
  assert actual["name"]==target or (actual["section"]==expected["section"]!=0 and actual["value"]+r["addend"]==expected["value"])
  mapping.append({"index":index,"original_target":hex(va),"target_symbol":target,"relocation_symbol":actual["name"],"type":r["type"],"addend":r["addend"],"defined":bool(expected["section"])})
 assert mapping[0]["target_symbol"]=="tsl9_image_entry"
 entry=body(".text.tsl9_image_entry");assert len(entry)==4 and struct.unpack("<I",entry)[0]==0x6f
 entry_relocs=[r for r in relocs if r["section"]==by[".text.tsl9_image_entry"]]
 assert len(entry_relocs)==1 and entry_relocs[0]["type"]==17 and entry_relocs[0]["offset"]==0 and entry_relocs[0]["addend"]==0 and entry_relocs[0]["symbol"]["name"]=="tsl9_reset_entry"
 assert len(relocs)==63 and not any(r["type"]==51 for r in relocs)
 mismatches=[];primitive=[]
 for row in evidence["primitive_bodies"]:
  va=int(row["target"],16);name="tsl9_default_irq_"+hex(va)[2:];actual=body(".text."+name);expected=bytes.fromhex(row["raw_hex"]);match=actual==expected
  assert allsyms[name]["type"]==2 and allsyms[name]["size"]==len(actual)
  primitive.append({"symbol":name,"original_target":hex(va),"bytes":len(actual),"expected_bytes":len(expected),"exact_binary_match":match,"sha256":hashlib.sha256(actual).hexdigest()})
  if not match:mismatches.append({"target":hex(va),"actual":actual.hex(),"expected":expected.hex()})
 assert len(mismatches)==(52 if a.red else 0)
 assert before=={str(p):sha(p) for p in guard}
 readelf=run([READELF,"-h","-r","-s",obj])
 result={"schema":"R33-independent-vector-native","pass":not mismatches,"expected_red":a.red,"mode":"cpp" if a.cpp else "c","source_tool_sha256":before,"guards_unchanged":True,"flags":flags,"object":str(obj),"object_sha256":sha(obj),"object_bytes":len(data),"exports":exports,"undefined":undefined,"writable_allocated":writable,"relocations":len(relocs),"table_bytes":len(table),"slot_relocations":mapping,"primitive_bodies":primitive,"primitive_matches":53-len(mismatches),"primitive_mismatches":mismatches,"entry_bytes":len(entry),"entry_relocation_target":"tsl9_reset_entry","entry_is_jal_x0":True,"readelf_sha256":hashlib.sha256(readelf.encode()).hexdigest(),"original_executed":False,"authored_code_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_table_extent_verified":False}
 print(json.dumps(result,indent=2));sys.exit(1 if mismatches else 0)
if __name__=="__main__":main()
