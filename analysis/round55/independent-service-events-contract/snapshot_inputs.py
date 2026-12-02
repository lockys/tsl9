"""Exact read-only producer snapshots into this worker's own directory."""
import json
import re
import shutil
from pathlib import Path
from elf_service_events import HERE, sha


def main():
    stage = HERE.parent
    model = stage / "model-root/experiments/tsl9-contract-model"
    platform = model / "verify-image-platform-native.ps1"
    text = platform.read_text(encoding="utf-8-sig")
    paths = sorted(set(re.findall(r"'((?:src/)[^']+\.(?:c|h))'", text)))
    assert len([p for p in paths if p.endswith(".c")]) == 25
    guards = []

    def copy(source, dest):
        before = sha(source)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copyfile(source, dest)
        assert sha(dest) == before == sha(source)
        guards.append({"source": str(source), "snapshot": str(dest),
                       "bytes": source.stat().st_size, "sha256": before})

    for name in paths + ["verify-image-platform-native.ps1", "verify-target-ble-service-events-native.ps1",
                         "verify-target-ble-services-native.ps1"]:
        copy(model/name, HERE/"green-input"/name)
    for name in ("src/target_ble_service_events.c", "src/target_ble_service_events.h",
                 "verify-target-ble-service-events-native.ps1"):
        copy(stage/"native-red-input"/name, HERE/"red-input"/name)
    for name in ("src/target_ble_services.c", "verify-target-ble-services-native.ps1"):
        copy(stage/"native-alias-red-input"/name, HERE/"alias-red-input"/name)
    copy(model/"src/target_ble_services.h", HERE/"alias-red-input/src/target_ble_services.h")
    names = [f"{kind}-{lang}.json" for kind in ("native-red", "native-green", "alias-red", "alias-green", "platform-stage")
             for lang in ("c", "cpp")]
    names += ["plan.md", "native-specs.json", "candidate-evidence.json", "source-baseline.json",
              "producer-corrections.json", "platform-profile-correction.json", "product-publish-receipt.json",
              "destination-verification.json", "destination-readonly-audit.json", "staged-readonly-audit.json"]
    for name in names:
        copy(stage/name, HERE/"parent-receipts"/name)
    # Capture original compiled objects as unmodified producer evidence, not execution.
    artifacts = []
    for name in [n for n in names if n.startswith(("native-red-", "native-green-", "alias-red-", "alias-green-", "platform-stage-")) and n.endswith(".json")]:
        value = json.loads((stage/name).read_text())
        for record in [{"object": value["object"], "object_sha256": value["object_sha256"]}] + value["components"]:
            source = Path(record["object"])
            assert sha(source) == record["object_sha256"]
            dest = HERE/"producer-artifacts"/source.name
            copy(source, dest)
            if str(dest) not in artifacts:
                artifacts.append(str(dest))
    print(json.dumps({"schema": "r55-independent-input-snapshot-v1", "pass": True,
                      "tool_sha256": sha(Path(__file__)), "source_files": guards,
                      "platform_source_units": 25, "producer_artifacts": artifacts,
                      "copies_only_no_authored_source_mutation": True,
                      "phase": "after-product-copy-before-analysis-copy",
                      "compiled": False, "target_executed": False, "network": False}, indent=2))


if __name__ == "__main__":
    main()
