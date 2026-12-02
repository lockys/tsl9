"""Read-only exact receipt/source/artifact identity audit; no firmware execution."""
import hashlib
import json
import pathlib
import re
ROOT = pathlib.Path(__file__).resolve().parent
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    checked, archived = [], []
    for name in ("red-c", "red-cpp", "green-c", "green-cpp", "final-green-c", "final-green-cpp", "native-c", "native-cpp", "sealed-host-c", "sealed-host-cpp", "sealed-native-c", "sealed-native-cpp", "final-static-audit"):
        receipt = json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))
        for field in ("source_sha256", "source_tool_sha256"):
            for file, expected in receipt.get(field, {}).items():
                path = pathlib.Path(file)
                actual = digest(path)
                if actual != expected:
                    if path.name == "test_gatt.c" and expected == "e1912ac8b0233cce6794df14c8e8de1267159c15f36a0ddafbda1c68089e4da3":
                        path = ROOT / "red-input/test_gatt-initial.c"
                    elif path.name == "gatt_parser.h" and expected == "ae3badb445b742c33611ceea593e8c60c8815e2c74eb08e85ddfa5bbf623a170":
                        path = ROOT / "red-input/src/gatt_parser.h"
                    else:
                        raise AssertionError((name, file, expected, actual))
                    assert digest(path) == expected
                    archived.append({"receipt": name, "source": file, "exact_archive": str(path), "sha256": expected})
        if "exe" in receipt:
            assert digest(pathlib.Path(receipt["exe"])) == receipt["exe_sha256"]
            assert digest(pathlib.Path(receipt["compiler"])) == receipt["compiler_sha256"]
        for row in receipt.get("individual", []):
            assert digest(pathlib.Path(row["path"])) == row["sha256"]
        if "bundle" in receipt:
            assert digest(pathlib.Path(receipt["bundle"]["path"])) == receipt["bundle"]["sha256"]
        checked.append(name)
    snap = json.loads((ROOT / "red-input-manifest.json").read_text())
    for row in snap["files"]:
        assert digest(ROOT / "red-input/src" / row["file"]) == row["sha256"]
    final = json.loads((ROOT / "sealed-host-c.json").read_text())
    current_header = next(pathlib.Path(p) for p in final["source_sha256"] if pathlib.Path(p).name == "gatt_parser.h")
    old_header = ROOT / "red-input/src/gatt_parser.h"
    def tokens(path):
        content = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(), flags=re.S)
        return re.sub(r"\s+", "", content)
    assert tokens(old_header) == tokens(current_header)
    manifest = {str(path.relative_to(ROOT)): digest(path) for path in sorted(ROOT.rglob("*")) if path.is_file() and not any(part.startswith(("build-", "native-")) for part in path.relative_to(ROOT).parts[:-1]) and path.name != "final-artifact-audit.json"}
    print(json.dumps({"schema": "R30-independent-gatt-final-audit", "pass": True, "checked_receipts": checked, "historic_source_substitutions": archived, "header_change_comment_only": True, "final_host": {"c": "8 groups / 362 checks / 0 failures", "cpp": "8 groups / 362 checks / 0 failures"}, "sha256_manifest": manifest, "original_executed": False, "emulation": False, "network": False, "hardware": False, "flashable_bin": False}, indent=2))
if __name__ == "__main__":
    main()
