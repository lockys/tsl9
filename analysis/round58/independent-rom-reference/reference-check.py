"""Bounded offline inventory and public-reference extraction; no target reads."""
import argparse
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/fifty-eighth-round/independent-rom-reference")
HARDWARE = Path("apk-analysis/tsl9-function-hardware/hardware")
ROM = Path("apk-analysis/tsl9-function-hardware/ninth-round/rom")


def digest(p):
    b = p.read_bytes()
    return {"path": p.as_posix(), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def get_json(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    assert output.parent == OWN, "output must stay in the owned directory"
    command = ["rg", "--files", "--hidden", "--no-ignore", "-g", "!.git/**",
               "-g", "!node_modules/**", "-g", "!**/node_modules/**",
               "-g", "!.agents/**", "-g", "!.codex/**", "-g", "!**/__pycache__/**"]
    proc = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8")
    names = sorted(p.replace("\\", "/") for p in proc.stdout.splitlines())
    suffixes = (".a", ".ld", ".lds", ".s", ".elf")
    native_names = [p for p in names if p.lower().endswith(suffixes)]
    # Retain filename metadata, never bytes from an archive, ELF, target or table.
    raw_public = [p for p in native_names if "/hardware/" in p or "/official/" in p]
    sdk_name_candidates = [p for p in names if any(t in Path(p).name.lower()
                           for t in ("wch", "ch32", "startup", "linker", "sdk"))]
    archives = [p for p in names if p.lower().endswith((".a", ".zip", ".7z", ".tar.gz"))]
    public_candidates = [p for p in sdk_name_candidates if "/model-root/" not in p
                         and "/exports/" not in "/" + p and "/native/" not in p
                         and "/build/" not in p]
    header = HARDWARE / "wchble_rom.h"
    # The existing public header contains non-UTF8 comments. Latin-1 is a byte
    # preserving view; every retained ABI line below is required to be ASCII.
    header_lines = header.read_bytes().decode("latin-1").splitlines()
    header_ranges = [(2710, 2738), (2914, 2922), (3068, 3100)]
    header_extract = [{"line": n, "text": header_lines[n - 1]}
                      for lo, hi in header_ranges for n in range(lo, hi + 1)]
    for row in header_extract:
        row["text"].encode("ascii")
    examples_path = ROM / "official-examples.json"
    examples = get_json(examples_path)
    fragments = []
    for source in examples["sources"]:
        url = source["url"]
        rows = source["numbered_lines"]
        if url.endswith("/MCU.c"):
            selected = [r for r in rows if 75 <= r["line"] <= 131 or 147 <= r["line"] <= 160]
        elif url.endswith("/ble_task_scheduler.S"):
            selected = rows
        elif "/Startup/" in url:
            selected = [r for r in rows if 235 <= r["line"] <= 290]
        else:
            selected = rows  # retained Link.ld is only lines 1..35
        fragments.append({"url": url, "revision": source["revision"],
                          "declared_original_bytes": source["bytes"],
                          "declared_original_raw_sha256": source["raw_sha256"],
                          "retained_line_count": len(rows),
                          "retained_line_min": min(r["line"] for r in rows),
                          "retained_line_max": max(r["line"] for r in rows),
                          "selected_lines": selected,
                          "selected_rows_sha256": hashlib.sha256(json.dumps(selected, ensure_ascii=False,
                              sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                          "lle_name_hits_in_retained_lines": [r for r in rows
                              if "g_LLE_IRQLibHandlerLocation" in r["text"]]})
    official_header = get_json(ROM / "official-header.json")
    official_hex = get_json(ROM / "official-hex.json")
    reference_paths = [header, examples_path, ROM / "official-metadata.json",
                       ROM / "official-header.json", ROM / "official-hex.json",
                       HARDWARE / "official-source-manifest.json"]
    # Whole-file hashes of public-reference containers are not hashes of any opaque target data.
    result = {"kind": "bounded-existing-public-reference-check", "network": False,
              "original_target_reads": False, "target_execution_or_compilation": False,
              "inventory": {"command": command, "total_filename_count": len(names),
                  "suffix_counts": dict(Counter(Path(p).suffix.lower() for p in native_names)),
                  "raw_public_native_candidates": raw_public,
                  "public_named_candidates": public_candidates, "archive_filenames_only": archives,
                  "limits": "Filename inventory does not inspect archive members. Native generated outputs are not public SDK libraries."},
              "inputs": [digest(p) for p in reference_paths],
              "local_header": {"identity": digest(header), "ranges_inclusive": header_ranges,
                               "selected_lines": header_extract},
              "official_examples": {"container": digest(examples_path), "sources": fragments,
                  "identity_limit": "Declared original raw hashes come from earlier retrieval metadata; selected numbered lines do not recreate full original bytes."},
              "v130_header_metadata_only": {k: official_header[k] for k in ("source", "basis", "limits") if k in official_header},
              "v130_config_reference": [s for s in official_header["structures"] if s["name"] == "bleConfig_t"],
              "v130_config_callback_types": [r for r in official_header["callback_typedefs"] if any(
                  name in str(r) for name in ("pfnSrandCB", "pfnIdleCB", "pfnTempSampleCB",
                  "pfnLSICalibrationCB", "pfnLibStatusErrorCB", "pfnFlashReadCB", "pfnFlashWriteCB"))],
              "lle_declaration_search": {"local_v140_header_name_hits": [n for n, text in enumerate(header_lines, 1)
                  if "g_LLE_IRQLibHandlerLocation" in text],
                  "limit": "Name absence is bounded to this public header and the retained example rows. The assembly extern is untyped; RHS cast is not a global declaration."},
              "v130_hex_metadata_only": {k: official_hex[k] for k in ("source", "binding_limit") if k in official_hex},
              "scope_limits": ["No HEX records, ROM table entries or initialized data extracted.",
                  "No standalone SDK archive contents read, no new original body read.",
                  "Public SDK declaration is not physical hardware or resident ROM identity evidence."]}
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": output.as_posix(), "identity": digest(output),
                      "filenames": len(names), "native_suffix_counts": result["inventory"]["suffix_counts"],
                      "raw_public_native_candidates": raw_public,
                      "reference_containers": len(reference_paths), "source_fragments": len(fragments)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
