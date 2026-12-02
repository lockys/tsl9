"""Independent two-body native check; RTC/helper bytes are outside this review."""
import argparse,hashlib,json,pathlib,struct,subprocess,sys,uuid
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3];BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
CLANG=TOOLS/"clang.exe";READELF=TOOLS/"llvm-readelf.exe"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cstr(blob,off):return blob[off:blob.index(b"\0",off)].decode()
def run(args):
 r=subprocess.run([str(a) for a in args],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False)
 assert r.returncode==0,r.stderr[:2000];return r.stdout
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--source-root",type=pathlib.Path,required=True);ap.add_argument("--cpp",action="store_true");ap.add_argument("--red",action="store_true");a=ap.parse_args()
 model=a.source_root.resolve();guard=[model/"src/target_events.c",model/"src/target_events.h",BIN,HERE/"static-evidence.json",pathlib.Path(__file__).resolve(),CLANG,READELF]
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 build=HERE/("build-red" if a.red else "build-green");build.mkdir(exist_ok=True);mode="cpp" if a.cpp else "c";obj=build/("events-"+mode+"-"+uuid.uuid4().hex+".o")
 flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
 flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if a.cpp else ["-x","c","-std=c11"]
 run([CLANG,*flags,"-c",model/"src/target_events.c","-o",obj])
 data=obj.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data);assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
 sections=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])];strings=sections[h[13]];names=[cstr(data,strings[4]+s[0]) for s in sections];by={n:i for i,n in enumerate(names)}
 symbols={};tables={};exports=[];undefined=[];writable=[]
 for i,s in enumerate(sections):
  assert s[1]==8 or s[4]+s[5]<=len(data)
  if s[2]&3==3 and s[5]:writable.append(names[i])
  if s[1]==2:
   strings2=sections[s[6]];table=[]
   for off in range(s[4],s[4]+s[5],16):
    raw=struct.unpack_from("<IIIBBH",data,off);name=cstr(data,strings2[4]+raw[0]);row={"name":name,"value":raw[1],"bytes":raw[2],"type":raw[3]&15,"section":raw[5]};table.append(row)
    if name:symbols[name]=row
    if name and not raw[5]:undefined.append(name)
    if name and raw[5] and raw[3]>>4==1:exports.append(name)
   tables[i]=table
 relocs=[]
 for s in sections:
  if s[1] in (4,9):
   assert s[1]==4 and s[9]==12
   for off in range(s[4],s[4]+s[5],12):
    place,info,addend=struct.unpack_from("<IIi",data,off);sym=tables[s[6]][info>>8]
    relocs.append({"section":s[7],"offset":place,"type":info&255,"symbol":sym["name"],"defined":bool(sym["section"]),"addend":addend})
 assert set(exports)=={"tsl9_context_restore_irq","tsl9_exti_5_9_irq","tsl9_rtc_alarm_irq"} and not undefined and not writable
 assert len(relocs)==(0 if a.red else 4) and all(r["type"]==17 and r["defined"] for r in relocs)
 image=BIN.read_bytes();bodies=[];mismatches=[]
 for symbol,start,end in (("tsl9_context_restore_irq",0x8440,0x848e),("tsl9_exti_5_9_irq",0x16d22,0x16d6e)):
  index=by[".text."+symbol];s=sections[index];actual=data[s[4]:s[4]+s[5]];original=image[start-0x8000:end-0x8000]
  assert symbols[symbol]["bytes"]==len(actual) and symbols[symbol]["section"]==index and symbols[symbol]["type"]==2
  assert not any(r["section"]==index for r in relocs)
  match=actual==original;bodies.append({"symbol":symbol,"start":hex(start),"end_exclusive":hex(end),"bytes":len(actual),"expected_bytes":end-start,"exact_binary_match":match,"sha256":hashlib.sha256(actual).hexdigest()})
  if not match:mismatches.append({"symbol":symbol,"expected_bytes":end-start,"actual_bytes":len(actual),"actual_raw_hex":actual.hex()})
 assert len(mismatches)==(2 if a.red else 0)
 assert before=={str(p):sha(p) for p in guard}
 elf=run([READELF,"-h","-r","-s",obj])
 print(json.dumps({"schema":"R34-independent-context-native","pass":not mismatches,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"flags":flags,"object":str(obj),"object_sha256":sha(obj),"object_bytes":len(data),"exports":exports,"undefined":undefined,"writable_allocated":writable,"relocations":relocs,"bodies":bodies,"body_mismatches":mismatches,"independently_reviewed_bodies":2,"rtc_body_or_helper_instruction_contract_reviewed":False,"readelf_sha256":hashlib.sha256(elf.encode()).hexdigest(),"original_executed":False,"authored_irq_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_irq_abi_verified":False},indent=2));sys.exit(1 if mismatches else 0)
if __name__=="__main__":main()
