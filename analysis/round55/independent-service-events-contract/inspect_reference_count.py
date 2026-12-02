"""Read the already-produced ELF only after a metadata-count assertion failed."""
import json
from elf_service_events import HERE, parse, sha

out=[]
for mode in ("c","cpp"):
    paths=list((HERE/"build"/("platform-"+mode)).glob("linked-*.o"))
    assert len(paths)==1
    e=parse(paths[0])
    records=[{"symbol":r["symbol"]["name"],"type":r["type"],"addend":r["addend"],
              "target_section":r["symbol"]["section"],"target_value":r["symbol"]["value"]}
             for r in e["relocs"] if r["symbol"]["name"] in
             ("tsl9_runtime_unported_112be","tsl9_runtime_unported_196b0")]
    out.append({"mode":mode,"object":str(paths[0]),"sha256":sha(paths[0]),"records":records})
print(json.dumps(out))
