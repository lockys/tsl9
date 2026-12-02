# 0x14056 register and save contract — offline static

Scope: only the six instructions at `0x14056..0x14061`, conditional on entry there and successful, correctly interpreted RV32 stores. Reference is `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, file base 0x8000. The script pins the entire reference, the actual entry source `src/native/receive/ota_entry_14056.inc`, project-carried original records `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c`, and the actual C proposal `experiments/v4160-14056-prologue-data-contract-turn55/candidate.c`. The original records are not independently authenticated vendor source.

Independently transcribed raw little-endian instruction table (also checked against decoded fields):

| PC | bytes | instruction | effect |
|---|---|---|---|
| 14056 | 31 71 | c.addi16sp sp,-192 | sp = entry sp - 192 modulo 2^32 |
| 14058 | 22 dd | c.swsp s0,184(sp) | save entry s0 |
| 1405a | 26 db | c.swsp s1,180(sp) | save entry s1 |
| 1405c | 4a d9 | c.swsp s2,176(sp) | save entry s2 |
| 1405e | 06 df | c.swsp ra,188(sp) | save entry ra |
| 14060 | 4e d7 | c.swsp s3,172(sp) | save entry s3 |

On successful completion all architectural integer registers x0, x1, x3–x31 are unchanged; only x2/SP changes as above. No CSR or floating-point instruction occurs in this prefix. PC advances to 0x14062; exceptions and asynchronous events are outside this contract. The stores occur in the table order, at entry-SP offsets -8, -12, -16, -4, -20 respectively. Their four-byte ranges are pairwise disjoint, provided the 192-byte stack frame is valid and non-wrapping; remaining frame bytes are untouched. For preservation of other objects and code, the frame must additionally be disjoint from them. A claim of length or disjoint offsets cannot establish accessible memory, alignment, pointer provenance, absence of concurrency, or non-aliasing with external objects.

C proposal input: writable live `frame` object, truthful `length >= 192`, and scalar entry values `s0,s1,s2,ra,s3`. Output: return 1 and write the five values as little-endian bytes to offsets 184,180,176,188,172, in that order; other bytes unchanged. Null/short returns 0 without writes. It does not accept or output SP or architectural registers: the register contract above is a separate static observation, not an assertion about a compiled C ABI. Invalid pointers, device/volatile memory, concurrency and faults are excluded. C byte writes are not target word transactions and its rejection path is not target fault behavior.

`probe.py` checks whole-file SHA-256 pins, actual reference bytes and decoded fields, quoted source markers and the entire candidate text. Its in-memory self-test flips every one of the 96 actual window bits and directly invokes the byte guard, and tests source and candidate structural mutants, including swapped stores and a uintmax shift. No input is modified. Pre/post snapshots are reported on success, bad arguments, and analysis failure; snapshots are not atomic and cannot rule out transient changes. Matching strict text is not a general C parser or semantic proof.

No compiler, C or target execution, ISA simulation, or hardware is used. No compiled output, equivalence, complete function, or integration is claimed. CLI is deliberately fail-closed: `passed` and `model_complete` are always false and exit status is 1, even when `checks_passed` is true.

Run with the indexed Python (both commands exit 1):

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-14056-register-contract-turn56/probe.py --self-test
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -O -B experiments/v4160-14056-register-contract-turn56/probe.py --self-test
```

Expect `checks_passed: true`, `mutants_rejected: 104`, and `inputs_unchanged: true`. Invalid arguments also emit snapshots and exit 1.
