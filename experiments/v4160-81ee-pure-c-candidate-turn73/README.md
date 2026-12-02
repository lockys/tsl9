# 0x81ee pure ISO C candidate

`leaf.c` is an **UNCOMPILED** candidate, not a byte-exact reconstruction. It declares an external volatile unsigned char object and returns its value as unsigned int. It uses no inline assembly, attributes, or naked functions. No compiler, target execution, ISA/C simulation, or hardware is involved here.

The pinned decoded V4.1.60 BIN is mapped at 0x8000; the ten bytes at 0x81ee are checked directly as AUIPC, LBU and compressed return fields. Their signed PC-relative calculation is `0x81ee + 0x20004000 - 793 = 0x2000bed5`. A hypothetical diagnostic link would need to place `tsl9_81ee_byte` at that address. This address is a diagnostic witness, **not** evidence of actual RAM contents, the real object's identity, or its provenance. No such link has been performed.

For the C expression to be valid, a definition of the declared object with compatible type and linkage must exist, and access to it must meet the implementation's ISO C object lifetime, pointer validity, alignment and memory access requirements. ISO C does not itself guarantee that an arbitrary integer address denotes a valid object, nor does `volatile` establish hardware mapping. An implementation/link environment must provide these conditions. The candidate assumes `CHAR_BIT == 8`; ISO C does not guarantee this, and the static check does not enforce it. C++ linkage is not assumed. The static check does not establish the required object conditions or equivalence to the reference.

Run from any directory (Python standard library only):

```
python -I -B experiments/v4160-81ee-pure-c-candidate-turn73/proof.py
python -I -B experiments/v4160-81ee-pure-c-candidate-turn73/test_proof.py
```

The proof emits pre/actual/post hashes or read errors for the BIN and source, individual boolean checks, and always `passed: false`, exit 1: local checks are not a proof of compiled behavior. Unexpected arguments are rejected with snapshots and exit 1. Both scripts without `-I` fail immediately with status 2, before potentially unsafe standard-library imports or input file reads; intentionally no snapshots are produced on this path.

The isolated tests exercise normal and optimized CLI invocations, argument rejection, field-bit mutations, source structure and splice rejection, missing-input snapshots, and an injected failure during inspection with pre/post snapshots. `test_proof.py` writes its own temporary data to isolated temporary files and directories outside the experiment; it makes no changes to `src` or global files.
