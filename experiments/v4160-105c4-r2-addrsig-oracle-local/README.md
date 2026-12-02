# Local r2 raw-byte addrsig PoC

`oracle.py OBJECT` invokes only the indexed `C:\Users\locky\Tools\radare2\bin\r2.exe`, without write mode, analysis, or binary loading (`-N -n -q -e io.va=false`), to read physical bytes with `p8`. Python independently decodes those bytes; it does not use r2's ELF interpretation or another ELF parser. JSON goes to stdout, errors to stderr; no receipt or output file is created. All section headers and the linked symbol table are emitted; addrsig entries are ordered indices into that table. Names are represented as hex bytes. Do not inspect a file that can change concurrently: size is checked, but same-size mutations and replacement cannot be detected. This is not a secure snapshot or a sandbox for hostile inputs to r2.

Run synthetic tests with the indexed Python, from the repository root:

```
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-105c4-r2-addrsig-oracle-local/test_oracle.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-105c4-r2-addrsig-oracle-local/test_oracle.py
```

The test builds temporary synthetic objects and removes them; one test exercises the actual r2 path. No firmware is executed.

## Exact scope and limitations

Only ELF32, little-endian, current-version, RISC-V ET_REL with ordinary section numbering is accepted. There must be exactly one `SHT_SYMTAB` and one correctly named and typed `.llvm_addrsig`, linked to that nonzero symtab; its symtab must link to a string table. Section and string bounds, symbol sizes, null symbol, ordinary symbol section indices, ULEB32 overflow/truncation and referenced indices are checked. Any duplicate **full symbol metadata** (name bytes, value, size, info, other, section index) is rejected even when unreferenced; repeated addrsig entries are accepted and preserved in order. Noncanonical but in-range ULEB32 encodings are accepted. Zero symbol index is not specially forbidden. Extended section numbering and reserved symbol section indices are unsupported, except `SHN_ABS` and `SHN_COMMON`. Other ELF section semantics, overlaps, flags, alignments, program headers, relocation contents, most symbol semantics and special section-index semantics are not comprehensively validated. Acceptance is not a general ELF validity verdict.

Bounds: 16 MiB input, 4096 sections, 200000 symbols and 200000 addrsig entries, 2 MiB aggregate decoded section and symbol names, 30-second r2 timeout. r2 stdout must contain exactly the expected hex digits, optionally followed by one LF or CRLF; stderr must be empty. Concurrent pipe readers cap stdout at the expected length plus newline and stderr at 4096 bytes, terminating r2 on overflow; the timeout also terminates r2. This bounds captured output, not r2's own resources or descendants. If a descendant inherits a pipe, a reader can remain blocked after r2 exits: the oracle rejects the result, but cannot portably terminate that descendant or reclaim the blocked daemon thread and handle. Run each invocation in a disposable externally isolated process with descendant cleanup; this implementation does not enforce that isolation and must not be embedded in a long-lived process when descendants are possible. Results describe only decoded bytes; they establish neither identity/equivalence nor ABI compatibility, provenance, runtime behavior, or correctness of the producer or r2. No real object was evaluated as part of these tests.
