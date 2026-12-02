# v4.1.60 final dispatcher JAL audit

Offline, read-only inspection of an **existing** linked diagnostic ELF; no build, device access, ELF/BIN writing, or Git operations. Supply the path explicitly:

```text
python -B experiments/v4160-dispatch-final-jal-audit-next/audit.py PATH_TO_DIAGNOSTIC.elf
python -B experiments/v4160-dispatch-final-jal-audit-next/test_audit.py
python -B -O experiments/v4160-dispatch-final-jal-audit-next/test_audit.py
```

The tool reads one file snapshot, hashes the entire snapshot with SHA-256, requires little-endian ELF32 RISC-V ET_EXEC with a standard section table, and finds an allocated, uncompressed SHT_PROGBITS executable section containing all four bytes at virtual addresses `0x14738..0x1473b`. The target section's alignment must be zero or a power of two. Any additional non-empty executable section overlapping even part of that interval is rejected, including NOBITS or non-allocated overlaps. Missing file bytes, crossing section boundaries, and ambiguous sections fail closed. The little-endian 32-bit instruction must be JAL, `rd=x1`, with a signed J-immediate whose RV32 target is `0x8a56`. Success prints the section name/index/address, raw bytes, signed offset, target and full-file hash; errors return nonzero. Extended section numbering is not supported.

## Evidence and limits

The existing dispatcher section-map report describes a **relocation projection**, not final linked instruction bytes. Its related fresh-link experiments use temporary outputs that are deleted. A bounded search of the repository's dispatcher experiment directories and `build`/`tmp` found no retained suitable dispatcher diagnostic ELF. The three ELF files in `build` and the C original-layout dispatcher ELF files inspected do not have a qualifying executable section at the requested address. Thus **no actual final-link JAL result is claimed here**; supply a retained diagnostic ELF to obtain one. Other unrelated repository ELF files were not exhaustively audited.

The tests use synthetic in-memory ELF fixtures, not real linked artifacts; they cover wrong opcode, register and immediate, boundary crossing, NOBITS, overlaps, missing bytes and a non-executable section. ELF checks are local to the headers, section table, section names, overlap detection and target section needed for this audit; they are not complete ELF validation. This narrow parser and decoder do not prove ELF provenance, link correctness, runtime reachability, ABI behavior, provider implementation, or hardware behavior. It does not process relocations or establish equivalence to a firmware BIN. A successful result is only a statement about the bytes in the supplied snapshot.
