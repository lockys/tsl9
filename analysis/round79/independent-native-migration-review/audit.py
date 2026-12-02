"""Independent raw-bit RV32/RVC and ELF relocation audit; no tool/target run.

The original bytes are solely the retained admitted capture. Parent r2 labels,
instruction masks and expected relocation targets are not the decoding oracle.
No original carrier/canonical/ROM or unadmitted payload is opened.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
R=W/"seventy-ninth-round"
ROOT=R/"model-root/experiments/tsl9-lookup-domain-closure"
GUARDS={}


def sha(b):return hashlib.sha256(b).hexdigest()


def path(p):return Path(str(p).replace("\\\\","\\")).resolve()


def blob(p):
    p=path(p);b=p.read_bytes();GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b)}
    return b


def load(p):return json.loads(blob(p).decode("utf-8-sig"))


def write(n,j):(HERE/n).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def sealed(folder,name):
    j=load(folder/"final-audit.json");assert j["passed"] and j["sealed"]
    member=next(x for x in j["members"] if x["path"]==name)
    b=blob(folder/name);assert len(b)==member["bytes"] and sha(b)==member["sha256"]
    return json.loads(b.decode("utf-8-sig"))


def helpers():
    old=W/"seventy-eighth-round/independent-migration-review"
    j=load(old/"final-audit.json");m=next(x for x in j["members"] if x["path"]=="audit.py")
    assert sha(blob(old/"audit.py"))==m["sha256"]
    sp=importlib.util.spec_from_file_location("retained_R78_metadata_helpers",old/"audit.py")
    mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
    E=mod.elf_parser()
    GUARDS.update(mod.GUARDS)
    return mod,E


def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v


def decode(pc,v,size):
    """Control-relative fields only, decoded from ISA bit positions."""
    if size==4:
        op=v&127
        if op==0x6F:
            imm=((v>>31)&1)<<20|((v>>12)&255)<<12|((v>>20)&1)<<11|((v>>21)&1023)<<1
            return {"kind":"JAL","type":17,"mask":0xFFFFF000,"target":(pc+sx(imm,21))&0xFFFFFFFF,"rd":(v>>7)&31}
        if op==0x63:
            f=(v>>12)&7;assert f in(0,1,4,5,6,7)
            imm=((v>>31)&1)<<12|((v>>7)&1)<<11|((v>>25)&63)<<5|((v>>8)&15)<<1
            return {"kind":"BRANCH","type":16,"mask":0xFE000F80,"target":(pc+sx(imm,13))&0xFFFFFFFF,
                    "funct3":f,"rs1":(v>>15)&31,"rs2":(v>>20)&31}
    elif size==2 and v&3==1:
        f=(v>>13)&7
        if f in(1,5):
            imm=((v>>12)&1)<<11|((v>>11)&1)<<4|((v>>9)&3)<<8|((v>>8)&1)<<10|((v>>7)&1)<<6|((v>>6)&1)<<7|((v>>3)&7)<<1|((v>>2)&1)<<5
            return {"kind":"RVC_JUMP","type":45,"mask":0x1FFC,"target":(pc+sx(imm,12))&0xFFFFFFFF,"rd":1 if f==1 else 0}
        if f in(6,7):
            imm=((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5
            return {"kind":"RVC_BRANCH","type":44,"mask":0x1C7C,"target":(pc+sx(imm,9))&0xFFFFFFFF,
                    "funct3":f,"rs1":8+((v>>7)&7)}
    return None


def bit_fixtures():
    fixtures=[(0x0000006F,4,"JAL",0,0),(0x004000EF,4,"JAL",4,1),(0xFFDFF06F,4,"JAL",-4,0),
              (0x00000063,4,"BRANCH",0,None),(0x00000263,4,"BRANCH",4,None),(0xFE000EE3,4,"BRANCH",-4,None),
              (0xA001,2,"RVC_JUMP",0,0),(0x2001,2,"RVC_JUMP",0,1),(0xA009,2,"RVC_JUMP",2,0),(0xBFFD,2,"RVC_JUMP",-2,0),
              (0xC001,2,"RVC_BRANCH",0,None),(0xC009,2,"RVC_BRANCH",2,None),(0xDC7D,2,"RVC_BRANCH",-2,None)]
    for word,n,kind,delta,rd in fixtures:
        d=decode(0x1000,word,n);assert d and d["kind"]==kind and d["target"]==0x1000+delta
        if rd is not None:assert d["rd"]==rd
    assert sx(0xFF0,12)==-16 and sx(0xFFC,12)==-4
    sv=0xFEB52C23;assert sx(((sv>>25)<<5)|((sv>>7)&31),12)==-8
    # Mutation tests: a changed immediate changes target; changed rd/rs bits
    # are outside the independent mask and cannot be normalized away.
    assert decode(0x1000,0x004000EF^0x00200000,4)["target"]!=0x1004
    assert (0x004000EF&~0xFFFFF000)!=((0x004000EF^0x80)&~0xFFFFF000)
    assert (0xC009&~0x1C7C)!=((0xC009^0x80)&~0x1C7C)
    return {"passed":True,"manual_control_vectors":len(fixtures),"signed_I_S_vectors":3,"mutation_checks":3,
            "scope":"pure bit arithmetic; no instruction execution or compiler oracle"}


def symbol(e,name):
    matches=[s for s in e.symbols if s["name"]==name];assert len(matches)==1,(name,len(matches))
    return matches[0]


def source_guards(mapping):
    skipped=[]
    for p,digest in mapping.items():
        if path(p).suffix.lower() in(".bin",".hex"):
            skipped.append({"path":str(path(p)),"producer_recorded_sha256":digest,"independently_opened":False})
        else:assert sha(blob(p))==digest,p
    return skipped


def loadelf(E,p,size,digest):
    b=blob(p);assert len(b)==size and sha(b)==digest
    return E(p,size,digest)


def effective(r,bases,external=None):
    s=r["symbol"];idx=s["section_index"]
    assert idx!=65521,"New references cannot use absolute raw-PC stand-ins"
    if idx==0:
        assert external is not None and s["name"] in external,(s["name"],r["type"])
        return external[s["name"]]+r["addend"]
    assert idx in bases
    return bases[idx]+s["value"]+r["addend"]


def data_relocs(e,m):
    return {site:rs for site,rs in group_relocs(e,m).items() if all(e.bysection[r["section"]]["flags"]==2 for r in rs)}


def group_relocs(e,m):
    out={}
    for r in e.relocs:
        sec=e.bysection[r["section"]];assert sec["index"] in m
        out.setdefault(m[sec["index"]]+r["offset"],[]).append(r)
    return out


def logical(h,e,m,start,n):
    b=bytearray(h.mapped(e,m,start,n))
    for site,rs in data_relocs(e,m).items():
        if not start<=site<start+n:continue
        assert site+4<=start+n
        for r in rs:
            assert r["type"] in(1,35,39)
            target=effective(r,m);off=site-start;word=struct.unpack_from("<I",b,off)[0]
            result=target if r["type"]==1 else word+target if r["type"]==35 else word-target
            struct.pack_into("<I",b,off,result&0xFFFFFFFF)
    return bytes(b)


def independent_instruction_check(h,e,m,capture,external):
    expected={};masks={};details=[];rawrows={};counts=Counter()
    for region in capture["regions"]:
        allbytes=b"".join(bytes.fromhex(r["bytes"]) for r in region["rows"])
        assert len(allbytes)==region["bytes"] and sha(allbytes)==region["raw_sha256"]
        cursor=region["start"]
        for row in region["rows"]:
            assert row["addr"]==cursor and cursor not in rawrows
            b=bytes.fromhex(row["bytes"]);v=int.from_bytes(b,"little")
            width=2 if v&3!=3 else 4 if v&31!=31 else None
            assert width==row["size"]==len(b),"Unsupported or changed instruction width"
            rawrows[cursor]=(v,width);masks[cursor]=0;cursor+=width
        assert cursor==region["end_exclusive"]
    assert len(rawrows)==3323
    for pc,(v,width) in sorted(rawrows.items()):
        d=decode(pc,v,width)
        if d:
            assert pc not in expected
            expected[pc]=(d["type"],d["target"]);masks[pc]=d["mask"]
            details.append(dict(d,PC=pc));counts[d["kind"]]+=1
        if width==4 and v&127==0x17:
            hi_rd=(v>>7)&31;assert hi_rd and pc+4 in rawrows
            low,n=rawrows[pc+4];assert n==4 and (low>>15)&31==hi_rd
            op=low&127;f=(low>>12)&7
            if op in(0x03,0x13):
                assert(op==0x13 and f==0)or(op==0x03 and f in(0,1,2,4,5))
                immediate=sx(low>>20,12);ty=24;mask=0xFFF00000
                fields={"low_kind":"I","low_rd":(low>>7)&31,"low_funct3":f}
            else:
                assert op==0x23 and f in(0,1,2)
                immediate=sx(((low>>25)<<5)|((low>>7)&31),12);ty=25;mask=0xFE000F80
                fields={"low_kind":"S","low_rs2":(low>>20)&31,"low_funct3":f}
            target=(pc+(v&0xFFFFF000)+immediate)&0xFFFFFFFF
            assert pc not in expected and pc+4 not in expected
            expected[pc]=(23,target);expected[pc+4]=(ty,pc)
            masks[pc]=0xFFFFF000;masks[pc+4]=mask
            details.append(dict(PC=pc,kind="AUIPC_PAIR",hi_rd=hi_rd,low_rs1=(low>>15)&31,target=target,**fields));counts["AUIPC_PAIR"]+=1
    refs=group_relocs(e,m)
    assert len(expected)==1007
    code_refs={pc:rs for pc,rs in refs.items() if pc in rawrows}
    assert set(code_refs)==set(expected)
    for pc,(typ,target) in expected.items():
        rs=code_refs[pc];assert len(rs)==1 and rs[0]["type"]==typ,(hex(pc),typ)
        assert effective(rs[0],m,external)==target,(hex(pc),"decoded target mismatch")
        if typ in(16,17,44,45):
            s=rs[0]["symbol"];assert s["section_index"] and e.sections[s["section_index"]]["flags"]&4
    for pc,(word,width) in rawrows.items():
        actual=int.from_bytes(h.mapped(e,m,pc,width),"little")
        assert actual==(word&~masks[pc]),(hex(pc),"Non-immediate/register/opcode bits changed")
    assert counts==Counter({"JAL":264,"BRANCH":319,"RVC_JUMP":156,"RVC_BRANCH":66,"AUIPC_PAIR":101})
    return {"passed":True,"original_instructions":3323,"source_bytes":9868,"independently_decoded_counts":dict(counts),
            "code_relocations":1007,"all_register_opcode_width_bits_preserved":True,"all_LO_anchors_verified":True,
            "decoded_reference_details":details},expected,masks


def one_language(h,E,receipt,mode,capture,plan,cfg,oldlayout,external,oldartifact,oldcfg):
    p=load(receipt);assert p["schema"]=="R79-native-closure-producer"and p["mode"]==mode
    skipped=source_guards(p["sources"])
    assert sha(blob(p["objcopy"]))==p["objcopy_sha256"]
    baseline=load(p["baseline_receipt"]);assert sha(blob(p["baseline_receipt"]))==p["baseline_receipt_sha256"]
    skipped+=source_guards(baseline["source_sha256"])
    for tool in("compiler","linker"):assert sha(blob(baseline[tool]))==baseline[tool+"_sha256"]
    before=loadelf(E,baseline["object"],baseline["object_bytes"],baseline["object_sha256"])
    es={name:loadelf(E,x["path"],x["bytes"],x["sha256"]) for name,x in p["objects"].items()}
    after=es["memory"];patched=es["baseline_aliases"]
    bm=h.baseline_map(before,oldlayout);patchmap=h.baseline_map(patched,oldlayout)
    def sm(s):return tuple(s[k] for k in("name","value","size","bind","type","visibility","section"))
    names={x["name"] for x in plan["baseline_aliases"]};assert len(names)==16
    assert Counter(sm(s) for s in before.symbols)==Counter(sm(s) for s in patched.symbols if s["name"]not in names)
    assert h.relocation_rows(before,bm)==h.relocation_rows(patched,patchmap)
    aliasproof=[]
    for a in plan["baseline_aliases"]:
        s=symbol(patched,a["name"]);old=symbol(patched,a["source_symbol"])
        assert(s["type"],s["bind"],s["visibility"],s["size"])==(0,1,2,0)
        assert s["section_index"]not in(0,65521) and s["section"]==a["section"]
        assert old["bind"]==0 and old["type"]==2 and old["size"]==a["source_bytes"]
        assert old["section_index"]==s["section_index"] and old["value"]==s["value"]
        assert patchmap[s["section_index"]]+s["value"]==a["origin"]
        aliasproof.append({"name":a["name"],"original_PC":a["origin"],"original_LOCAL":a["source_symbol"],"NOTYPE_hidden_section_relative":True})
    for sec in h.allocated(before):assert before.section_bytes(sec["name"])==patched.section_bytes(sec["name"])
    am={}
    for g in cfg["output_groups"]:
        s=after.bysection[g["output_section"]]
        assert(s["size"],s["flags"],s["addr"],s["type"])==(g["bytes"],6 if g["kind"]=="code" else 2,0,1)
        am[s["index"]]=g["original_va"]
    rs=after.bysection[".tsl9_runtime_ram"];assert(rs["size"],rs["flags"],rs["type"])==(35152,3,8)
    am[rs["index"]]=0x20004000
    assert set(am)=={s["index"] for s in h.allocated(after)} and len(am)==675
    spans=sorted((am[s["index"]],am[s["index"]]+s["size"]) for s in h.allocated(after))
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    bits,expected,masks=independent_instruction_check(h,after,am,capture,external)
    # Parent plan agreement is checked only after independent bit decoding.
    pcplan={r["pc"]:r for r in plan["relocations"] if r["pc"] in expected}
    assert set(pcplan)==set(expected)
    for pc,(typ,target) in expected.items():assert(pcplan[pc]["type"],pcplan[pc]["original_target"])==(typ,target)
    p_masks={r["addr"]:r["relocated_mask"] for g in plan["regions"] for r in g["rows"]}
    assert masks==p_masks
    regions=[]
    code_pcs={r["addr"] for g in capture["regions"] for r in g["rows"]}
    for g in plan["regions"]:
        s=symbol(after,g["name"])
        assert(s["type"],s["bind"],s["visibility"],s["size"])==(2,1,2,g["bytes"])
        assert am[s["section_index"]]+s["value"]==g["start"]
        regions.append({"start":g["start"],"end":g["end_exclusive"],"bytes":g["bytes"]})
    assert len(regions)==23 and sum(g["bytes"] for g in regions)==9868
    entries=[]
    for ent in plan["entries"]:
        s=symbol(after,ent["name"]);region=symbol(after,ent["region"])
        assert(s["type"],s["bind"],s["visibility"],s["size"])==(2,1,2,ent["bytes"])
        assert s["section_index"]==region["section_index"] and s["value"]==region["value"]+ent["offset"]
        assert am[s["section_index"]]+s["value"]==ent["origin"] and ent["origin"]in code_pcs
        entries.append({"original_PC":ent["origin"],"symbol":ent["name"],"backing_region":ent["region"],"offset":ent["offset"]})
    assert len(entries)==41
    physical_spans=sorted((g["start"],g["end_exclusive"]) for g in capture["regions"])
    for graph in capture["entry_graphs"]:
        assert not graph["missing"]
        for span in graph["intervals"]:
            cursor=span["start"]
            assert cursor in code_pcs and cursor<span["end"]
            for lo,hi in physical_spans:
                if hi<=cursor:continue
                if lo>cursor:break
                cursor=min(hi,span["end"])
                if cursor==span["end"]:break
            assert cursor==span["end"],"Entry CFG interval lacks physical backing"
    assert len(after.functions())==771
    # R78 is the actual delivered previous artifact, including all37 RAM bindings.
    old=loadelf(E,oldartifact["path"],oldartifact["bytes"],oldartifact["sha256"])
    om={old.bysection[g["output_section"]]["index"]:g["original_va"] for g in oldcfg["output_groups"]}
    om[old.bysection[".tsl9_runtime_ram"]["index"]]=0x20004000
    for name,s in old.functions().items():
        t=symbol(after,name);assert all(s[k]==t[k] for k in("size","type","bind","visibility"))
        assert om[s["section_index"]]+s["value"]==am[t["section_index"]]+t["value"]
        assert old.symbol_bytes(s)==after.symbol_bytes(t)
    for s in old.symbols:
        if s["type"]!=1 or not s["section_index"] or not s["size"]:continue
        t=symbol(after,s["name"]);assert all(s[k]==t[k] for k in("size","type","bind","visibility"))
        origin=om[s["section_index"]]+s["value"]
        assert am[t["section_index"]]+t["value"]==origin
        if old.sections[s["section_index"]]["type"]==8:
            assert after.sections[t["section_index"]]["type"]==8
            continue # SHT_NOBITS has no retained file bytes to compare.
        assert logical(h,old,om,origin,s["size"])==logical(h,after,am,origin,t["size"])
    for sec in h.allocated(old):
        if sec["type"]==8:continue
        assert logical(h,old,om,om[sec["index"]],sec["size"])==logical(h,after,am,om[sec["index"]],sec["size"])
    allnewdata=[];tablerel=0
    rels=group_relocs(after,am)
    for table in capture["switch_tables"]:
        raw=b"".join(struct.pack("<i",c["signed_relative"]) for c in table["cases"])
        assert len(raw)==table["bytes"] and sha(raw)==table["raw_sha256"]
        assert logical(h,after,am,table["table_base"],table["bytes"])==raw
        for case in table["cases"]:
            site=table["table_base"]+4*case["index"]
            assert case["target"]==(table["table_base"]+case["signed_relative"])&0xFFFFFFFF
            rs2=rels[site];assert len(rs2)==2 and Counter(r["type"] for r in rs2)==Counter({35:1,39:1})
            assert effective(next(r for r in rs2 if r["type"]==35),am)==case["target"]
            assert effective(next(r for r in rs2 if r["type"]==39),am)==table["table_base"]
            tablerel+=2
        allnewdata.append({"table":table["table_base"],"bytes":table["bytes"],"resolved_sha256":sha(raw)})
    assert tablerel==48
    descs=load(W/"ninth-round/rom/contracts.json")["selected_callback_tables"]
    pointerrel=0;nulls=0
    for d in plan["descriptors"]:
        captured=next(x for x in descs if x["image"]=="runtime"and int(x["pointer_va"],16)==d["origin"])
        raw=bytes.fromhex(captured["raw_hex"]);assert len(raw)==12 and sha(raw)==captured["raw_sha256"]
        assert logical(h,after,am,d["origin"],12)==raw
        s=symbol(after,d["name"]);assert(s["type"],s["bind"],s["visibility"],s["size"])==(1,1,0,12)
        assert am[s["section_index"]]+s["value"]==d["origin"]
        for off in(0,4,8):
            target=struct.unpack_from("<I",raw,off)[0];at=d["origin"]+off
            if target:
                rr=rels[at];assert len(rr)==1 and rr[0]["type"]==1 and effective(rr[0],am)==target
                sym=rr[0]["symbol"];assert sym["type"]==2 and sym["section_index"]not in(0,65521)
                assert am[sym["section_index"]]+sym["value"]==target;pointerrel+=1
            else:
                assert at not in rels and h.mapped(after,am,at,4)==bytes(4);nulls+=1
    assert pointerrel==8 and nulls==4
    const=capture["new_opaque_view"]
    assert const["start"]==0x19A6C and const["bytes"]==12
    assert sha(logical(h,after,am,const["start"],12))==const["raw_sha256"]
    assert not any(const["start"]<=pc<const["end_exclusive"] for pc in rels)
    nr=h.relocation_rows(after,am)
    oldbind={d["name"]:d["origin"] for d in plan["descriptors"]}
    oldnorm=h.relocation_rows(old,om,oldbind)
    newrows=[]
    for pc,(typ,target) in expected.items():newrows.append((pc,typ,("D",target)))
    # The only true external targets in new AUIPC operands keep the same UND
    # symbol/addend instead of being fabricated absolute providers.
    for i,(pc,typ,target) in enumerate(newrows):
        rr=rels[pc][0]
        if rr["symbol"]["section_index"]==0:newrows[i]=(pc,typ,("U",rr["symbol"]["name"],rr["addend"]))
    for table in capture["switch_tables"]:
        for case in table["cases"]:
            at=table["table_base"]+4*case["index"]
            newrows.extend([(at,35,("D",case["target"])),(at,39,("D",table["table_base"]))])
    for d in plan["descriptors"]:
        raw=bytes.fromhex(next(x for x in descs if x["image"]=="runtime" and int(x["pointer_va"],16)==d["origin"])["raw_hex"])
        for off in(0,4,8):
            target=struct.unpack_from("<I",raw,off)[0]
            if target:newrows.append((d["origin"]+off,1,("D",target)))
    assert len(newrows)==1063 and sorted(oldnorm+newrows)==nr
    assert len(nr)==5654
    remaining=after.undefined();assert remaining==["__tsl9_ble_event_ro_1a2d0","__tsl9_opaque_address_19d10","__tsl9_rom_entry","__tsl9_stack_top"]
    diag=blob(p["strict_log"]);assert sha(diag)==p["strict_log_sha256"] and p["strict_exit"]!=0
    assert sorted(set(re.findall(r"undefined symbol: ([^\r\n]+)",diag.decode("utf-8-sig"))))==remaining
    assert sum(s["size"] for s in h.allocated(after) if s["flags"]==2)==4633
    init=cfg["memory"]["initializer"]
    assert sha(logical(h,after,am,init["origin"],136))==init["sha256"]
    assert sum(a<=init["origin"] and init["origin"]+136<=b for a,b in spans)==1
    for a in cfg["memory"]["aliases"]:
        s=symbol(after,a["name"]);assert(s["type"],s["size"],s["bind"],s["visibility"])==(a["type"],a["bytes"],1,0)
        assert am[s["section_index"]]+s["value"]==a["origin"]
    # Old source preimages, without assuming full-prefix preservation after the
    # deliberate semantic-table replacement.
    pre=R/"prior-product/experiments/tsl9-lookup-domain-closure/src/target_lookup_domain_closure.c"
    oldbytes=blob(pre);reference=blob(W/"seventy-eighth-round/model-root/experiments/tsl9-lookup-domain-closure/src/target_lookup_domain_closure.c")
    assert oldbytes==reference
    parts=next(g["parts"] for g in cfg["coalesced_groups"] if g["start"]==0x1A18C)
    sub=[x for x in parts if 0x1A1DF<=x["start"]<0x1A240]
    assert[(x["start"],x["bytes"]) for x in sub]==[(0x1A1DF,1),(0x1A1E0,68),(0x1A224,28)]
    oldview=symbol(after,"tsl9_r78_fragment_1a1df");assert oldview["type"]==1 and oldview["size"]==97 and oldview["bind"]==0
    return {"passed":True,"mode":mode,"objects":p["objects"],"instruction_bit_audit":bits,
            "aliases":aliasproof,"old_707_functions_and_all_old_relocation_meanings_preserved":True,
            "old_4591_relocations_plus_independent_1063_new":True,"total_relocations":5654,
            "new_regions":regions,"new_entry_backings":entries,"physical_shared_tails_allocated_once":True,
            "semantic_tables":allnewdata,"ADD32_SUB32_count":48,"callback_R32_count":8,"original_null_words":4,
            "readonly_bytes":4633,"allocated_sections":675,"initializer_unique_bytes":136,
            "old_source_preimage_bytes":len(oldbytes),"old_source_preimage_sha256":sha(oldbytes),
            "semantic_parts_1_plus68_plus28":True,"old97_OBJECT_view_kept":True,
            "remaining_UND":remaining,"strict_exit":p["strict_exit"],"strict_fatal":4,
            "conditional12B_view_only":True,"excluded_binary_source_guards":skipped,"target_ready":False}


def review(c,cpp):
    assert not(HERE/"final-audit.json").exists()
    h,E=helpers();capture=load(R/"native-code-capture.json");plan=load(ROOT/"layout/callback-native-plan.json");cfg=load(ROOT/"layout/closure.json")
    assert capture["passed"] and sha(blob(R/"native-code-capture.json"))==plan["capture_sha256"]==cfg["callback_capture_sha256"]
    assert capture["code_bytes"]==9868 and capture["original_instructions"]==3323 and capture["new_code_entries"]==41
    oldlayout=load(ROOT/"../tsl9-contract-model/layout/known-runtime-layout.json")
    assert sha(blob(ROOT/"../tsl9-contract-model/layout/known-runtime-layout.json"))==cfg["baseline_layout_sha256"]
    oldproof=sealed(W/"seventy-eighth-round/independent-migration-review","evidence.json")
    oldartifact=oldproof["languages"]["c"]["objects"]["memory"]
    oldcfg=load(W/"seventy-eighth-round/model-root/experiments/tsl9-lookup-domain-closure/layout/closure.json")
    origins=sealed(W/"seventy-sixth-round/independent-data-extent-contract","contract.json")
    external={r["name"]:r["original_point"] for r in origins["records"] if r["name"] in("__tsl9_ble_event_ro_1a2d0","__tsl9_opaque_address_19d10")}
    assert len(external)==2
    result={"schema":"R79-independent-native-instruction-bit-review","passed":True,"findings":[],"target_ready":False,
            "phase":"final staged C/C++ only; no destination or physical execution proof",
            "checker_corrections":[{"initial_exit":1,"failure":"logical -> retained R78 mapped asserted section type != SHT_NOBITS during old OBJECT comparison","classification":"host checker assumption; C bit/RELA/alias stage already passed","correction":"NOBITS OBJECTs retain same address, size, type, binding and visibility; require NOBITS section on both sides and never fabricate or compare file bytes","native_sources_or_producers_changed":False}],
            "decoder_fixtures":bit_fixtures(),"languages":{},
            "limits":{"new_original_BIN_canonical_ROM_or_unadmitted_data_opened":False,
                      "parent_masks_or_r2_opcodes_used_as_oracle":False,"producer_or_compiler_rerun":False,
                      "target_executed_or_emulated":False,"network":False,"hardware":False,
                      "physical_ABI_IRQ_stack_ROM_or_OTA_proved":False}}
    for mode,receipt in(("c",c),("cpp",cpp)):
        result["languages"][mode]=one_language(h,E,receipt,mode,capture,plan,cfg,oldlayout,external,oldartifact,oldcfg)
    for obj in("callbacks","tables","platform","memory","baseline_aliases","lookup","ram"):
        assert result["languages"]["c"]["objects"][obj]["sha256"]==result["languages"]["cpp"]["objects"][obj]["sha256"]
    result["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"])
    write("evidence.json",result)
    print(json.dumps({"passed":True,"languages":2,"instructions_each":3323,"independent_code_RELA_each":1007,"new_data_RELA_each":56,"all_RELA_each":5654,"strict_fatal_each":4,"target_ready":False}))


def verify_guards(j):
    for x in j["input_guards"]:
        b=Path(x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"],x["path"]


def seal():
    assert not(HERE/"final-audit.json").exists()
    e=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"));assert e["passed"];verify_guards(e)
    members=[]
    for n in("README.md","audit.py","evidence.json"):
        b=(HERE/n).read_bytes();members.append({"path":n,"bytes":len(b),"sha256":sha(b)})
    write("final-audit.json",{"schema":"R79-independent-native-migration-review-seal","passed":True,"sealed":True,"findings":[],
                              "phase":e["phase"],"members":members,"input_guards":e["input_guards"],"non_build_files_including_this_receipt":4,
                              "target_ready":False,"actual_checker_exit":0,"stop_after_seal":True})
    verify()


def verify():
    j=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"));verify_guards(j)
    for x in j["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    assert sorted(p.name for p in HERE.iterdir() if p.is_file())==["README.md","audit.py","evidence.json","final-audit.json"]
    b=(HERE/"final-audit.json").read_bytes();print(json.dumps({"passed":True,"files":4,"final_audit_bytes":len(b),"final_audit_sha256":sha(b),"target_ready":False}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--review",action="store_true");p.add_argument("--seal",action="store_true");p.add_argument("--verify",action="store_true");p.add_argument("--c-receipt");p.add_argument("--cpp-receipt");a=p.parse_args();assert sum((a.review,a.seal,a.verify))==1
    if a.review:
        assert a.c_receipt and a.cpp_receipt;review(a.c_receipt,a.cpp_receipt)
    elif a.seal:seal()
    else:verify()
