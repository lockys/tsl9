"""Independent raw/canonical comparison of parent's retained fresh four scopes."""
import hashlib
import json
import sys
from pathlib import Path
from capture_canonical import HERE,ROOT,CANON,sha

BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
PARENT=HERE.parent/"candidate-evidence.json"
SCOPES=((0x13156,0x13160),(0x13960,0x139ba),(0x13cac,0x13cc8),(0x13cc8,0x13d4a))


def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v


def main():
    old_native=HERE.parent.parent/"fifty-fifth-round/independent-service-events-contract"
    sys.path.insert(0,str(old_native))
    from elf_service_events import parse,body
    unit_receipt=old_native/"platform-c.json"
    native_j=json.loads(unit_receipt.read_text())
    native_path=Path(native_j["object"])
    origin=HERE.parent.parent/"thirty-ninth-round/native-specs.json"
    guards=[BIN,CANON,PARENT,HERE/"selected-canonical.json",HERE/"fresh-observation-notes.json",
            Path(__file__),unit_receipt,native_path,origin,old_native/"elf_service_events.py"]
    before={str(p):sha(p) for p in guards}
    assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    candidate=json.loads(PARENT.read_text());canonical=json.loads((HERE/"selected-canonical.json").read_text())
    assert [(f["start"],f["end"]) for f in candidate["functions"]]==list(SCOPES)
    rows=[];pairs=[];edges=[];conditional=[]
    for f,own,(lo,hi) in zip(candidate["functions"],canonical["functions"],SCOPES):
        assert f["r2_exit_code"]==0 and f["instructions"]==own["instructions"]
        ops=f["ops"]
        assert [(o["addr"],o["size"],o["bytes"],o["opcode"],o["type"]) for o in ops]==[
            (o["addr"],o["size"],o["bytes"],o["opcode"],o["type"]) for o in own["body"]]
        with BIN.open("rb") as source:source.seek(lo-0x8000);raw=source.read(hi-lo)
        assert raw==b"".join(bytes.fromhex(o["bytes"]) for o in ops)
        assert ops[0]["addr"]==lo and ops[-1]["addr"]+ops[-1]["size"]==hi
        for i,o in enumerate(ops):
            addr=o["addr"];w=int.from_bytes(bytes.fromhex(o["bytes"]),"little")
            if o["size"]==4 and w&127==0x17:
                low=ops[i+1];v=int.from_bytes(bytes.fromhex(low["bytes"]),"little")
                assert low["size"]==4 and v>>15&31==w>>7&31
                immediate=sx(v>>20,12) if v&127 in (3,19) else sx((v>>25<<5)|(v>>7&31),12)
                target=(addr+sx(w&0xfffff000,32)+immediate)&0xffffffff
                pairs.append({"function":hex(lo),"hi_site":hex(addr),"lo_site":hex(low["addr"]),
                              "original_target":hex(target),"lo_type":25 if v&127==35 else 24,
                              "target_contents_read":False})
            if o["size"]==4 and w&127==0x6f:
                delta=sx(((w>>31)<<20)|((w>>21&1023)<<1)|((w>>20&1)<<11)|((w>>12&255)<<12),21)
                assert (addr+delta)&0xffffffff==o["jump"]
                edges.append({"function":hex(lo),"site":hex(addr),"target":hex(o["jump"]),
                              "width":4,"rd":w>>7&31,"tail":w>>7&31==0})
            if o["type"]=="cjmp":
                assert lo<=o["jump"]<hi
                conditional.append({"site":hex(addr),"target":hex(o["jump"]),"opcode":o["opcode"]})
        rows.append({"start":hex(lo),"end_exclusive":hex(hi),"bytes":hi-lo,"instructions":len(ops),
                     "parent_retained_fresh_raw_and_own_canonical_match":True,
                     "raw_code_sha256":hashlib.sha256(raw).hexdigest()})
    assert sum(f["instructions"] for f in rows)==105 and sum(f["bytes"] for f in rows)==258
    assert len(pairs)==2 and all(p["original_target"]=="0x2000c790" for p in pairs)
    assert len(edges)==4 and [e["rd"] for e in edges]==[1,0,0,1]
    rom=[{"function":"0x13960","load_site":"0x13968","call_site":"0x1397c","slot":"0x40070","tail":False},
         {"function":"0x13960","load_site":"0x13982","call_site":"0x1398a","slot":"0x4004c","tail":False},
         {"function":"0x13960","load_site":"0x1399c","call_site":"0x139aa","slot":"0x40068","tail":True},
         {"function":"0x13cc8","load_site":"0x13d3c","call_site":"0x13d42","slot":"0x40068","tail":True}]
    e=parse(native_path)
    names=[n for n,q in e["symbols"].items() if n.endswith("_8cfa") and q["type"]==2 and q["section"]]
    assert len(names)==1
    name=names[0];q=e["symbols"][name]
    assert q["bytes"]==280 and q["bind"]==0 and q["visibility"]==0
    pair=next(p for f in json.loads(origin.read_text()) for p in f.get("pairs",[]) if p["symbol"]=="__tsl9_config_records")
    assert pair["original_target"]==0x2000c790 and pair["addend"]==0
    assert before=={str(p):sha(p) for p in guards}
    print(json.dumps({"schema":"r56-independent-retained-selected-proof-v1","pass":True,
                      "guards":before,"functions":rows,"instructions":105,"code_bytes":258,
                      "direct_edges":edges,"PC_pairs":pairs,"ROM_indirect_edges":rom,"conditional_edges":conditional,
                      "parent_fresh_producer":"fifty-sixth-round/candidate-evidence.json",
                      "own_fresh_producer_fully_retained":False,"own_observed_fresh_count_failure_disclosed":True,
                      "fresh_engine_restarted":False,"read_only_checker_engine_invocations":0,
                      "existing_config_origin":{"symbol":"__tsl9_config_records","numeric_target":"0x2000c790",
                                                "old_pair_site":"0x14a5e","numeric_origin_only":True},
                      "existing8CFA":{"symbol":name,"bytes":280,"binding":"LOCAL","type":"FUNC",
                                       "native_body_sha256":hashlib.sha256(body(e,name)).hexdigest(),
                                       "future_alias_requires":"strong GLOBAL/FUNC/HIDDEN, same section/value/size280, unchanged old body and relocations, no extra executable/data allocation"},
                      "expected_native_cohort_metadata":{"functions":4,"bytes":258,"instructions":105,
                                                         "direct_JAL_relocations":4,"HI20_LO12_pairs":2,
                                                         "total_relocations":8,"new_data_allocations":0,
                                                         "minimum_undefined_names":["__tsl9_config_records","new_hidden_alias_to_existing8CFA"]},
                      "new_table_or_data_payload_needed_for_caller_port":False,"new_physical_hardware_assumptions_needed":False,
                      "data_contents_read":False,"protected_body_read":False,"target_compiled":False,
                      "target_executed":False,"emulation":False,"network":False,"hardware":False},indent=2))


if __name__=="__main__":main()
