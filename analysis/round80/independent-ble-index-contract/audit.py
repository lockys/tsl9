"""Offline code/metadata and integer proof; no target or producer execution."""
import argparse
from collections import Counter, deque
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
WORK=W.parent
R=W/"eightieth-round"
D=Path("C:/Users/locky/Documents/projects/re-tsl9")
GUARDS={}

def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,prefix=False):
    p=Path(p).resolve();b=p.read_bytes()
    GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b),"prefix_only":prefix}
    return b
def load(p):return json.loads(read(p).decode("utf-8-sig"))
def write(n,j):(HERE/n).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def cimm(v):return sx(((v>>12)&1)<<5|((v>>2)&31),6)

def transfer(pc,v,n):
    if n==4:
        op=v&127
        if op==0x6f:
            im=((v>>31)&1)<<20|((v>>12)&255)<<12|((v>>20)&1)<<11|((v>>21)&1023)<<1
            return dict(kind="JAL",target=(pc+sx(im,21))&0xffffffff,rd=(v>>7)&31)
        if op==0x63:
            im=((v>>31)&1)<<12|((v>>7)&1)<<11|((v>>25)&63)<<5|((v>>8)&15)<<1
            return dict(kind="BRANCH",target=(pc+sx(im,13))&0xffffffff,funct3=(v>>12)&7,rs1=(v>>15)&31,rs2=(v>>20)&31)
        if op==0x67:
            return dict(kind="INDIRECT",rd=(v>>7)&31,rs1=(v>>15)&31,imm=sx(v>>20,12))
    elif n==2:
        q=v&3;f=v>>13
        if q==1 and f in(1,5):
            im=((v>>12)&1)<<11|((v>>11)&1)<<4|((v>>9)&3)<<8|((v>>8)&1)<<10|((v>>7)&1)<<6|((v>>6)&1)<<7|((v>>3)&7)<<1|((v>>2)&1)<<5
            return dict(kind="CJ",target=(pc+sx(im,12))&0xffffffff,rd=int(f==1))
        if q==1 and f in(6,7):
            im=((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5
            return dict(kind="CB",target=(pc+sx(im,9))&0xffffffff,funct3=f,rs1=8+((v>>7)&7))
        if q==2 and f==4 and not((v>>2)&31) and (v>>7)&31:
            return dict(kind="INDIRECT",rd=(v>>12)&1,rs1=(v>>7)&31,imm=0)
    return None

def reachable(edges,start,blocked=set()):
    todo=[start];seen=set()
    while todo:
        p=todo.pop()
        if p in seen or p in blocked:continue
        seen.add(p);todo.extend(edges.get(p,[]))
    return seen

def important_operands(rows):
    words={p:int.from_bytes(bytes.fromhex(r["bytes"]),"little") for p,r in rows.items()}
    def I(pc,op,rd,rs1,imm,f=0):
        v=words[pc];assert(v&127,(v>>7)&31,(v>>15)&31,sx(v>>20,12),(v>>12)&7)==(op,rd,rs1,imm,f),hex(pc)
    def C(pc,f,rd,imm):
        v=words[pc];assert(v&3,v>>13,(v>>7)&31,cimm(v))==(1,f,rd,imm),hex(pc)
    def CR(pc,rd,rs2):
        v=words[pc];assert(v&3,v>>13,(v>>7)&31,(v>>2)&31)==(2,4,rd,rs2),hex(pc)
    def S(pc,rs1,rs2,imm):
        v=words[pc];im=((v>>25)<<5)|((v>>7)&31)
        assert(v&127,(v>>12)&7,(v>>15)&31,(v>>20)&31,sx(im,12))==(0x23,0,rs1,rs2,imm),hex(pc)
    I(0x11eb0,0x13,21,3,332);C(0x11eb4,2,20,0);CR(0x11eb6,22,21)
    hi=words[0x11eb8];lo=words[0x11ebc]
    assert hi&127==0x17 and (hi>>7)&31==24
    I(0x11ebc,0x13,24,24,1048)
    assert (0x11eb8+(hi&0xfffff000)+sx(lo>>20,12))&0xffffffff==0x1a2d0
    C(0x11ec0,2,25,6);v=words[0x11ec2];assert(v&127,(v>>7)&31,v&0xfffff000)==(0x37,26,0x40000)
    C(0x11ec6,2,23,4);I(0x11ec8,3,15,21,0,4);I(0x11ecc,0x13,11,20,1,1);C(0x11ed0,2,12,6)
    CR(0x11ed2,11,15);assert words[0x11ed2]&(1<<12)
    v=words[0x11ed4];assert(v&127,(v>>7)&31,(v>>15)&31,(v>>20)&31,v>>25,(v>>12)&7)==(0x33,11,11,25,1,0)
    I(0x11ed8,3,15,26,60,2);CR(0x11edc,10,19);CR(0x11ede,11,24);assert words[0x11ede]&(1<<12)
    assert transfer(0x11ee0,words[0x11ee0],2)==dict(kind="INDIRECT",rd=1,rs1=15,imm=0)
    v=words[0x11ee4];assert(v&127,(v>>7)&31,(v>>15)&31,(v>>20)&31,v>>25)==(0x33,14,22,20,0)
    I(0x11ee8,3,15,14,0,4);C(0x11eee,0,15,1);I(0x11ef0,0x13,15,15,255,7);S(0x11ef4,14,15,0)
    d=transfer(0x11ef8,words[0x11ef8],4);assert(d["kind"],d["funct3"],d["rs1"],d["rs2"],d["target"])==("BRANCH",7,13,15,0x1228e)
    I(0x11f04,0x13,20,20,128);S(0x11f1e,21,0,0);C(0x11f22,0,20,1);C(0x11f24,0,21,1)
    d=transfer(0x11f26,words[0x11f26],4);assert(d["kind"],d["funct3"],d["rs1"],d["rs2"],d["target"])==("BRANCH",1,20,23,0x11ec8)
    assert transfer(0x11f1c,words[0x11f1c],2)["target"]==0x11ae6
    assert transfer(0x11f2a,words[0x11f2a],2)["target"]==0x1228e
    return {"passed":True,"AUIPC_numeric_target":0x1a2d0,"fresh_slot_numeric_address":0x4003c,"callee_preserved_registers_needed":["s3","s4","s5","s6","s7","s8","s9","s10","gp","sp"]}

def finite_checks():
    # Finite integer sets, not interpretation/emulation of firmware.
    intervals=[(6*(u+2*k),6*(u+2*k)+6) for k in range(4) for u in range(256)]
    covered={p for a,b in intervals for p in range(a,b)}
    assert covered==set(range(1572)) and max(a for a,b in intervals)==1566
    assert 0x1a2d0+1572==0x1a8f4 and 0x1a2d0+1571==0x1a8f3
    assert 6*(255+2*3)+6>1571 # shrink-by-one is invalid.
    assert 6*(255+2*3)+6>6*(2+2*3)+6 # guessed small U8 invalid.
    assert 6*(255+2*4)+6>1572 # loss of k==0..3 invariant breaks view.
    # A callee that clobbers k/s7 defeats the source recurrence: equality-only
    # stopping does not clamp an arbitrary raw k to [0,4).
    clobbered_k=4;next_k=clobbered_k+1;assert next_k!=4 and 6*(255+2*next_k)+6>1572
    assert (255+1)&255==0 and (0+1)&255==1 and (1+1)&255==2
    vectors=[(0x004000ef,4,0x1004),(0xffdff06f,4,0xffc),(0x00000263,4,0x1004),(0xfe000ee3,4,0xffc),(0xa009,2,0x1002),(0xbffd,2,0xffe),(0xc009,2,0x1002),(0xdc7d,2,0xffe)]
    for word,n,target in vectors:assert transfer(0x1000,word,n)["target"]==target
    return {"passed":True,"integer_cases":1024,"union_bytes":len(covered),"max_start":1566,"manual_control_vectors":8,"countercases":["1571B misses final byte","guessed U8<=2 misses allowed indices","k=4 exceeds view","provider clobbers k: equality-stop is not a clamp"],"U8_wrap_cases":3}

def native_metadata(rows):
    old=W/"seventy-ninth-round/independent-native-migration-review"
    seal=load(old/"final-audit.json");assert seal["passed"] and seal["sealed"]
    for name in("audit.py","evidence.json"):
        b=read(old/name);member=next(x for x in seal["members"] if x["path"]==name);assert len(b)==member["bytes"] and sha(b)==member["sha256"]
    spec=importlib.util.spec_from_file_location("sealed_R79_review_helpers",old/"audit.py");mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    h,E=mod.helpers()
    for key,rec in mod.GUARDS.items():GUARDS[key]=dict(rec,prefix_only=False)
    ev=load(old/"evidence.json");a=ev["languages"]["c"]["objects"]["memory"]
    b=read(a["path"]);assert len(b)==a["bytes"] and sha(b)==a["sha256"]
    e=E(a["path"],a["bytes"],a["sha256"])
    cfg=load(W/"seventy-ninth-round/model-root/experiments/tsl9-lookup-domain-closure/layout/closure.json")
    m={e.bysection[g["output_section"]]["index"]:g["original_va"] for g in cfg["output_groups"]};m[e.bysection[".tsl9_runtime_ram"]["index"]]=0x20004000
    incoming=[];addrrefs=[];pair=[]
    for r in e.relocs:
        s=r["symbol"];site=m[e.bysection[r["section"]]["index"]]+r["offset"]
        if s["section_index"]not in(0,65521):
            dest=m[s["section_index"]]+s["value"]+r["addend"]
            if 0x11eb0<=dest<0x11f2c:
                (incoming if r["type"]in(16,17,44,45) else addrrefs).append({"PC":site,"target":dest,"type":r["type"]})
        if site in(0x11eb8,0x11ebc):pair.append({"PC":site,"type":r["type"],"symbol":s["name"],"undefined":s["section_index"]==0,"target":None if s["section_index"]==0 else m[s["section_index"]]+s["value"]+r["addend"]})
    # LOCAL branches in this old TU were resolved by the assembler, so RELA
    # alone is not a complete local-control inventory. Read admitted code bits.
    assert incoming==[]
    native_incoming=[];local_controls=0
    for pc,row in rows.items():
        n=row["size"];original=int.from_bytes(bytes.fromhex(row["bytes"]),"little")
        d=transfer(pc,original,n)
        if d and "target" in d and 0x11844<=d["target"]<0x12388:
            actual=int.from_bytes(h.mapped(e,m,pc,n),"little")
            assert actual==original,(hex(pc),"resolved local control bits differ")
            nd=transfer(pc,actual,n);assert nd==d;local_controls+=1
            if 0x11eb0<=nd["target"]<0x11f2c:native_incoming.append({"PC":pc,**nd})
    assert[(x["PC"],x["target"],x["kind"]) for x in native_incoming]==[(0x11ee2,0x11f1e,"CB"),(0x11f26,0x11ec8,"BRANCH")]
    hi=next(r for r in pair if r["PC"]==0x11eb8);lo=next(r for r in pair if r["PC"]==0x11ebc)
    assert(hi["type"],hi["symbol"],hi["undefined"])==(23,"__tsl9_ble_event_ro_1a2d0",True)
    assert(lo["type"],lo["target"])==(24,0x11eb8)
    for pc,mask in((0x11eb8,0xfffff000),(0x11ebc,0xfff00000)):
        original=int.from_bytes(bytes.fromhex(rows[pc]["bytes"]),"little")
        actual=int.from_bytes(h.mapped(e,m,pc,4),"little");assert actual==original&~mask
    return {"passed":True,"retained_R79_memory":a,"current_source_matches_delivered_R79_body":True,"control_RELA_incoming":incoming,"resolved_local_controls_bitchecked":local_controls,"native_control_incoming":native_incoming,"address_or_LO_anchor_refs":addrrefs,"lookup_pair":pair,"outside_source_incoming_found":False,"arbitrary_indirect_incoming_excluded":False,"RELA_scan_alone_is_not_complete_local_CFG":True}

def check():
    assert not(HERE/"final-audit.json").exists()
    b=read(WORK/"tsl9-reconstruction-analysis/runtime-linear-disassembly.json")
    assert sha(b)=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    allrows=json.loads(b);selected=[r for r in allrows if 0x11844<=r["addr"]<0x12388];rows={r["addr"]:r for r in selected}
    cursor=0x11844;edges={};decoded=[]
    for r in selected:
        pc=r["addr"];v=int.from_bytes(bytes.fromhex(r["bytes"]),"little");n=r["size"]
        assert pc==cursor and n==len(bytes.fromhex(r["bytes"]))==(2 if v&3!=3 else 4);cursor+=n
        d=transfer(pc,v,n);nxt=pc+n
        if not d:out=[nxt]
        elif d["kind"]in("BRANCH","CB"):out=[d["target"],nxt]
        elif d["kind"]in("JAL","CJ"):out=[d["target"]] if not d["rd"] else [nxt]
        else:out=[nxt] if d["rd"] else []
        assert all(x in rows for x in out),(hex(pc),out)
        edges[pc]=out
        if d:
            if "target" in d:assert d["target"]==r["jump"],hex(pc)
            decoded.append(dict(PC=pc,**d))
    assert cursor==0x12388 and len(rows)==915
    live=reachable(edges,0x11844);assert 0x11ec8 in live
    for dom in(0x11eb0,0x11eb4,0x11eb8,0x11ec0,0x11ec2,0x11ec6):assert 0x11ec8 not in reachable(edges,0x11844,{dom}),hex(dom)
    assert 0x11ec8 not in reachable(edges,0x11f04,{0x11eb4})
    external=[{"PC":p,"target":q} for p,qs in edges.items() if not 0x11eb0<=p<0x11f2c for q in qs if 0x11eb0<=q<0x11f2c]
    assert external==[{"PC":0x11eac,"target":0x11eb0}]
    core=[{"PC":p,"target":q} for p,qs in edges.items() if not 0x11ec8<=p<0x11f2c for q in qs if 0x11ec8<=q<0x11f2c]
    assert core==[{"PC":0x11ec6,"target":0x11ec8}]
    recorded=[{"PC":r["addr"],"field":f,"target":r[f]} for r in allrows for f in("jump","fail") if 0x11eb0<=r.get(f,-1)<0x11f2c]
    assert all(0x11844<=r["PC"]<0x12388 for r in recorded)
    h=load(W/"ninth-round/rom/official-header.json");alias=next(a for a in h["aliases"] if a["name"]=="tmos_memcmp")
    assert(alias["offset"],alias["index"],alias["line"])==(60,2,2771)
    assert "const void *src1, const void *src2, uint32_t len" in alias["exact_definition"]
    assert h["source"]["raw_sha256"]=="647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c"
    manifest=read(D/"export-manifest.json");assert sha(manifest)=="fcf3085e1653e7984abf9e895e4337bf4e5ad07abbac06ecaa03c1ce0a0c5c94"
    source=read(D/"experiments/tsl9-contract-model/src/target_ble_event_handler.c");assert sha(source)=="b5d08f9cb99427293fab25b1bc953e92f82143232250e6e3a319aa2e2527900c"
    read(R/"SCOPE.md",True);proposal=load(HERE/"proposal.json")
    assert proposal["conditional_index_domain"]["selected_half_open"]==[0x1a2d0,0x1a8f4]
    result={"schema":"R80-independent-ble-index-check","passed":True,"findings":[],"target_ready":False,"phase":"R80 proposal-only; current delivered R79",
       "important_raw_operands":important_operands(rows),"integer_checks":finite_checks(),"header_candidate":{"source":h["source"],"alias":alias,"physical_ABI_proved":False},
       "CFG":{"rows":len(rows),"reachable_rows":len(live),"raw_control_decode_counts":dict(Counter(x["kind"] for x in decoded)),"normal_call_return_assumed":True,"setup_dominates_core":True,"s4_plus128_path_has_no_backedge_without_reset":True,"external_region_entries":external,"external_core_entries":core,"canonical_recorded_incoming":recorded},
       "loop_code_rows":[{k:r[k] for k in("addr","size","bytes","opcode")} for r in selected if 0x11eb0<=r["addr"]<0x11f2c],
       "all_handler_control_transfers_decoded_from_bits":decoded,"native_metadata":native_metadata(rows),
       "observation_diagnostics":[{"failure":"single-line canonical preview with Get-Content -TotalCount 8 produced oversized truncated whole-line output","used_as_evidence":False,"correction":"host JSON parser with exact selected code/incoming metadata; no original BIN opened; no scope admission inferred"},{"initial_checker_exit":1,"failure":"FileNotFoundError for workspace/tsl9-reconstruction-analysis/runtime-linear-disassembly.json before any canonical read","classification":"checker path-root typo","correction":"WORK=W.parent points to apk-analysis; immutable SHA assertion unchanged"},{"checker_exit":1,"failure":"asserted two branch incoming RELA records but actual old handler has no such RELAs","classification":"checker assumed all local branches retain relocations","correction":"independently compare original and native resolved local-control bits and derive native incoming; retain separate zero-RELA observation without treating it as zero CFG edges"}],
       "new_payload_read":False,"compiler_or_native_producer_run":False,"target_execution_emulation_network_or_hardware":False}
    result["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"])
    write("evidence.json",result)
    print(json.dumps({"passed":True,"handler_rows":len(rows),"conditional_view_bytes":1572,"max_start_offset":1566,"setup_dominates_core":True,"native_direct_incoming":2,"target_ready":False}))

def guards(j):
    for rec in j["input_guards"]:
        b=Path(rec["path"]).read_bytes();x=b[:rec["bytes"]] if rec.get("prefix_only") else b
        assert len(x)==rec["bytes"] and sha(x)==rec["sha256"],rec["path"]
def seal():
    assert not(HERE/"final-audit.json").exists();e=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"));guards(e)
    members=[]
    for n in("README.md","proposal.json","audit.py","evidence.json"):
        b=(HERE/n).read_bytes();members.append({"path":n,"bytes":len(b),"sha256":sha(b)})
    write("final-audit.json",{"schema":"R80-independent-ble-index-seal","passed":True,"sealed":True,"findings":[],"target_ready":False,"phase":e["phase"],"actual_checker_exit":0,"non_build_files_including_this_receipt":5,"members":members,"input_guards":e["input_guards"],"stop_after_seal":True})
    verify()
def verify():
    j=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"));guards(j)
    for x in j["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    assert sorted(x.name for x in HERE.iterdir() if x.is_file())==["README.md","audit.py","evidence.json","final-audit.json","proposal.json"]
    b=(HERE/"final-audit.json").read_bytes();print(json.dumps({"passed":True,"files":5,"final_audit_bytes":len(b),"sha256":sha(b),"target_ready":False}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["check","seal","verify"]);a=p.parse_args()
    {"check":check,"seal":seal,"verify":verify}[a.action]()
