"""Offline check: linear.asm covers every byte of the v4.1.60 BIN exactly once and bytes match."""
import hashlib, json, re, sys, pathlib, collections
root = pathlib.Path(__file__).resolve().parents[2]
bin_p = root/"firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
data = bin_p.read_bytes(); BASE = 0x8000
assert len(data) == 76800
assert hashlib.sha256(data).hexdigest() == "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"
pat = re.compile(r"^\s*(?:[.:|`=<>\-]+\s+)?0x([0-9a-f]{8})\s+([0-9a-f]+)\s+(.*)$")
exp = BASE; n = 0; inv_ff = inv_other = 0; calls = collections.Counter(); ins = []
for line in (pathlib.Path(__file__).parent/"linear.asm").read_text().splitlines():
    m = pat.match(line)
    if not m: continue
    a = int(m[1], 16); hx = m[2]; txt = m[3].strip()
    assert a == exp, f"gap/overlap at {a:#x}, expected {exp:#x}"
    b = bytes.fromhex(hx); off = a - BASE
    assert data[off:off+len(b)] == b, f"byte mismatch {a:#x}"
    exp += len(b); n += 1
    if txt.startswith("invalid"):
        if b == b"\xff"*len(b): inv_ff += 1
        else: inv_other += 1
    mm = re.match(r"jal ra, 0x([0-9a-f]+)", txt)
    if mm: calls[int(mm[1], 16)] += 1
assert exp == BASE + len(data), f"coverage ends {exp:#x}"
res = {"bin_sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "records": n,
       "invalid_ff_padding": inv_ff, "invalid_other": inv_other,
       "distinct_direct_call_targets": len(calls), "direct_calls": sum(calls.values())}
(pathlib.Path(__file__).parent/"verification.json").write_text(json.dumps(res, indent=1)+"\n")
print(res)
lines = [f"{t:#07x}\tcalled_by_jal={c}" for t, c in sorted(calls.items())]
(pathlib.Path(__file__).parent/"call-targets.tsv").write_text("\n".join(lines)+"\n")
