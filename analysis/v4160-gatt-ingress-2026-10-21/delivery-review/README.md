# GATT ingress delivery helper review

This is an independent, local, read-only review of `scripts/deliver-v4160-gatt-ingress.py`. The checker imports definitions and calls only `reviews()`/`verify_files()`; it never calls delivery `main`, compiles, executes a host test, or writes destination D.

The previous OTA-route destination receipt is fixed by SHA-256. Its 3,889 protected/delivered file union plus three metadata files yields 3,892 preimages. All 3,891 non-README guards remain exact. The existing startup README is the sole permitted content update, after a real preimage backup and hash check. Copy destinations must remain inside D, have no case-folded collisions, and avoid reserved delivery metadata paths.

The final independent model/native seals bind the six model sources, actual C/C++ receipts/executables, adapted full native report, current artifact certificates and W object/witness bytes. The new entry explicitly distinguishes five symbolic table words (ten formal ADD32/SUB32 records) from seven inherited raw words requiring the original VA layout. Neither a failed frozen-entry run nor standalone success can replace this full-stage report.

The helper must create fresh D native and host receipts before final destination verification: actual native object/witness hashes must equal the reviewed W artifacts, strict31UND remains, and each synthetic host language must report seven groups/16,475 checks with exact six source hashes. This review is a preflight result, not a claim that delivery, physical GATT/OTA, hardware access or arbitrary relocation has succeeded.

Replay, including after delivery:

```powershell
python -B apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/delivery-review/audit_delivery.py --check
```

`--check` is read-only and compares `review.json` byte-for-byte. If D's sole intentionally updated README no longer has the preimage hash, the checker verifies its exact preserved backup instead. All other old guards remain unchanged. The checker runs helper `reviews()` from this authorized child directory rather than the W root, verifying W-relative receipt resolution.
