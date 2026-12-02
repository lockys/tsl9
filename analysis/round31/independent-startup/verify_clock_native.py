"""Independent SC native closure/volatile access audit; compile and inspect only."""
import hashlib,importlib.util,json,pathlib,re,subprocess,uuid
HERE=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("startup_probes",HERE/"compile_probes.py")
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)
MODEL=HERE.parents[3]/"apk-analysis/tsl9-function-hardware/thirty-first-round/model-root/experiments/tsl9-contract-model"
def main():
 guarded=[MODEL/("src/"+name) for name in ("startup_clock.c","startup_clock.h","dnd_actions.h")]
 guarded += [pathlib.Path(__file__).resolve(),HERE/"compile_probes.py",probe.CLANG,probe.OBJDUMP,probe.READELF]
 before={str(p):probe.sha(p) for p in guarded};records=[]
 build=HERE/"build-native";build.mkdir(exist_ok=True)
 for cpp in (False,True):
  mode="cpp" if cpp else "c";tag=uuid.uuid4().hex;obj=build/("startup-clock-"+mode+"-"+tag+".o")
  flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
  flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if cpp else ["-x","c","-std=c11"]
  probe.run([probe.CLANG,*flags,"-c",MODEL/"src/startup_clock.c","-o",obj])
  parsed=probe.elf(obj)
  assert set(parsed["exports"])=={"sc_init","sc_run","sc_native_init"}
  assert not parsed["undefined"] and not parsed["allocated_writable_bytes"]
  assert all(r["defined"] for r in parsed["relocations"])
  disasm=probe.run([probe.OBJDUMP,"-dr","--no-show-raw-insn",obj]).stdout
  def body(name):
   matches=re.findall(r"<([^>]*"+name+r"[^>]*)>:\n(.*?)(?=\n[0-9a-f]+ <|\Z)",disasm,re.S)
   assert len(matches)==1,(name,matches);return matches[0]
  load=body("native_read");store=body("native_write")
  assert re.search(r"\blw\s+[^\n]+0\(a1\)",load[1]),load
  assert re.search(r"\bsw\s+[^\n]+0\(a1\)",store[1]),store
  readelf=probe.run([probe.READELF,"-h","-r","-s",obj]).stdout
  records.append({"mode":mode,"flags":flags,"object":parsed,"native_read_symbol":load[0],"native_read_body":load[1].strip(),"native_write_symbol":store[0],"native_write_body":store[1].strip(),"native_uint32_mmio_load_store_confirmed":True,"objdump_sha256":hashlib.sha256(disasm.encode()).hexdigest(),"readelf_sha256":hashlib.sha256(readelf.encode()).hexdigest()})
 assert before=={str(p):probe.sha(p) for p in guarded}
 print(json.dumps({"schema":"R31-independent-SC-native","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"original_executed":False,"emulation":False,"network":False,"hardware":False,"device_abi_verified":False,"linked_image":False,"native_bin":False},indent=2))
if __name__=="__main__":main()
