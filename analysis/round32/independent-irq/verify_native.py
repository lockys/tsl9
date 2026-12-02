"""Independent actual IRQ C/C++ object audit; never execute an interrupt entry."""
import hashlib,json,pathlib,struct,subprocess,uuid
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
MODEL=ROOT/"apk-analysis/tsl9-function-hardware/thirty-second-round/model-root/experiments/tsl9-contract-model"
BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
CLANG=TOOLS/"clang.exe";READELF=TOOLS/"llvm-readelf.exe";OBJDUMP=TOOLS/"llvm-objdump.exe"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def cstr(blob,off):return blob[off:blob.index(b"\0",off)].decode()
def parse(path):
 data=path.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data)
 assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0 and h[7]==1
 sections=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])]
 names=sections[h[13]];result={};undefined=[];exports=[];relocs=0;writable=[]
 for index,s in enumerate(sections):
  name=cstr(data,names[4]+s[0]);assert s[1]==8 or s[4]+s[5]<=len(data)
  result[name]={"index":index,"type":s[1],"flags":s[2],"offset":s[4],"bytes":s[5],"alignment":s[8]}
  if s[2]&3==3 and s[5]:writable.append(name)
  if s[1] in (4,9):relocs+=s[5]//s[9]
  if s[1]==2:
   assert s[9]==16;strings=sections[s[6]]
   for off in range(s[4],s[4]+s[5],16):
    sym=struct.unpack_from("<IIIBBH",data,off);name=cstr(data,strings[4]+sym[0])
    if name and not sym[5]:undefined.append(name)
    if name and sym[3]>>4==1 and sym[5]:exports.append({"name":name,"size":sym[2],"section":sym[5],"type":sym[3]&15})
 return data,result,exports,undefined,relocs,writable
def run(args):
 out=subprocess.run([str(a) for a in args],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False)
 assert out.returncode==0,out.stderr[:2000];return out.stdout
def main():
 guarded=[MODEL/"src/target_irq.c",MODEL/"src/target_irq.h",BIN,pathlib.Path(__file__).resolve(),CLANG,READELF,OBJDUMP]
 before={str(p):sha(p) for p in guarded};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 image=BIN.read_bytes();records=[];build=HERE/"build-native";build.mkdir(exist_ok=True)
 expected=((".text.tsl9_ble_bb","tsl9_ble_bb_irq",0x18492,0x1849e),(".text.tsl9_ble_lle","tsl9_ble_lle_irq",0x8490,0x8516))
 for cpp in (False,True):
  mode="cpp" if cpp else "c";obj=build/("target-irq-"+mode+"-"+uuid.uuid4().hex+".o")
  flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
  flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if cpp else ["-x","c","-std=c11"]
  run([CLANG,*flags,"-c",MODEL/"src/target_irq.c","-o",obj]);data,sections,exports,undefined,relocs,writable=parse(obj)
  assert not undefined and not relocs and not writable and {s["name"] for s in exports}=={row[1] for row in expected}
  bodies=[]
  for section,symbol,start,end in expected:
   entry=sections[section];actual=data[entry["offset"]:entry["offset"]+entry["bytes"]];original=image[start-0x8000:end-0x8000]
   assert actual==original and len(actual)==end-start
   sym=next(s for s in exports if s["name"]==symbol);assert sym["size"]==len(actual) and sym["section"]==entry["index"] and sym["type"]==2
   bodies.append({"section":section,"symbol":symbol,"original_start":hex(start),"original_end_exclusive":hex(end),"bytes":len(actual),"exact_binary_byte_match":True,"sha256":hashlib.sha256(actual).hexdigest()})
  elf=run([READELF,"-h","-r","-s",obj]);disasm=run([OBJDUMP,"-dr","--no-show-raw-insn",obj])
  assert all(row[1] in elf for row in expected)
  records.append({"mode":mode,"flags":flags,"object":str(obj),"object_sha256":sha(obj),"object_bytes":len(data),"elf_class":32,"elf_type":"ET_REL","machine":"RISC-V","entry":0,"elf_flags":hflags(data),"exports":exports,"undefined":undefined,"relocations":relocs,"writable_allocated":writable,"bodies":bodies,"readelf_sha256":hashlib.sha256(elf.encode()).hexdigest(),"objdump_sha256":hashlib.sha256(disasm.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guarded}
 print(json.dumps({"schema":"R32-independent-irq-native","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"original_executed":False,"authored_irq_executed":False,"emulation":False,"network":False,"hardware":False,"physical_irq_abi_verified":False,"linked_image":False,"native_bin":False},indent=2))
def hflags(data):return struct.unpack_from("<I",data,36)[0]
if __name__=="__main__":main()
