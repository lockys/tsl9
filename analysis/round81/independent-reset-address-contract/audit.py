"""R81 raw-bit, integer and retained ELF/provenance checker; never runs target."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent;W=HERE.parents[1];A=W.parent;R=W/"eighty-first-round"
D=Path("C:/Users/locky/Documents/projects/re-tsl9");GUARDS={};STAT_GUARDS=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,prefix=False):
    p=Path(p).resolve();b=p.read_bytes();GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b),"prefix_only":prefix};return b
def load(p):return json.loads(read(p).decode("utf-8-sig"))
def write(n,j):(HERE/n).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v

def jal(pc,v):
    assert v&127==0x6f
    im=((v>>31)&1)<<20|((v>>12)&255)<<12|((v>>20)&1)<<11|((v>>21)&1023)<<1;delta=sx(im,21)
    return {"PC":pc,"rd":(v>>7)&31,"signed_displacement":delta,"target":(pc+delta)&0xffffffff}
def pair(rows,pc):
    v=int.from_bytes(bytes.fromhex(rows[pc]["bytes"]),"little");lo=int.from_bytes(bytes.fromhex(rows[pc+4]["bytes"]),"little")
    assert v&127==0x17 and lo&127==0x13 and (lo>>12)&7==0
    rd=(v>>7)&31;assert rd==(lo>>15)&31==(lo>>7)&31
    upper=v&0xfffff000;lower=sx(lo>>20,12)
    return {"PC":pc,"rd":rd,"upper_value":upper,"signed_low":lower,"target":(pc+upper+lower)&0xffffffff}

def helpers():
    old=W/"seventy-ninth-round/independent-native-migration-review"
    j=load(old/"final-audit.json");assert j["passed"] and j["sealed"]
    m=next(x for x in j["members"] if x["path"]=="audit.py");b=read(old/"audit.py");assert len(b)==m["bytes"] and sha(b)==m["sha256"]
    spec=importlib.util.spec_from_file_location("sealed_R79_ELF_metadata",old/"audit.py");a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    h,E=a.helpers()
    for p,x in a.GUARDS.items():GUARDS[p]=dict(x,prefix_only=False)
    return h,E

def numeric_fixtures():
    assert 0x18406+0x1fff8000-1030==0x20010000
    assert 0x1840a+0x1fff8000-1030==0x20010004 # Wrong PC countercase.
    assert 0x18406+0x1fff8000+0xbfa==0x20011000 # Unsigned LO countercase.
    assert (0x20010000&15)==0 and 0x20010000-0x2000c950==14000
    assert not 0x20004000<=0x20010000<0x2000c950
    assert jal(0x18484,0x37d2706f)=={"PC":0x18484,"rd":0,"signed_displacement":162684,"target":0x40000}
    assert jal(0x18484,0x37d270ef)["rd"]==1 # Wrong call would create ra=18488.
    assert jal(0x18474,0x02a000ef)["target"]==0x1849e
    for pc in(0x18406,0x8000,0x1ac00,0x20000):
        delta=(0x20010000-pc)&0xffffffff;hi=((delta+0x800)>>12)&0xfffff;lo=sx(delta&0xfff,12)
        assert(pc+(hi<<12)+lo)&0xffffffff==0x20010000
        if pc==0x18406:assert(hi,lo)==(0x1fff8,-1030)
    # This policy distinguishes an address expectation from a code provider.
    def address_proposal(role,value,allocated,claims_physical):
        return role=="SP-expectation" and value==0x20010000 and not allocated and not claims_physical
    assert address_proposal("SP-expectation",0x20010000,False,False)
    assert not address_proposal("SP-expectation",0x20010000,True,False)
    assert not address_proposal("SP-expectation",0x20010000,False,True)
    assert not address_proposal("ROM-code",0x40000,False,False)
    return {"passed":True,"PC_relative_reencoding_integer_cases":4,"countercases":["AUIPC PC+4 is wrong","unsigned LO is wrong","ROM rd1 changes link semantics","stack top outside existing RAM object","allocation or physical-validity claim is not an address-only proposal","known ROM PC is not a code provider"],"target_execution":False}

def coverage():
    r31=load(W/"thirty-first-round/independent-startup/static-evidence.json")
    contracts=load(W/"ninth-round/rom/contracts.json");loader=contracts["loader"]
    out=[]
    for image,expected in(("runtime",76800),("boot",12288)):
        rec=next(r for r in r31["records"] if r["image"]==image);assert rec["image_bytes"]==expected
        base=int(loader["target_handoff"][image]["entry"],16)
        assert base==({"runtime":0x8000,"boot":0x1000}[image])
        p=A/"tsl9-server-current"/f"TSL9-{image}-api-payload.bin"
        assert p.stat().st_size==expected;STAT_GUARDS.append({"path":str(p.resolve()),"bytes":expected,"content_opened":False})
        candidates=[digest for name,digest in r31["source_tool_sha256"].items() if name.endswith(p.name)]
        assert len(candidates)==1
        out.append({"image":image,"base":base,"end_exclusive":base+expected,"bytes":expected,"retained_carrier_sha256_not_rehashed":candidates[0],"contains_40000":base<=0x40000<base+expected,"content_opened_this_checker":False})
    assert not any(x["contains_40000"] for x in out)
    assert loader["root_loader_0_to_0xfff_present_in_targets"] is False
    assert all(not(x["base"]<0x1000 and x["end_exclusive"]>0) for x in out)
    ref=load(W/"fifty-ninth-round/independent-rom-inventory/final-audit.json")
    assert ref["sealed"] and ref["public_reset_JAL_destination"]=="0x6dd04" and ref["destination_code_retained"] is False
    read(W/"fifty-ninth-round/independent-rom-inventory/README.md")
    read(W/"sixty-fifth-round/independent-reset-linkage/README.md")
    return {"passed":True,"original_carriers":out,"absent_root_half_open":[0,4096],"public_candidate_only":{"reset_entry":0x40000,"retained_target":0x6dd04,"target_code_retained":False,"physical_identity_proved":False},"missing_code_provider_cannot_be_replaced_by_raw_PC":True}

def native(h,E,entry,rows,cfg):
    p=load(entry["producer"]);assert sha(read(entry["producer"]))==entry["producer_sha256"]
    assert p["mode"]==entry["mode"] and not p["target_executed"]
    x=p["objects"]["memory"];b=read(x["path"]);assert len(b)==x["bytes"] and sha(b)==x["sha256"]==entry["memory_sha256"]
    assert x["sha256"]=="32f5a12ed33ecae7068b816d3363dd3ff92e26f908df13b0ab326ccd40e4e96e"
    e=E(x["path"],x["bytes"],x["sha256"])
    m={e.bysection[g["output_section"]]["index"]:g["original_va"] for g in cfg["output_groups"]};m[e.bysection[".tsl9_runtime_ram"]["index"]]=0x20004000
    def target(r):
        s=r["symbol"];return None if not s["section_index"] else m[s["section_index"]]+s["value"]+r["addend"]
    rr={m[e.bysection[r["section"]]["index"]]+r["offset"]:r for r in e.relocs if 0x183fe<=m[e.bysection[r["section"]]["index"]]+r["offset"]<0x18488}
    assert len(rr)==14 and Counter(r["type"] for r in rr.values())==Counter({23:6,24:6,17:2})
    sp=rr[0x18406];spl=rr[0x1840a];rom=rr[0x18484]
    assert(sp["type"],sp["symbol"]["name"],sp["symbol"]["section_index"],sp["addend"])==(23,"__tsl9_stack_top",0,0)
    assert(spl["type"],target(spl))==(24,0x18406)
    assert(rom["type"],rom["symbol"]["name"],rom["symbol"]["section_index"],rom["addend"])==(17,"__tsl9_rom_entry",0,0)
    for r in(sp,rom):assert(r["symbol"]["type"],r["symbol"]["size"],r["symbol"]["bind"],r["symbol"]["value"])==(0,0,1,0)
    for pc in(0x183fe,0x1840e,0x18436,0x18464,0x18478):assert target(rr[pc])==pair(rows,pc)["target"]
    assert target(rr[0x18474])==0x1849e and rr[0x18474]["symbol"]["name"]=="sc_native_init"
    bodyrows=[r for pc,r in rows.items() if 0x183fe<=pc<0x18488]
    for row in bodyrows:
        pc=row["addr"];n=row["size"];orig=int.from_bytes(bytes.fromhex(row["bytes"]),"little");rel=rr.get(pc)
        mask={23:0xfffff000,24:0xfff00000,17:0xfffff000}[rel["type"]] if rel else 0
        actual=int.from_bytes(h.mapped(e,m,pc,n),"little");assert actual==orig&~mask,(hex(pc),"instruction/register bits differ")
    s=next(s for s in e.symbols if s["name"]=="tsl9_reset_entry");assert(s["size"],s["type"],s["bind"])==(138,2,1)
    assert m[s["section_index"]]+s["value"]==0x183fe
    for name,origin,size in(("tsl9_reset_mret_18488",0x18488,4),("tsl9_default_irq_1848c",0x1848c,4),("tsl9_default_irq_18490",0x18490,2)):
        sy=next(s for s in e.symbols if s["name"]==name);assert sy["size"]==size and m[sy["section_index"]]+sy["value"]==origin
        assert e.symbol_bytes(sy)==bytes.fromhex(rows[origin]["bytes"])
    image=[r for r in e.relocs if m[e.bysection[r["section"]]["index"]]+r["offset"]==0x8000]
    assert len(image)==1 and image[0]["type"]==17 and image[0]["symbol"]["name"]=="tsl9_reset_entry" and target(image[0])==0x183fe
    assert e.undefined()==["__tsl9_opaque_address_19d10","__tsl9_rom_entry","__tsl9_stack_top"]
    log=read(p["strict_log"]);assert sha(log)==p["strict_log_sha256"] and p["strict_exit"]!=0
    assert sorted(set(re.findall(r"undefined symbol: ([^\r\n]+)",log.decode("utf-8-sig"))))==e.undefined()
    return {"passed":True,"mode":entry["mode"],"memory":x,"reset_bytes":138,"reset_relocations":14,"stack_HI_symbol_undefined":True,"stack_LO_targets_own_HI":True,"ROM_JAL_rd0_preserved":True,"ROM_provider_undefined":True,"image_reset_clock_bindings_match_original":True,"suffix_three_distinct_code_backings_preserved":True,"remaining_UND":e.undefined(),"strict_exit":p["strict_exit"],"target_ready":False}

def check():
    assert not(HERE/"final-audit.json").exists()
    c=read(A/"tsl9-reconstruction-analysis/runtime-linear-disassembly.json");assert sha(c)=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    rows={r["addr"]:r for r in json.loads(c) if r["addr"]==0x8000 or 0x183fe<=r["addr"]<0x18492}
    rrows=[r for pc,r in rows.items() if pc!=0x8000];assert len(rrows)==40 and sum(r["size"] for r in rrows)==148
    pairs=[pair(rows,p) for p in(0x183fe,0x18406,0x1840e,0x18436,0x18464,0x18478)]
    assert[(p["rd"],p["target"]) for p in pairs]==[(3,0x20004000),(2,0x20010000),(10,0x1a7e0),(11,0x2000c950),(5,0x8038),(5,0x8fe6)]
    jumps=[jal(pc,int.from_bytes(bytes.fromhex(rows[pc]["bytes"]),"little")) for pc in(0x8000,0x18474,0x18484)]
    assert[(j["rd"],j["target"]) for j in jumps]==[(0,0x183fe),(1,0x1849e),(0,0x40000)]
    # No reset instruction uses SP as an address base; only the two original
    # instructions write SP. Frame validity is therefore not supplied here.
    stack_uses=[];sp_writes=[]
    for r in rrows:
        pc=r["addr"];v=int.from_bytes(bytes.fromhex(r["bytes"]),"little")
        if r["size"]==4:
            op=v&127
            if op in(3,0x23) and (v>>15)&31==2:stack_uses.append(pc)
            if op in(0x17,0x13,0x33,0x37,3,0x6f,0x67) and (v>>7)&31==2:sp_writes.append(pc)
        else:
            # The only compressed forms in this admitted span are C.ADDI,
            # C.LI and C.J. Explicitly reject unaccounted stack forms.
            assert v&3==1 and v>>13 in(0,2,5)
            if v>>13 in(0,2) and (v>>7)&31==2:sp_writes.append(pc)
    assert not stack_uses and sp_writes==[0x18406,0x1840a]
    manifest=load(D/"export-manifest.json");assert sha(read(D/"export-manifest.json"))=="ef69e7741af8e4271250f1a24cb5c56b1fcf35005d8a29690deda2454a133e44"
    assert manifest["current_experiment_verification_file"]=="verification-r80.json"
    ver=load(D/"verification-r80.json");assert ver["passed"] and not ver["target_ready"]
    for name in("target_reset_fidelity.c","target_reset_fidelity.h","target_reset.c","target_reset.h"):read(D/"experiments/tsl9-contract-model/src"/name)
    ps=read(D/"experiments/tsl9-contract-model/verify-image-platform-native.ps1").decode("utf-8-sig")
    compilation=re.search(r"foreach\(\$nativeUnit in @\((.*?)\)\)",ps,re.S);assert compilation
    unitnames=re.findall(r"'([^']+)'",compilation.group(1));assert"target_reset_fidelity"in unitnames and"target_reset"not in unitnames
    cfg=load(D/"experiments/tsl9-lookup-domain-closure/layout/closure.json")
    h,E=helpers();langs=[native(h,E,x,rows,cfg) for x in ver["actual_destination_languages"]]
    assert len(langs)==2 and langs[0]["memory"]["sha256"]==langs[1]["memory"]["sha256"]
    read(R/"SCOPE.md",True);contract=load(HERE/"contract.json")
    assert contract["stack"]["known_literal_result"]=="20010000" and contract["ROM"]["numeric_target"]=="40000"
    result={"schema":"R81-independent-reset-address-evidence","passed":True,"findings":[],"target_ready":False,"phase":"R81 proposal-only; actual delivered R80 D; no bindings changed",
      "canonical_reset_instructions":rrows,"AUIPC_pairs_decoded_from_bits":pairs,"JALs_decoded_from_bits":jumps,"SP_write_PCs":sp_writes,"SP_memory_bases_in_reset":stack_uses,
      "register_effect_limits":{"initial_SP_intermediate_before_ADDI":0x20010406,"initial_SP_final":0x20010000,"clock_JAL_writes_ra":0x18478,"ROM_JAL_writes_ra":False,"ROM_JAL_links_to_18488":False,"external_callee_or_ROM_state_retention_is_not_proved_by_reset_operand_arithmetic":True},
      "host_integer_and_policy_fixtures":numeric_fixtures(),"carrier_and_ROM_coverage":coverage(),"active_reset_unit":"target_reset_fidelity","legacy_reset_not_compiled":True,"languages":langs,
      "diagnostics":[{"operation":"old seal schema metadata inventory","failure":"KeyError: members","correction":"R59/R65/R51 have different retained schemas; use actual keys/provenance metadata, without modifying seals","firmware_or_product_changed":False}],
      "original_BIN_data_ROM_BOOT_identity_contents_opened":False,"compiler_linker_or_native_producer_run":False,"target_execution_emulation_network_hardware":False}
    result["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"]);result["metadata_only_stat_guards"]=STAT_GUARDS
    write("evidence.json",result)
    print(json.dumps({"passed":True,"languages":2,"SP_literal":"0x20010000","ROM_JAL_target":"0x40000","stack_value_unknown":False,"stack_or_ROM_physical_provider_proved":False,"binding_performed":False,"target_ready":False}))

def guards(j):
    for x in j["input_guards"]:
        b=Path(x["path"]).read_bytes();b=b[:x["bytes"]] if x.get("prefix_only") else b
        assert len(b)==x["bytes"] and sha(b)==x["sha256"],x["path"]
    for x in j["metadata_only_stat_guards"]:assert Path(x["path"]).stat().st_size==x["bytes"]
def seal():
    assert not(HERE/"final-audit.json").exists();e=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"));assert e["passed"];guards(e)
    ms=[]
    for n in("README.md","contract.json","audit.py","evidence.json"):
        b=(HERE/n).read_bytes();ms.append({"path":n,"bytes":len(b),"sha256":sha(b)})
    write("final-audit.json",{"schema":"R81-independent-reset-address-seal","passed":True,"sealed":True,"findings":[],"target_ready":False,"phase":e["phase"],"actual_checker_exit":0,"members":ms,"input_guards":e["input_guards"],"metadata_only_stat_guards":e["metadata_only_stat_guards"],"non_build_files_including_this_receipt":5,"stop_after_seal":True})
    verify()
def verify():
    j=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"));guards(j)
    for x in j["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    assert sorted(p.name for p in HERE.iterdir() if p.is_file())==["README.md","audit.py","contract.json","evidence.json","final-audit.json"]
    b=(HERE/"final-audit.json").read_bytes();print(json.dumps({"passed":True,"files":5,"final_audit_bytes":len(b),"sha256":sha(b),"target_ready":False}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["check","seal","verify"]);a=p.parse_args();{"check":check,"seal":seal,"verify":verify}[a.action]()
