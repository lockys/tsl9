"""R35 independent CAN-only native proof; no Timer contract or code execution."""
import argparse,hashlib,json,pathlib,struct,subprocess,sys,uuid
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
CLANG=TOOLS/"clang.exe";READELF=TOOLS/"llvm-readelf.exe"
FUNCTIONS=(("tsl9_can_rx0_irq",0x12a34,0x12a68),("tsl9_periph_can_capture_18acc",0x18acc,0x18b70),("tsl9_periph_can_enqueue_129d8",0x129d8,0x12a34))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cstr(d,p):return d[p:d.index(b"\0",p)].decode()
def run(args):
 p=subprocess.run([str(a) for a in args],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False)
 assert p.returncode==0,p.stderr[:2000];return p.stdout
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--source-root",type=pathlib.Path,required=True);ap.add_argument("--cpp",action="store_true");ap.add_argument("--red",action="store_true");a=ap.parse_args();model=a.source_root.resolve()
 guard=[model/"src/target_peripherals.c",model/"src/target_peripherals.h",BIN,HERE/"static-evidence.json",pathlib.Path(__file__).resolve(),CLANG,READELF]
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 build=HERE/("build-red" if a.red else "build-green");build.mkdir(exist_ok=True);mode="cpp" if a.cpp else "c";obj=build/("peripherals-"+mode+"-"+uuid.uuid4().hex+".o")
 flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
 flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if a.cpp else ["-x","c","-std=c11"]
 run([CLANG,*flags,"-c",model/"src/target_peripherals.c","-o",obj]);data=obj.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data)
 assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
 sections=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])];ss=sections[h[13]];names=[cstr(data,ss[4]+s[0]) for s in sections]
 tables={};symbols={};exports=[];undefined=[];writable=[]
 for i,s in enumerate(sections):
  if s[2]&3==3 and s[5]:writable.append(names[i])
  if s[1]==2:
   st=sections[s[6]];table=[]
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
 assert set(exports)=={"tsl9_can_rx0_irq","tsl9_timer3_irq"} and not writable
 if a.red:assert not undefined and not relocs
 else:assert set(undefined)=={"__tsl9_can_rx_slots","__tsl9_timer_state"} and len(relocs)==46 and not any(r["type"]==51 for r in relocs)
 image=BIN.read_bytes();bodies=[];mismatches=[];proof=[]
 for name,start,end in FUNCTIONS:
  sym=symbols[name];s=sections[sym["section"]];actual=data[s[4]+sym["value"]:s[4]+sym["value"]+sym["bytes"]];original=image[start-0x8000:end-0x8000]
  own=[dict(r,relative_offset=r["offset"]-sym["value"]) for r in relocs if r["section"]==sym["section"] and sym["value"]<=r["offset"]<sym["value"]+sym["bytes"]]
  if a.red:match=actual==original;masked=[]
  else:
   assert len(actual)==end-start and sym["type"]==2
   if name=="tsl9_can_rx0_irq":
    targets={20:"tsl9_periph_can_capture_18acc",38:"tsl9_periph_can_enqueue_129d8"};assert len(own)==2;masked=[(20,24),(38,42)]
    for r in own:
     assert r["relative_offset"] in targets and r["type"]==17 and r["addend"]==0
     target=symbols[targets[r["relative_offset"]]];got=r["symbol"]
     assert got["name"]==target["name"] or (got["section"]==target["section"]!=0 and got["value"]==target["value"])
     assert struct.unpack_from("<I",actual,r["relative_offset"])[0]&0xfff==0xef
     proof.append({"function":name,"offset":r["relative_offset"],"type":r["type"],"actual_target":target["name"],"defined":bool(target["section"])})
   elif name=="tsl9_periph_can_enqueue_129d8":
    assert len(own)==2;rs={r["relative_offset"]:r for r in own};hi=rs[10];lo=rs[14];masked=[(10,18)]
    assert hi["type"]==23 and hi["symbol"]["name"]=="__tsl9_can_rx_slots" and not hi["symbol"]["section"] and hi["addend"]==0
    assert lo["type"]==24 and lo["symbol"]["section"]==sym["section"] and lo["symbol"]["value"]==sym["value"]+10 and lo["addend"]==0
    assert struct.unpack_from("<I",actual,10)[0]&0xfff==struct.unpack_from("<I",original,10)[0]&0xfff
    assert struct.unpack_from("<I",actual,14)[0]&0xfffff==struct.unpack_from("<I",original,14)[0]&0xfffff
    proof.append({"function":name,"hi_offset":10,"hi_type":23,"hi_target":"__tsl9_can_rx_slots","lo_offset":14,"lo_type":24,"lo_anchor_value":lo["symbol"]["value"],"expected_same_auipc":sym["value"]+10,"no_dummy_ram_definition":True})
   else:assert not own;masked=[]
   left=bytearray(actual);right=bytearray(original)
   for lo,hi in masked:left[lo:hi]=bytes(hi-lo);right[lo:hi]=bytes(hi-lo)
   match=left==right
  bodies.append({"symbol":name,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"expected_bytes":end-start,"nonrelocated_bytes_match":match,"relocation_mask_ranges":masked,"sha256":hashlib.sha256(actual).hexdigest(),"function_relocations":len(own)})
  if not match:mismatches.append(name)
 assert len(mismatches)==(3 if a.red else 0)
 assert before=={str(p):sha(p) for p in guard};elf=run([READELF,"-h","-r","-s",obj])
 print(json.dumps({"schema":"R35-independent-can-native","pass":not mismatches,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"flags":flags,"object":str(obj),"object_sha256":sha(obj),"object_bytes":len(data),"exports":exports,"undefined":undefined,"writable_allocated":writable,"total_unit_relocations":len(relocs),"bodies":bodies,"body_mismatches":mismatches,"can_relocation_proofs":proof,"timer_contract_independently_reviewed":False,"readelf_sha256":hashlib.sha256(elf.encode()).hexdigest(),"original_executed":False,"authored_code_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_can_or_rom_abi_verified":False},indent=2));sys.exit(1 if mismatches else 0)
if __name__=="__main__":main()
