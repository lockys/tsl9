# Offline direct-edge bit-pattern candidates

Input: `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`, 76800 bytes, SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`. Assumed file offset 0 maps to address `0x8000`; covered address interval is `[0x8000, 0x1ac00)`. The script checks size and fixed hash before producing results, including under `python -O`.

At every two-byte-aligned offset, independently test complete little-endian RV32 B-type (valid funct3 only), JAL, and RVC c.j/c.jal/c.beqz/c.bnez encodings. Both 16-bit and 32-bit windows and overlapping windows at neighboring offsets are considered; windows extending beyond the interval are excluded. Targets are computed as instruction address plus sign-extended immediate modulo 2^32 (RV32 wrap), not PC plus instruction length. The base must be an aligned RV32 address, the image interval must not extend past 2^32, and targets must be RV32 addresses.

| Target | All syntactic hits: address, bytes in file order, pattern, calculation |
|---|---|
| `0x17fd8` | none |
| `0x17fda` | none |
| `0x17ffe` | `0x17fda`, `63 62 f7 02`, B-type, `0x17fda + 0x24 = 0x17ffe` |
| `0x18008` | none |

These are **bit-pattern candidates**, not a list of all actual instructions: data and the middle of other instructions can match, and this scan does not establish execution, reachability, code boundaries, or caller relationships. Absence of a matching pattern does not exclude indirect edges (including JALR), fall-through, other instruction sets/extensions, different mappings, or edges originating outside the scanned image. No device was contacted.

From this directory, reproduce and test (the environment variable prevents bytecode artifacts):

```sh
PYTHONDONTWRITEBYTECODE=1 python caller_direct_edges.py
PYTHONDONTWRITEBYTECODE=1 python -O caller_direct_edges.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_caller_direct_edges
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest -v test_caller_direct_edges
```

Tests cover synthetic positive, negative, zero and extreme displacements for all six encodings, literal single-immediate-bit instruction vectors, both RV32 wrap directions and invalid address ranges, reserved branch funct3, overlapping windows, incomplete end windows, exact original-image output, altered bytes and wrong lengths/identity. Synthetic scans deliberately bypass identity validation; the production entry point does not.
