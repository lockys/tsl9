"""Compile copied R36 source as C/C++; verify four bodies without executing it."""
import argparse,json,pathlib,subprocess,sys,uuid
from elf_can_main import HERE,BIN,sha,parse,check_four
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--source-file",type=pathlib.Path,required=True);ap.add_argument("--header-file",type=pathlib.Path,required=True);ap.add_argument("--cpp",action="store_true");ap.add_argument("--red",action="store_true");a=ap.parse_args()
 compiler=TOOLS/"clang.exe";readelf=TOOLS/"llvm-readelf.exe";source=a.source_file.resolve();header=a.header_file.resolve();ev=HERE/"static-evidence.json"
 guard=[pathlib.Path(__file__).resolve(),HERE/"elf_can_main.py",BIN,ev,source,header,compiler,readelf];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc";static=json.loads(ev.read_text(encoding="utf-8"));assert static["pass"]
 mode="cpp" if a.cpp else "c";build=HERE/("build-red" if a.red else "build-green");build.mkdir(exist_ok=True);obj=build/("runtime-"+mode+"-"+uuid.uuid4().hex+".o")
 flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
 flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if a.cpp else ["-x","c","-std=c11"]
 r=subprocess.run([str(compiler),*flags,"-c",str(source),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False);assert r.returncode==0,r.stderr[:2000]
 e=parse(obj);assert set(e["exports"])=={"__tsl9_runtime_entry"} and not e["writable"]
 if a.red:assert not e["undefined"] and not e["relocs"]
 else:
  assert len(e["undefined"])==23 and len(e["relocs"])==31 and "__tsl9_can_rx_slots" in e["undefined"]
  assert all(x=="__tsl9_can_rx_slots" or x.startswith("tsl9_runtime_unported_") for x in e["undefined"]) and not any(r["type"]==51 for r in e["relocs"])
 bodies,proof,mismatches=check_four(e,static,a.red)
 r=subprocess.run([str(readelf),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R36-independent-fourbody-native","pass":not mismatches,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"compiler_flags":flags,"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"exports":e["exports"],"undefined":e["undefined"],"unit_relocations":len(e["relocs"]),"writable_allocated":e["writable"],"bodies":bodies,"relocation_proofs":proof,"body_mismatches":mismatches,"init_clock_semantics_independently_reviewed":False,"readelf_stdout_sha256":__import__("hashlib").sha256(r.stdout.encode()).hexdigest(),"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2));sys.exit(1 if mismatches else 0)
if __name__=="__main__":main()
