# 0x14056 prologue: static data contract (turn 55)

Only a 12-byte prefix is studied, not the authentication body or a complete function. The fixed reference is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`; the address-to-file mapping assumes base `0x8000`. Project-carried original instruction records are in `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` (not independently established vendor source). `src/native/receive/ota_entry_14056.inc` is also checked. The isolated `candidate.c` is a proposed data representation, not existing firmware or a replacement ABI.

Six decoded little-endian 16-bit instructions: at 0x14056 adjust SP by -192; then 0x14058/5a/5c/5e/60 store s0/s1/s2/ra/s3 as 32-bit words at adjusted-SP offsets 184/180/176/188/172, in that order. The reference bytes and source records agree. Remaining frame bytes are not initialized by this prefix. These are static instruction facts, conditional on entry at this PC and valid instruction interpretation, not evidence of execution or full-function equivalence.

The candidate requires a non-null pointer to a writable C object of at least 192 bytes and a truthful length; it writes each captured uint32_t in little-endian byte order, leaving other bytes unchanged. Its scalar arguments must reflect register values at entry. A claimed length cannot make an invalid, short, dead, or inaccessible object valid. The caller must ensure the frame object does not overlap data or code whose preservation is required; C pointer provenance, concurrent access, device/volatile memory and alignment or memory-mapped effects are not modeled. Byte stores need not be atomic and do not reproduce target 32-bit store transaction/fault behavior. Real instructions can fault partway through, and SP was already adjusted before stores; the candidate's invalid-length return without writes is not target fault behavior. RV32 SP subtraction wraps modulo 2^32; a wrapped address range, alignment, accessible RAM and interrupt/exception behavior require separate proof. The C object is not a physical SP mapping and does not model wraparound. No claim is made about aliasing with caller objects or correctness across faults.

`probe.py` reads all four inputs before and after even on analysis errors. Hashes are pinned; independent bit-field decoding checks the six actual instructions and source structure checks each source and the complete candidate translation unit. Self-test flips each of 96 reference bits and applies five in-memory source mutants, requiring structural rejection independently of hash checks. Pre/post reads are not atomic and cannot exclude transient modification. Source matching is deliberately strict, not a general C parser or proof of C semantics. No inputs are imported, compiled, simulated or run; no hardware validation, integration or complete equivalence is claimed. CLI always reports `passed: false`, `model_complete: false`, and exits 1, including when local checks pass.

Reproduce with indexed `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`:

```
python.exe -B experiments/v4160-14056-prologue-data-contract-turn55/probe.py --self-test
python.exe -O -B experiments/v4160-14056-prologue-data-contract-turn55/probe.py --self-test
```

Both should report `checks_passed: true`, `mutants_rejected: 101`, unchanged inputs, and exit 1. Without `--self-test` it remains fail-closed. Invalid arguments also emit pre/post records and exit 1.
