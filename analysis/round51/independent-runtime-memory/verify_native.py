"""Crosscompile only; R51 RED has a wrong symbolic target, not a missing body."""
import argparse,hashlib,json,pathlib,subprocess,sys,uuid
from elf_bridge_reference import HERE,BIN,sha,parse,check_bridge_reference
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--source-file",type=pathlib.Path,required=True);ap.add_argument("--header-file",type=pathlib.Path,required=True);ap.add_argument("--cpp",action="store_true");ap.add_argument("--red",action="store_true");a=ap.parse_args()
 compiler=TOOLS/"clang.exe";readelf=TOOLS/"llvm-readelf.exe";source=a.source_file.resolve();header=a.header_file.resolve();first=HERE/"prior-bridge-static-evidence.json";second=HERE/"prior-framer-byte-evidence.json";origin=HERE/"origin-evidence.json";bp=HERE/"native-bindings.json"
 guard=[pathlib.Path(__file__).resolve(),HERE/"elf_bridge_reference.py",BIN,source,header,first,second,origin,bp,compiler,readelf];before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 selector,peer,origins,bindings=read(first),read(second),read(origin),read(bp);assert selector["pass"] and peer["pass"] and origins["pass"] and origins["bridge_correction"]["same_numeric_origin_proven"]
 mode="cpp" if a.cpp else "c";build=HERE/("build-native-"+("red" if a.red else "green"));build.mkdir(exist_ok=True);obj=build/("bridge-"+mode+"-"+uuid.uuid4().hex+".o")
 flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
 flags+=["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if a.cpp else ["-x","c","-std=c11"]
 r=subprocess.run([str(compiler),*flags,"-c",str(source),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False);assert r.returncode==0,r.stderr[:2000]
 e=parse(obj);assert set(e["exports"])=={"tsl9_runtime_unported_82c8"} and not e["writable"] and len(e["relocs"])==5 and not any(r["type"] not in (17,23,24) for r in e["relocs"])
 functions=[s for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(functions)==2 and sum(s["bytes"] for s in functions)==470
 assert set(e["undefined"])==({"__tsl9_bridge_slots_c790","__tsl9_ble_state"} if a.red else {"__tsl9_config_records","__tsl9_ble_state"})
 ro=sum(s[5] for s in e["sections"] if s[1]==1 and s[2]&2 and not s[2]&4);assert ro==0
 bodies,pairs,edges,errors=check_bridge_reference(e,selector,peer,bindings,a.red)
 r=subprocess.run([str(readelf),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True);assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R51-independent-symbol-reference-native","pass":not errors,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"compiler_flags":flags,"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"exports":e["exports"],"undefined":e["undefined"],"unit_relocations":len(e["relocs"]),"allocated_nonexec_data_bytes":ro,"writable_allocated":e["writable"],"bodies":bodies,"PC_pair_proofs":pairs,"direct_edge_proofs":edges,"symbol_reference_errors":errors,"body_mismatches":[],"historical_oracle_code_bytes_reused":470,"new_original_code_ranges_read":[],"readelf_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),"initialized_data_or_table_payload_read":False,"protected_constant_content_read_or_standalone_digest":False,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"operation_on_device":False,"linked_image":False,"native_bin":False},separators=(",",":")));sys.exit(1 if errors else 0)
if __name__=="__main__":main()

