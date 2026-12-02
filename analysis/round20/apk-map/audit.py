"""R20: read-only, bounded source-text and disassembly audit; never execute inputs.

emit prints whitelisted excerpts only. verify compares the saved evidence with a
fresh extraction, including focused read-only r2 decodes. No network, target
execution, emulation, hardware, original-file writes or secret-bearing dumps.
All persistent artifacts are authored with native apply_patch.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
R2 = Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
RUNTIME = "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANONICAL = "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
PINS = {
    RUNTIME: "32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc",
    CANONICAL: "82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8",
    "apk-analysis/miniapp/chunk_14.appservice.js": "586d9c01741282f0720dd264210230524688a1c2b5a59a00b7d30c8113bf0d9d",
    "apk-analysis/miniapp/chunk_3.appservice.js": "127f19af2b8251f2aea11331dc528ad8de9b9fd00103116a1260b8a463bb4997",
    "experiments/tsl9-contract-model/src/general_ble.c": "d28de43706c43f5fdc9832858f983b490e3c2e280395f97813fecbc2282cba90",
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def file_identity(rel):
    b = (ROOT / rel).read_bytes()
    if rel in PINS:
        assert sha(b) == PINS[rel], (rel, "pin mismatch")
    return {"path": rel, "size_bytes": len(b), "sha256": sha(b)}

def excerpt(label, rel, begin, end=None):
    b = (ROOT / rel).read_bytes()
    text = b.decode("utf-8")
    assert text.count(begin) == 1, (label, "begin not unique")
    p = text.index(begin)
    q = p + len(begin) if end is None else text.index(end, p + len(begin))
    selected = text[p:q]
    assert len(selected) <= 1700, (label, "unexpected expansion")
    # The selected sources contain no literal IDs or credential values.
    assert not re.search(r"(?i)(?:https?://|[A-Za-z0-9+/]{80,})", selected), label
    return {
        "label": label, "file": rel, "file_sha256": sha(b),
        "start_utf8_byte": len(text[:p].encode("utf-8")),
        "end_utf8_byte_exclusive": len(text[:q].encode("utf-8")),
        "start_utf16_codeunit": len(text[:p].encode("utf-16-le")) // 2,
        "end_utf16_codeunit_exclusive": len(text[:q].encode("utf-16-le")) // 2,
        "text_sha256": sha(selected.encode("utf-8")), "text": selected,
    }

def selected_sources():
    idx = "apk-analysis/miniapp/chunk_2.appservice.js"
    view = "apk-analysis/miniapp/chunk_2.webview.js"
    config = "apk-analysis/miniapp/chunk_3.appservice.js"
    model = "experiments/tsl9-contract-model/src/general_ble.c"
    specs = [
        ("update-hardware-labels-and-A1", "apk-analysis/miniapp/chunk_14.appservice.js", "update:function(i){", 't.modal("确定要升级模块的'),
        ("index-A1-switch-handler", idx, "enter:function(e){a.tx(161,new Uint8Array([e.detail.value?1:0]))}"),
        ("index-A6-recovery-handler", idx, "setApAutoState:function(e){a.tx(166,new Uint8Array([e.detail.value?1:0]))}"),
        ("receive-shared-A0-A1-A3-header", idx, "rxCallback:function(a,i){var s=e.index.that;switch(a){case 160:case 161:case 163:var r=18;", "if(s.setData"),
        ("receive-hardware-source-preference", idx, "s.setData({hw_ver:t.deviceinfo.hw_ver>0?t.deviceinfo.hw_ver:i[0]})"),
        ("receive-hardware-3-5-6-7-8-19", idx, "case 3:case 5:case 6:case 7:case 8:case 19:s.data.esp=i[3]", ";break;case 4:case 10:"),
        ("receive-hardware-4-10", idx, "case 4:case 10:s.data.on=i[r++]", ";break;case 9:"),
        ("view-hardware-group-gate", view, "Z([[2,'||'],[[2,'||'],[[2,'||'],[[2,'||'],[[2,'||'],[[2,'=='],[[7],[3,'hw_ver']],[1,3]]", "\nZ([3,'topcss'])"),
        ("view-vehicle-AP-label-and-bit", view, "Z(z[9])\nZ([3,'车辆AP状态'])", "\nZ(z[7])\nZ(z[9])\nZ([3,'AP辅助状态'])"),
        ("view-AP-helper-label-handler-and-bit", view, "Z(z[9])\nZ([3,'AP辅助状态'])", "\nZ(z[42])"),
        ("view-AP-helper-render-binding", view, "var tE4=_n('view')", "\nvar oP3=_v()"),
        ("view-recovery-label-handler-and-bit", view, "Z(z[9])\nZ([3,'AP恢复状态'])", "\nZ(z[7])\nZ(z[9])\nZ([3,'电池预热'])"),
        ("view-SIM-label", view, "Z(z[9])\nZ([3,'SIM卡开关'])", "\nZ(z[7])\nZ(z[9])\nZ([3,'SIM卡电源'])"),
        ("config-enable-save-label-and-hardware", config, '{id:"enable_save",name:"是否保存状态",hw_ver:[3,5],index:0,data:[{val:0,name:"不保存(默认)"},{val:1,name:"保存"}]}'),
        ("config-enable-save-serialization", config, 'case"enable_save":i[30]|=1&a.data[a.index].val,6!=this.data.hw_ver&&7!=this.data.hw_ver&&8!=this.data.hw_ver&&19!=this.data.hw_ver||(i[30]=0);break;'),
        ("config-enable-save-parse", config, 'case"enable_save":l=i[m+6]>>>0&1;break;'),
        ("config-payload-base", config, "var l,r=s.slice(),m=24,v=76==r.length?59:0;"),
        ("function-list-data-loader", "apk-analysis/miniapp/appservice.app.js", "getFunListJs:function(t){", ",storage:function"),
        ("hardware-metadata-from-getinfo-result", "apk-analysis/miniapp/appservice.app.js", "this.deviceinfo.hw_ver=Number(e.hw_ver),this.deviceinfo.name=e.name"),
        ("current-model-A1-boundary", model, "case 161:if(payload(m,0,&v,0x14704))native(m,0x17048,0x1470e,v!=0,1,0,0,2,NULL);break;"),
        ("current-model-native-boundary", model, "static int native(gb_model *m", "\nstatic int need_result"),
    ]
    return [excerpt(*spec) for spec in specs]

def bounded_searches():
    root = ROOT / "apk-analysis/miniapp"
    files = sorted(root.glob("*.js"))
    queries = ["TSL9", "remoteFunctionList", "免打扰", "getFunListJs:function", "fun=funlist.js"]
    records = []
    for query in queries:
        hits = []
        for p in files:
            text = p.read_bytes().decode("utf-8")
            positions = [m.start() for m in re.finditer(re.escape(query), text)]
            if positions:
                hits.append({"file": p.relative_to(ROOT).as_posix(), "count": len(positions)})
        records.append({"literal_query": query, "total": sum(x["count"] for x in hits), "files": hits})
    src = ROOT / "experiments/tsl9-contract-model/src"
    cfiles = sorted(p for p in src.iterdir() if p.suffix in (".c", ".h"))
    model_hits = []
    for p in cfiles:
        count = len(re.findall(r"0x17048\b", p.read_bytes().decode("utf-8"), re.I))
        if count:
            model_hits.append({"file": p.relative_to(ROOT).as_posix(), "count": count})
    return {
        "miniapp_scope": {"root": "apk-analysis/miniapp", "glob": "*.js", "recursive": False, "files_examined": len(files), "queries": records},
        "model_scope": {"root": "experiments/tsl9-contract-model/src", "glob": "*.c and *.h", "recursive": False, "files_examined": len(cfiles), "regex_query": "0x17048\\b (case insensitive)", "hits": model_hits},
        "limit": "No identifier literal or native-helper implementation found outside these exact scopes is asserted. Zero TSL9/remoteFunctionList hits does not establish absence of server-provided labels or variant firmware.",
    }

def native_spans():
    blob = (ROOT / RUNTIME).read_bytes()
    listing = json.loads((ROOT / CANONICAL).read_bytes())
    by_addr = {x["addr"]: x for x in listing}
    spans = [("enable-getter", 0x843a, 0x8440),
             ("A1-caller-only", 0x14704, 0x14716),
             ("A0-stack-buffer-setup", 0x1318a, 0x1319c),
             ("A0-enable-byte-and-next-bit", 0x132be, 0x132d6),
             ("A0-payload-pointer-command-size", 0x133ac, 0x133c0)]
    result = []
    for label, lo, hi in spans:
        prior = [x for x in listing if lo <= x["addr"] < hi]
        cmd = [str(R2), "-N", "-a", "riscv", "-b", "32", "-m", "0x8000", "-q", "-c", f"e scr.color=false;pdj {len(prior)} @ {hex(lo)};q", str(ROOT / RUNTIME)]
        run = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8")
        fresh = json.loads(run.stdout)
        rows = []
        assert len(fresh) == len(prior)
        for x in fresh:
            addr = x.get("addr", x.get("offset"))
            old = by_addr[addr]
            assert x["bytes"] == old["bytes"] and x["opcode"] == old["opcode"], label
            raw = bytes.fromhex(x["bytes"])
            assert blob[addr - 0x8000:addr - 0x8000 + len(raw)] == raw, label
            rows.append({"va": hex(addr), "file_offset": addr - 0x8000, "size": x["size"], "bytes": x["bytes"], "opcode": x["opcode"]})
        result.append({"label": label, "scope": "selected caller/body excerpt, not full function unless enable-getter", "start_va": hex(lo), "end_va_exclusive": hex(hi), "start_file_offset": lo - 0x8000, "end_file_offset_exclusive": hi - 0x8000, "bytes_sha256": sha(blob[lo - 0x8000:hi - 0x8000]), "fresh_r2_matched": True, "instruction_count": len(rows), "instructions": rows})
    return result

def evidence():
    sources = selected_sources()
    identities = sorted(set([RUNTIME, CANONICAL] + [x["file"] for x in sources]))
    return {"round": 20, "scope": "APK labels/state/config mapping to fixed runtime, local static only", "network": False, "original_executed": False, "emulation": False, "hardware": False, "source_modified": False, "identities": [file_identity(p) for p in identities], "source_excerpts": sources, "native_spans": native_spans(), "bounded_searches": bounded_searches()}

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    current = evidence()
    if mode == "emit":
        print(json.dumps(current, ensure_ascii=False, indent=2))
    elif mode == "verify":
        saved = json.loads((HERE / "evidence.json").read_bytes())
        assert current == saved, "evidence differs from fresh bounded extraction"
        checks = {"file_identities": len(current["identities"]), "source_excerpts": len(current["source_excerpts"]), "native_spans": len(current["native_spans"]), "native_instructions": sum(x["instruction_count"] for x in current["native_spans"]), "bounded_search_queries": len(current["bounded_searches"]["miniapp_scope"]["queries"]) + 1}
        print(json.dumps({"pass": True, "checks": checks, "evidence_sha256": sha((HERE / "evidence.json").read_bytes()), "original_executed": False, "network": False, "hardware": False, "source_modified": False}, indent=2))
    else:
        raise SystemExit("usage: audit.py [emit|verify]")

if __name__ == "__main__":
    main()
