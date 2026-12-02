"""Independent current reset+SC ET_REL review; unresolved final symbols are required."""
import hashlib,importlib.util,json,pathlib,re,uuid
HERE=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("startup_probes",HERE/"compile_probes.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
MODEL=HERE.parents[3]/"apk-analysis/tsl9-function-hardware/thirty-first-round/model-root/experiments/tsl9-contract-model"
def main():
 guarded=[MODEL/("src/"+name) for name in ("startup_clock.c","startup_clock.h","dnd_actions.h","target_reset.c","target_reset.h")]
 guarded += [pathlib.Path(__file__).resolve(),HERE/"compile_probes.py",p.CLANG,p.OBJDUMP,p.READELF,p.LLD]
 before={str(path):p.sha(path) for path in guarded};build=HERE/"build-reset";build.mkdir(exist_ok=True);records=[]
 for cpp in (False,True):
  mode="cpp" if cpp else "c";tag=uuid.uuid4().hex
  flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
  flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if cpp else ["-x","c","-std=c11"]
  objects=[]
  for name in ("target_reset","startup_clock"):
   obj=build/(name+"-"+mode+"-"+tag+".o");p.run([p.CLANG,*flags,"-c",MODEL/("src/"+name+".c"),"-o",obj]);objects.append(obj)
  reset=p.elf(objects[0]);assert reset["exports"]==["tsl9_reset_entry"]
  assert not any(r["type"]==51 for r in reset["relocations"])
  assert any(r["type"]==17 and r["symbol"]=="__tsl9_rom_entry" for r in reset["relocations"])
  disasm=p.run([p.OBJDUMP,"-dr","--no-show-raw-insn",objects[0]]).stdout
  assert re.search(r"<tsl9_reset_entry>:\s*\n\s*[0-9a-f]+:\s+lui\s+gp,\s*0x20004\s*\n\s*[0-9a-f]+:\s+lui\s+sp,\s*0x20010",disasm),disasm[:1000]
  assert "mstatus" in disasm and "mtvec" in disasm and "mepc" in disasm
  assert len(re.findall(r"\bmret\b",disasm))==2
  bundle=build/("reset-clock-"+mode+"-"+tag+".o");p.run([p.LLD,"-r","--no-relax",*objects,"-o",bundle]);linked=p.elf(bundle)
  expected={"__tsl9_data_load","__tsl9_data_start","__tsl9_data_end","__tsl9_bss_start","__tsl9_bss_end","__tsl9_vector_table","__tsl9_runtime_entry","__tsl9_rom_entry"}
  assert set(linked["undefined"])==expected and not linked["allocated_writable_bytes"]
  assert set(linked["exports"])=={"tsl9_reset_entry","sc_init","sc_run","sc_native_init"}
  assert all(r["defined"] or r["symbol"] in expected for r in linked["relocations"])
  corroborate=p.run([p.READELF,"-h","-r","-s",bundle]).stdout
  records.append({"mode":mode,"flags":flags,"reset_object":reset,"sc_object":p.elf(objects[1]),"bundle":linked,"objdump_sha256":hashlib.sha256(disasm.encode()).hexdigest(),"readelf_sha256":hashlib.sha256(corroborate.encode()).hexdigest(),"gp_sp_are_first_instructions":True,"gp_sp_values":["0x20004000","0x20010000"],"handoff_is_jal_x0_relocation":True,"no_relax_relocations":True})
 assert before=={str(path):p.sha(path) for path in guarded}
 print(json.dumps({"schema":"R31-independent-actual-reset-native","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"full_rom_entry_register_abi_verified":False,"linked_image":False,"native_bin":False,"original_executed":False,"emulation":False,"network":False,"hardware":False,"device_abi_verified":False},indent=2))
if __name__=="__main__":main()
