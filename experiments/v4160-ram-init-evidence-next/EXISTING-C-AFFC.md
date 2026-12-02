# Existing C: AFF6 to AFFC call boundary

This is an offline, bounded instruction comparison, **not execution of the whole preceding C region**. The existing `block_aff6` is compiled as RV32 C11 and C++17 with the flags (`-Oz`) read from `spec-v1.json`, linked at `0xaff6`, and its actual linked bytes are decoded and executed from that block entry until the JAL. The test checks Clang, LLD and source SHA-256 identities against that manifest, but does not verify the manifest's own hash. Headers/include resolution (including `stdint.h`), compiler dependencies and the environment are not fully pinned or verified. The firmware identity is checked by both original instruction decoders. Temporary objects, linked images, and mutant source are removed after testing.

`writer_af96.py` executes the original prefix from `0xaf84` to establish the equal branch and shared memory; its result is checked against its separate oracle, and the test fails rather than skipping a non-equal branch. This prefix is **not compiled C execution**. Its resulting memory and relevant registers seed the compiled block. `call_affc.py` decodes and runs the original instructions independently; its result is also checked against its direct oracle. The comparison checks all 32 complete registers, call PC and target, ordered byte-read address/value, and the entire shared memory mapping. The finite decoder rejects unsupported encodings and truncation; only successful mapped byte reads are modeled. It does not execute the callee or model hardware, exceptions, concurrency, or the full function.

Coverage: all 256 prefix source bytes crossed with all 256 byte values read at `s0+4` on the equal path; alias of that read with the shared destination for all source bytes; source/destination alias (the equal case is zero) with all read values; and address wraparound for `s0=0xfffffffc..0xffffffff` with all read values. Other memory is retained in the comparison. Apart from the prefix-derived `s0`, `a2` and `a5` (and fixed zero register), the initial registers use only one fixed pattern; their values are not varied exhaustively. An actual separately compiled C and C++ mutant changing the mask from `0x1f` to `0x1e` is rejected by the same comparison on input `0xff`.

Verification from repository root (Python `-O` is Python optimization, not a change to the pinned compiler's `-Oz`):

```
python -B experiments/v4160-ram-init-evidence-next/test_existing_c_affc.py
python -B -O experiments/v4160-ram-init-evidence-next/test_existing_c_affc.py
```

Both runs passed 4 tests. No device was contacted; no firmware or existing source was modified.
