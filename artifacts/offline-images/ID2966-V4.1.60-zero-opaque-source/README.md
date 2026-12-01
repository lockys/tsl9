# ID2966-V4.1.60 — zero-opaque source build

Byte-identical reconstruction of the v4.1.60 image built **entirely from source, with zero
opaque payload** by `scripts/build-v4160-zero-opaque.py` (no `full-image-payload.json`).

- `NOT-FLASH-VALIDATED-v4160-zero-opaque-c.bin` — C profile
- `NOT-FLASH-VALIDATED-v4160-zero-opaque-cpp.bin` — C++ profile

Both are 76800 bytes, sha256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`,
byte-for-byte equal to `firmware-downloads/.../ID-2966-V4.1.60-decoded.bin`.

The 0x14056..0x14C8A span is produced from the compiled `.inc` source fragments in
`src/native/receive/` (via `scripts/source-ota-epilogue.py`); the rest from the sealed source
spans. Reproduce:

```
python scripts/build-v4160-zero-opaque.py --tool-dir <llvm-bin> \
    --bin firmware-downloads/.../ID-2966-V4.1.60-decoded.bin --out <new-dir>
```

Offline byte-fidelity only — NOT flash-validated; semantics/hardware/flashability unproved.
