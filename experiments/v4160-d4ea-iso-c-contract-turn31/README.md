# Independent d4ea ISO C / instruction reading

Run with the indexed Python interpreter (no other tools needed):

```
"C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" -B experiments/v4160-d4ea-iso-c-contract-turn31/verify.py
"C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" -OB experiments/v4160-d4ea-iso-c-contract-turn31/verify.py
```

Both intentionally return exit 1 and `passed: false`; `bounded: true` means only that the bounded checks succeeded. Full-file SHA-256 pins are local regression identities, not authenticity claims. All three inputs are independently attempted before and after the checks, even on read errors or pin mismatches; sanitized per-phase statuses and byte drift are reported. Analysis is omitted if either phase fails or bytes differ. No prior script is imported or executed. No source, target, or old files are written.

The deliberately narrow lexical grammar accepts only the specified C declarations and return expression, with either qualifier order, and the exact guarded C++ linkage structure present in the input. It does not parse arbitrary ISO C; unsupported spelling and translation-phase features are rejected. It verifies source identity separately. The reference BIN is mapped at 0x8000; its actual ten bytes at 0xd4ea are independently checked and decoded. All 80 single-bit instruction mutations must fail the corresponding specific decoded field, and synthetic source/linkage mutants must fail the grammar.

The C expression reads the unsigned 16-bit volatile `witness` and converts its value to `uint32_t`; the BIN's `lhu` reads 16 bits and zero-extends. This relation assumes valid aligned memory and compatible volatile access behavior. `const` does not make the object a constant. A linker witness would be needed to establish that `witness` has the decoded effective address 0x2000bf66. Memory validity, volatile behavior, ABI and C/C++ linkage remain unknown. This is not binary equivalence or proof of runtime behavior. No compiler, target execution, emulation, or hardware is used.

Run regression tests with `python -B -m unittest discover -s experiments/v4160-d4ea-iso-c-contract-turn31` (also with `-OB`).
