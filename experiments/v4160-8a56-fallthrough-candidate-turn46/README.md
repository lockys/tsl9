# 8a56 fallthrough candidate [8a5e,8a76)

Standalone ISO C semantic candidate, not a recovered target source or compiled equivalence claim. Source correspondence is unknown; the independently pinned `gatt_ingress_native.c` is context, not the target. BIN base 0x8000; pinned SHA-256 and full pre/post guards are in `probe.py`. The static ledger is `../v4160-8a56-fallthrough-turn45/README.md`.

Manual field decoding of the actual pinned bytes: `0111` addi sp,-32; `22cc 26ca 4ac8 4ec6 06ce` swsp x8,x9,x18,x19,x1 at offsets 24,20,16,12,28; `03d76109` lhu x14,150(x3); `2a89 3684 b284 ae89` mv x18,x10; x8,x13; x9,x12; x19,x11. End is before the branch at 8a76. The candidate returns changed registers and updated SP modulo 2^32; other registers are unchanged. x14 is a caller-supplied unknown 16-bit value, zero extended; no GP dereference or branch outcome is modeled.

Contract: frame is 32 bytes of valid writable ordinary memory mapping the updated target SP, all pointers cover their accessed ranges; target SP is word-aligned and frame target addresses do not wrap, GP+150 is halfword-aligned and its two bytes do not wrap or overlap the frame. In particular the GP load is after all stores, so aliasing cannot be represented by a pre-supplied independent value. Caller must supply the value at that point. No volatile/MMIO/concurrent observation or fault behavior is represented. Ordered byte writes are a representation of word stores, not an atomicity claim. The function requires CHAR_BIT=8 and exact uint16_t and uint32_t types. No compiler, C execution, target, hardware or dynamic import is used.

The CLI always returns `passed: false` and exit 1, even when static checks pass; failed guards suppress evidence. Tests exercise actual instruction-field bit mutations and independent pre/post BIN, source and candidate mutations, including error paths. Run with indexed Python:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -m unittest discover -s experiments/v4160-8a56-fallthrough-candidate-turn46 -v
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O -m unittest discover -s experiments/v4160-8a56-fallthrough-candidate-turn46 -v
```
