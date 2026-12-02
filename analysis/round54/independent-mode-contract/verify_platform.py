"""R54 24-object native audit; new8 bodies deep and prior bodies byte preservation."""
import argparse,hashlib,json,pathlib,subprocess,uuid
from elf_mode import HERE,sha,parse,body,own_relocs,resolve,check_mode,EXPORTS
from verify_native import TOOLS,flags
ROUND=HERE.parent;OLD=ROUND.parent/"fifty-third-round"
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def readonly(e):return {e["names"][i]:e["data"][s[4]:s[4]+s[5]] for i,s in enumerate(e["sections"]) if s[1]==1 and s[2]&2 and not s[2]&4 and s[5]}
def reloc_map(e):return sorted((e["names"][r["section"]],r["offset"],r["type"],r["symbol"]["name"],r["addend"]) for r in e["relocs"])
def key(r):return pathlib.Path(r["object"]).name.split("-")[0]
def target_name(e,r):
 q=r["symbol"];v=q["value"]+r["addend"];c=[x["name"] for x in e["symbols"].values() if x["type"]==2 and x["section"]==q["section"]!=0 and x["value"]==v];assert c
 if q["type"]==2:assert q["name"] in c;return q["name"]
 assert len(c)==1;return c[0]
def table(e):
 i=e["names"].index(".tsl9_vectors");s=e["sections"][i];assert s[5]==328;raw=e["data"][s[4]:s[4]+s[5]];rs=[r for r in e["relocs"] if r["section"]==i];assert len(rs)==62;rows=[]
 for r in rs:assert r["offset"]%4==0 and r["type"]==1 and r["addend"]==0;rows.append({"slot":r["offset"]//4,"target":target_name(e,r)})
 return raw,sorted(rows,key=lambda x:x["slot"])
def aliases(e):
 result=[]
 for a,t,size in (("tsl9_internal_rcc_apb1_18e96","tsl9_board_rcc_apb1_enable_18e96",30),("tsl9_internal_rtc_wait_18fc6","tsl9_event_rtc_wait_18fc6",16),("tsl9_internal_scheduler_register_9102","tsl9_sgpio_register_9102",300),("tsl9_internal_periph_clock_81b0","tsl9_periph_clock_81b0",26),("tsl9_internal_can_enqueue_129d8","tsl9_periph_can_enqueue_129d8",92),("tsl9_internal_gpio_setup_9a02","tsl9_sgpio_pin_init_9a02",30),("tsl9_internal_memset_8518","tsl9_tx_memset_8518",168),("tsl9_internal_timer_stop_93cc","tsl9_periph_timer_stop_93cc",34),("tsl9_internal_gate_8214","tsl9_tx_gate_8214",42),("tsl9_internal_scheduler_cancel_908e","tsl9_scheduler_cancel_908e",116),("tsl9_internal_spi_write_16652","tsl9_spi_write_16652",96),("tsl9_internal_spi_wait_16750","tsl9_spi_wait_16750",84),("tsl9_internal_spi_write_reg_167a4","tsl9_spi_write_reg_167a4",76),("tsl9_internal_storage_page_9b6c","tsl9_storage_page_9b6c",64),("tsl9_internal_tx_clear_c634","tsl9_tx_clear_c634",18)):
  x,y=e["symbols"][a],e["symbols"][t];assert x["section"]==y["section"]!=0 and x["value"]==y["value"] and x["bytes"]==y["bytes"]==size and x["type"]==y["type"]==2 and x["bind"]==1 and x["visibility"]==2
  result.append({"alias":a,"target":t,"bytes":size,"strong_GLOBAL_HIDDEN":True,"same_section_value_size_body":True})
 return result
NEW_ALIASES=(("tsl9_internal_feature_init_af18","tsl9_feature_init_af18",78),("tsl9_internal_feature_init_d0cc","tsl9_feature_init_d0cc",22),("tsl9_internal_feature_init_fee4","tsl9_feature_init_fee4",18),("tsl9_internal_can_filter_fill_12780","tsl9_can_filter_fill_12780",160),("tsl9_internal_can_filter_regs_188f6","tsl9_can_filter_regs_188f6",258),("tsl9_internal_spi_filters_16a38","tsl9_spi_filters_16a38",232),("tsl9_internal_sgpio_idle_9ace","tsl9_sgpio_idle_9ace",18),("tsl9_internal_control_zero_1063c","tsl9_control_zero_1063c",6))
def audit(e,old,j,k,static):
 assert len(e["exports"])==76 and len(e["undefined"])==119 and len(e["relocs"])==822 and not e["writable"] and not any(r["type"]==51 for r in e["relocs"])
 hidden=[n for n in e["exports"] if e["symbols"][n]["visibility"]==2];assert len(hidden)==25
 assert set(e["undefined"])==(set(old["undefined"])-EXPORTS)|{"tsl9_mode_reference_104ae","tsl9_mode_reference_199fc","tsl9_runtime_unported_13b5c"}
 checks=check_mode(e,static);assert not checks["body_mismatches"] and sum(x["defined_target"] for x in checks["direct_edge_proofs"])==29 and sum(x["defined_target"] for x in checks["PC_pair_proofs"])==4
 assert "tsl9_runtime_unported_13b5c" in e["undefined"]
 previous=[s for s in old["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(previous)==256 and len({(s["section"],s["value"],s["bytes"]) for s in previous})==239;preserved=[]
 for s in previous:
  n=s["name"];t=e["symbols"][n];assert all(t[a]==s[a] for a in ("type","bind","visibility","bytes")) and body(e,n)==body(old,n),n
  preserved.append({"symbol":n,"bytes":s["bytes"],"sha256":hashlib.sha256(body(e,n)).hexdigest()})
 current=[s for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(current)==272 and len({(s["section"],s["value"],s["bytes"]) for s in current})==247
 aliasproof=aliases(e)
 for alias,target,size in (("tsl9_internal_tx_apply_c544","tsl9_tx_apply_c544",206),("tsl9_internal_rf_cancel_1049a","tsl9_rf_cancel_1049a",20),*NEW_ALIASES):
  a,b=e["symbols"][alias],e["symbols"][target];assert a["section"]==b["section"]!=0 and a["value"]==b["value"] and a["bytes"]==b["bytes"]==size and a["type"]==b["type"]==2 and a["bind"]==1 and a["visibility"]==2
  aliasproof.append({"alias":alias,"target":target,"bytes":size,"strong_GLOBAL_HIDDEN":True,"same_section_value_size_body":True})
 oldcalls=[r for r in old["relocs"] if r["symbol"]["name"] in EXPORTS];assert oldcalls;callers=[]
 for r in oldcalls:
  assert r["type"] in (17,45) and not r["symbol"]["section"] and r["addend"]==0
  cs=[s for s in previous if s["section"]==r["section"] and s["value"]<=r["offset"]<s["value"]+s["bytes"]];assert len(cs)==1;s=cs[0];off=r["offset"]-s["value"];now=next(x for x in own_relocs(e,s["name"]) if x["relative_offset"]==off)
  assert now["type"]==r["type"] and resolve(e,now,r["symbol"]["name"])
  callers.append({"caller":s["name"],"offset":off,"type":r["type"],"now_defined":True,"symbol":r["symbol"]["name"]})
 raw,mapped=table(e);oldraw,oldmapped=table(old);assert raw==oldraw and mapped==oldmapped
 priorro,nowro=readonly(old),readonly(e);assert sum(map(len,priorro.values()))==413 and sum(map(len,nowro.values()))==441 and all(nowro[n]==v for n,v in priorro.items()) and len(nowro)==len(priorro)+1
 prior={key(x):x for x in k["components"]};now={key(x):x for x in j["components"]};assert len(prior)==23 and len(now)==24 and set(now)-set(prior)=={"target_mode_setup"};components=[];changed=[]
 counts={"target_feature_init":(27,27,59),"target_can_filters":(5,5,9),"target_scheduler_gpio":(9,7,10),"target_dispatch_control":(8,8,24)}
 for n,row in prior.items():
  q=now[n];same=q["object_sha256"]==row["object_sha256"];proof={"component":n,"old_sha256":row["object_sha256"],"new_sha256":q["object_sha256"],"unchanged":same}
  if not same:
   changed.append(n);assert n in counts;a,b=parse(pathlib.Path(row["object"])),parse(pathlib.Path(q["object"]));fns=[s for s in a["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];names,physical,relocs=counts[n]
   assert len(fns)==names and len({(s["section"],s["value"],s["bytes"]) for s in fns})==physical and len(a["relocs"])==relocs and all(body(a,s["name"])==body(b,s["name"]) for s in fns) and reloc_map(a)==reloc_map(b) and readonly(a)==readonly(b)
   proof.update({"old_named_functions_preserved":names,"old_physical_bodies_preserved":physical,"all_relocations_and_data_preserved":True,"only_added_same_body_aliases":True})
  components.append(proof)
 assert set(changed)==set(counts) and sum(x["unchanged"] for x in components)==19
 return {**checks,"old_named_functions_literal_preserved":preserved,"old_function_names":256,"old_physical_bodies":239,"current_function_names":272,"current_physical_bodies":247,"public_definitions":51,"hidden_alias_proofs":aliasproof,"hidden_definitions":hidden,"undefined":e["undefined"],"relocations":822,"component_comparison":components,"old_callers_now_defined":callers,"readonly_bytes":441,"old_readonly413B_preserved":True,"new_readonly28B_only":True,"vector":{"words":82,"relocations":62,"data_and_map_preserved":True,"map":mapped},"old_IRQ_and_reset_MEPC_bodies_literal_preserved":True,"13B5C_still_undefined":True}
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--cpp",action="store_true");a=ap.parse_args();mode="cpp" if a.cpp else"c"
 staticpath=HERE/"static-evidence.json";parentpath=HERE/"parent-receipts"/("platform-stage-"+mode+".json");oldpath=OLD/("platform-stage-"+mode+".json");j,k=read(parentpath),read(oldpath)
 guard=[staticpath,HERE/"input-snapshot.json",HERE/"platform-snapshot.json",pathlib.Path(__file__).resolve(),HERE/"elf_mode.py",HERE/"verify_native.py",TOOLS/"clang.exe",TOOLS/"ld.lld.exe",TOOLS/"llvm-readelf.exe",parentpath,oldpath,pathlib.Path(j["object"]),pathlib.Path(k["object"])]
 for m in ("input-snapshot.json","platform-snapshot.json"):
  for row in read(HERE/m)["items"]:
   p,q=pathlib.Path(row["source"]),pathlib.Path(row["copy"]);assert sha(p)==sha(q)==row["sha256"];guard.extend((p,q))
 for row in j["components"]+k["components"]:
  p=pathlib.Path(row["object"]);assert sha(p)==row["object_sha256"] and p.stat().st_size==row["object_bytes"];guard.append(p)
 before={str(p):sha(p) for p in guard};build=HERE/("build-platform-"+mode);build.mkdir(exist_ok=True);components=[]
 for row in j["components"]:
  name=key(row);source=HERE/"platform-input/src"/(name+".c");obj=build/(name+"-"+uuid.uuid4().hex+".o");assert source.exists()
  r=subprocess.run([str(TOOLS/"clang.exe"),*flags(a.cpp),"-c",str(source),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False);assert r.returncode==0,r.stderr[:2000]
  assert sha(obj)==row["object_sha256"]
  components.append({"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size})
 obj=build/("platform-"+uuid.uuid4().hex+".o");subprocess.run([str(TOOLS/"ld.lld.exe"),"-r","--no-relax",*[x["object"] for x in components],"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
 assert sha(obj)==j["object_sha256"] and obj.stat().st_size==j["object_bytes"]
 ownj=dict(j,object=str(obj),components=components);checks=audit(parse(obj),parse(pathlib.Path(k["object"])),ownj,k,read(staticpath))
 out=subprocess.run([str(TOOLS/"llvm-readelf.exe"),"-h","-s","-r",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R54-independent-platform-mode-contract","pass":True,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"object":str(obj),"object_bytes":obj.stat().st_size,"object_sha256":sha(obj),"compiler_flags":flags(a.cpp),"linker_flags":["-r","--no-relax"],"components":components,"parent_platform_exact_SHA_match":True,"old_receipt":str(oldpath),**checks,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest(),"new_original_scope_expanded":False,"original_or_authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False},separators=(",",":")))
if __name__=="__main__":main()



