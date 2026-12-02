"""Crosscompile frozen sources into ET_REL, independent byte/relocation proof only."""
import argparse,json,pathlib,subprocess,sys,uuid,hashlib
from elf_dispatch import HERE,BIN,sha,parse,check_dispatch
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
FLAGS=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
def flags(cpp):return FLAGS+(["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if cpp else ["-x","c","-std=c11"])
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--cpp",action="store_true");ap.add_argument("--red",action="store_true");a=ap.parse_args()
 source=HERE/("red-input" if a.red else"green-input")/"src/target_dispatch.c";header=source.with_suffix(".h");compiler=TOOLS/"clang.exe";readelf=TOOLS/"llvm-readelf.exe";staticpath=HERE/"static-evidence.json"
 guard=[source,header,compiler,readelf,BIN,staticpath,HERE/"elf_dispatch.py",pathlib.Path(__file__).resolve(),HERE/"input-snapshot.json"]
 before={str(p):sha(p) for p in guard};static=json.loads(staticpath.read_text());assert static["pass"] and before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 build=HERE/("build-red" if a.red else"build-green");build.mkdir(exist_ok=True);mode="cpp" if a.cpp else"c";obj=build/("dispatch-"+mode+"-"+uuid.uuid4().hex+".o")
 cmd=[str(compiler),*flags(a.cpp),"-c",str(source),"-o",str(obj)];r=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",timeout=30,check=False);assert r.returncode==0,r.stderr[:2000]
 e=parse(obj);result=check_dispatch(e,static,a.red);functions=[s for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]]
 assert len(functions)==2 and set(e["exports"])=={"tsl9_runtime_unported_14af8"} and not e["writable"]
 ro=sum(s[5] for s in e["sections"] if s[1]==1 and s[2]&2 and not s[2]&4);assert ro==60
 undefined={"__tsl9_state_bfb4","tsl9_dispatch_reference_1051c"}|{x["symbol"] for x in result["direct_edge_proofs"] if not x["defined_target"]}
 if a.red:assert set(e["undefined"])=={"__tsl9_state_bfb4"} and sum(s["bytes"] for s in functions)==12 and len(e["relocs"])==2
 else:assert set(e["undefined"])==undefined and len(undefined)==70 and len(e["relocs"])==121 and sum(s["bytes"] for s in functions)==1888 and all(r["type"] in (17,23,24,35,39) for r in e["relocs"])
 out=subprocess.run([str(readelf),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R52-independent-dispatch-native","pass":not a.red,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"compiler_flags":flags(a.cpp),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"exports":e["exports"],"undefined":e["undefined"],"unit_function_count":2,"unit_relocations":len(e["relocs"]),"allocated_nonexec_data_bytes":ro,"writable_allocated":e["writable"],**result,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest(),"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},separators=(",",":")))
 sys.exit(1 if a.red else 0)
if __name__=="__main__":main()

