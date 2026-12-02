"""Compile-only Clang startup and RV32 sizing probes; never create a firmware image."""
import hashlib,json,pathlib,re,struct,subprocess,uuid
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
MODEL=ROOT/"apk-analysis/tsl9-function-hardware/thirtieth-round/model-root/experiments/tsl9-contract-model"
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
CLANG=TOOLS/"clang.exe";READELF=TOOLS/"llvm-readelf.exe";OBJDUMP=TOOLS/"llvm-objdump.exe";LLD=TOOLS/"ld.lld.exe"
NAMES=("dnd_actions","report_packet","dnd_report","ble_transport","runtime_ble","ble_lifecycle","ble_role","gatt_parser","gatt_runtime")
SIZE_NAMES=("pointer","da_machine","rp_machine","bt_machine","dr_machine","rtb_machine","bl_machine","br_machine","gp_machine","gr_machine","da_backend","rp_backend","bt_backend","bl_backend","gr_backend","rp_storage","bl_storage","rp_arrays_data_and_known","bl_scalar_objects_and_known")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def cstr(data,off):return data[off:data.index(b"\0",off)].decode()
def elf(path):
 data=path.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",data)
 assert h[0][:7]==b"\x7fELF\x01\x01\x01" and h[1]==1 and h[2]==243 and h[4]==0
 sections=[struct.unpack_from("<10I",data,h[6]+i*h[11]) for i in range(h[12])]
 names=sections[h[13]];result=[];symbols={};undefined=[];exports=[]
 for index,s in enumerate(sections):
  name=cstr(data,names[4]+s[0]);result.append({"name":name,"type":s[1],"flags":s[2],"size":s[5],"offset":s[4],"align":s[8]})
  if s[1]==2:
   strings=sections[s[6]];table=[]
   for off in range(s[4],s[4]+s[5],16):
    item=struct.unpack_from("<IIIBBH",data,off);name=cstr(data,strings[4]+item[0]);table.append((name,item))
    if name and not item[5]:undefined.append(name)
    if name and item[3]>>4==1 and item[5]:exports.append(name)
   symbols[index]=table
 relocs=[]
 for s in sections:
  if s[1] in (4,9):
   for off in range(s[4],s[4]+s[5],s[9]):
    place,info=struct.unpack_from("<II",data,off);name,item=symbols[s[6]][info>>8]
    relocs.append({"type":info&255,"symbol":name,"defined":bool(item[5])})
 constants={}
 for table in symbols.values():
  for name,item in table:
   if name=="startup_sizes":
    s=sections[item[5]];constants=dict(zip(SIZE_NAMES,struct.unpack_from("<19I",data,s[4]+item[1]-s[3])))
 return {"path":str(path),"sha256":sha(path),"bytes":len(data),"allocated_file_bytes":sum(s["size"] for s in result if s["flags"]&2 and s["type"]!=8),"allocated_writable_bytes":sum(s["size"] for s in result if s["flags"]&3==3),"sections":result,"exports":exports,"undefined":undefined,"relocations":relocs,"sizes":constants}
def run(args,ok=True):
 result=subprocess.run([str(x) for x in args],capture_output=True,text=True,encoding="utf-8",timeout=40,check=False)
 if ok:assert result.returncode==0,result.stderr[:2000]
 return result
def main():
 guarded=[pathlib.Path(__file__).resolve(),HERE/"startup_glue.c",HERE/"invalid_naked.c",HERE/"size_probe.c",CLANG,READELF,OBJDUMP,LLD]
 guarded += [MODEL/("src/"+name+suffix) for name in NAMES for suffix in (".c",".h")]
 before={str(p):sha(p) for p in guarded}
 build=HERE/"build-probes";build.mkdir(exist_ok=True);tag=uuid.uuid4().hex
 version=run([CLANG,"--version"]).stdout.splitlines()[0];records=[]
 for cpp in (False,True):
  mode="cpp" if cpp else "c";lang=["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if cpp else ["-x","c","-std=c11"]
  common=["--target=riscv32-unknown-elf","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror",*lang]
  startup=[]
  for arch in ("rv32imac","rv32imac_zicsr"):
   obj=build/("startup-"+mode+"-"+arch+"-"+tag+".o")
   result=run([CLANG,*common,"-march="+arch,"-c",HERE/"startup_glue.c","-o",obj],ok=False)
   entry={"arch":arch,"exit_code":result.returncode,"diagnostic":result.stderr[:2000]}
   assert result.returncode==0,result.stderr
   parsed=elf(obj);expected={"__global_pointer$","__stack_top","__data_load","__data_start","__data_end","__bss_start","__bss_end","__trap_vector","__system_init","__application_entry","__handoff"}
   assert set(parsed["undefined"])==expected
   assert parsed["exports"]==["startup_contract"] and not parsed["allocated_writable_bytes"]
   assert not any(r["type"]==51 for r in parsed["relocations"])
   disasm=run([OBJDUMP,"-dr","--no-show-raw-insn",obj]).stdout
   assert re.search(r"<startup_contract>:\s*\n\s*[0-9a-f]+:\s+auipc\s+gp,",disasm),disasm[:1000]
   assert "mstatus" in disasm and "mtvec" in disasm and "mepc" in disasm
   entry.update({"object":parsed,"objdump_sha256":hashlib.sha256(disasm.encode()).hexdigest(),"first_instruction_initializes_gp":True,"no_relax_relocations":True})
   startup.append(entry)
  bad=run([CLANG,*common,"-march=rv32imac_zicsr","-c",HERE/"invalid_naked.c","-o",build/("invalid-"+mode+"-"+tag+".o")],ok=False)
  assert bad.returncode!=0 and "naked" in bad.stderr
  size_obj=build/("sizes-"+mode+"-"+tag+".o")
  run([CLANG,*common,"-march=rv32imac","-I",MODEL/"src","-c",HERE/"size_probe.c","-o",size_obj])
  sizes=elf(size_obj);assert sizes["sizes"]["pointer"]==4
  parts=[]
  for name in NAMES:
   obj=build/(name+"-"+mode+"-"+tag+".o")
   run([CLANG,*common,"-march=rv32imac","-c",MODEL/("src/"+name+".c"),"-o",obj]);parts.append(obj)
  bundle=build/("r30-nine-"+mode+"-"+tag+".o")
  run([LLD,"-r","--no-relax",*parts,"-o",bundle]);combined=elf(bundle)
  assert not combined["undefined"] and not combined["allocated_writable_bytes"] and len(combined["exports"])==38
  assert all(r["defined"] for r in combined["relocations"])
  readelf=run([READELF,"-h","-r","-s",bundle]).stdout
  records.append({"mode":mode,"flags":common,"startup":startup,"invalid_naked":{"exit_code":bad.returncode,"diagnostic":bad.stderr[:2000]},"sizes":sizes,"nine_component_bundle":combined,"readelf_sha256":hashlib.sha256(readelf.encode()).hexdigest()})
 assert records[0]["sizes"]["sizes"]==records[1]["sizes"]["sizes"]
 assert before=={str(p):sha(p) for p in guarded}
 print(json.dumps({"schema":"R31-independent-startup-clang-probes","pass":True,"compiler_version":version,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"linked_image":False,"native_bin":False,"original_executed":False,"emulation":False,"network":False,"hardware":False,"device_abi_verified":False},indent=2))
if __name__=="__main__":main()
