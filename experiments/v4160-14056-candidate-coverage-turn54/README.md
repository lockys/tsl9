# 0x14056 candidate coverage: static source audit

This is a bounded source-level state-model audit, **not a machine-code match**. No C compilation/execution, target execution, ISA simulation, or hardware is involved. `check.py` independently decodes the actual pinned BIN bytes and checks the pinned original source entry and the turn52 C candidate's closed token structure. It does not import the turn52 checker. The BIN maps address 0x14056 to file offset 0xc056; the range is [0x14056, 0x14062), excluding the next instruction.

| Address | Bytes (little endian) | Decoded instruction | State effect |
|---|---|---|---|
| 14056 | 31 71 | c.addi16sp sp,-192 | sp := (old sp - 192) mod 2^32 |
| 14058 | 22 dd | c.swsp s0,184(sp) | frame[184..187] := s0 LE |
| 1405a | 26 db | c.swsp s1,180(sp) | frame[180..183] := s1 LE |
| 1405c | 4a d9 | c.swsp s2,176(sp) | frame[176..179] := s2 LE |
| 1405e | 06 df | c.swsp ra,188(sp) | frame[188..191] := ra LE |
| 14060 | 4e d7 | c.swsp s3,172(sp) | frame[172..175] := s3 LE |

The first instruction's scattered immediate bits are decoded and sign extended; each store's register and scattered offset bits are decoded, not inferred from source. Source order is checked independently. The C model writes `*adjusted_sp` first, then the five four-byte little-endian stores in the table's order; the pointer output is an abstraction, not a target store. Its unsigned arithmetic and conversion yield `(target_sp - 192) mod 2^32`, including underflow, for every uint32_t input. All other frame bytes remain unchanged. By the architectural state contract, **all registers other than sp remain unchanged**, including registers absent from the C interface; C does not explicitly represent them.

The comparison assumes a 192-byte writable ordinary RAM frame corresponding to the adjusted target SP, no target-address wrap/alias within the frame, target SP 16-byte aligned and stores valid and word-aligned; output pointer is valid, aligned and disjoint from the frame and other storage. No MMIO, concurrency, faults, partial writes or timing are modeled. Symbolic SP wrap arithmetic is still covered even though a resulting frame that wraps target address space is outside this memory contract. No claim is made about compiler output, instruction-for-instruction identity, or whole-function equivalence.

The BIN and target source are full SHA-256 pinned. Candidate checking is structural, not merely a hash: exact directives and a deliberately closed C token grammar validate both byte helper and call sequence; it is not a general C parser and may reject harmless rewrites. Before comment removal or tokenization it conservatively rejects every backslash immediately followed by LF or CRLF, including inside comments and string literals, rather than performing C translation phase-2 line splicing. Tests mutate each of the 12 real bytes against the decoder, source instructions directly against source parsing, and candidate offsets, register, arithmetic, byte extraction, ordering and directives against structure. These are targeted mutations, not an exhaustive proof. CLI always emits `passed: false` and exits 1; `local_bounded_passed` indicates only this narrow audit. It reports full pre/post SHA-256 for each readable input on success and errors, reporting unreadable inputs explicitly.

Run with the indexed Python interpreter, both modes (tests launch CLI in both modes):

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-14056-candidate-coverage-turn54/test_check.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-14056-candidate-coverage-turn54/test_check.py
```
