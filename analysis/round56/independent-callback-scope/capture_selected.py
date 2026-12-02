"""Add only the parent's two newly admitted code-only helper ranges."""
import json
from pathlib import Path
import capture_canonical as capture

INITIAL=((0x13156,0x13160),(0x13cc8,0x13d4a))
NEW=((0x13960,0x139ba),(0x13cac,0x13cc8))


def main():
    before=capture.sha(capture.CANON)
    capture.RANGES=NEW
    added=capture.bounded()
    old=json.loads((capture.HERE/"canonical-candidates.json").read_text())
    allops={o["addr"]:o for r in old["ranges"] for o in r["body"]}
    allops.update(added)
    funcs=[]
    for lo,hi in sorted(INITIAL+NEW):
        ops=[allops[a] for a in sorted(allops) if lo<=a<hi]
        assert ops[0]["addr"]==lo and ops[-1]["addr"]+ops[-1]["size"]==hi
        assert sum(o["size"] for o in ops)==hi-lo
        funcs.append({"start":hex(lo),"end_exclusive":hex(hi),"bytes":hi-lo,
                      "instructions":len(ops),"body":ops})
    assert before==capture.sha(capture.CANON)
    print(json.dumps({"schema":"r56-independent-selected-canonical-v1","pass":True,
                      "canonical_sha256":before,"tool_sha256":capture.sha(Path(__file__)),
                      "functions":funcs,"code_bytes":sum(f["bytes"] for f in funcs),
                      "instructions":sum(f["instructions"] for f in funcs),
                      "initial_broad_windows_preserved_separately":True,
                      "unselected_bodies_not_fresh_read":True,"data_contents_read":False,
                      "target_compiled":False,"target_executed":False,"network":False,"hardware":False},separators=(",",":")))


if __name__=="__main__":main()
