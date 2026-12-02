# Publication verifier: optimized-mode guard candidate

This is an isolated candidate, not a replacement of the official script or manifest. The input is Git commit `d6e2391030eee86cc73426c206c47c7750e00c57`, path `scripts/verify-publication.py`, Git blob `8990f9e541052359adffc56b0000f039bb279642`, SHA-256 `e5b85cb5ef2ee4218cc312bddb6558e48aaf55e9f73d9e8736de272c879896a2`. `upstream.py.txt` is the exact blob. `candidate.py` SHA-256: `8314285e0ff8c263e5587273bcf99f9cd574e95159831c9820316f3937d05371`. Test script SHA-256: `d21061f3035564e64f44beb2e60c4e2715c11767f1cfdf77d51e548b09a9f1e0`.

The seven assert statements, including evaluation of `archive.testzip()`, are replaced with explicit conditional raises, retaining expression order and exception messages. The test checks the entire candidate AST against a mechanical transformation of the pinned input; no identity, scope, or manifest changes are made. ROOT remains relative to the script's parent as upstream; the test copies the candidate into a temporary fixture's `scripts/`, never into the real project.

## Reproduce

```
python -I -S -B experiments/v4160-publication-optimized-guard/test_guard.py
python -I -S -OB experiments/v4160-publication-optimized-guard/test_guard.py
```

Both passed on CPython 3.11.15 Windows. Each runs the candidate CLI under both flag sets, with a positive fixture and ten individually mutated negative cases; every negative must exit nonzero at its intended guard. Cases cover outside path, duplicate path, size, SHA-256, 21 BINs, duplicate BIN digest while both rows remain individually valid, ZIP member CRC with the APK row rehashed, missing AndroidManifest with APK row rehashed, and each readiness field. The ZIP uses a stored fake XML member; the 22 safe, unique BIN names contain tiny synthetic strings. The manifest and all artifacts are generated inside a temporary directory and removed afterwards; no network, project dependencies, host compiler, ISA, target, or hardware is used.

`fixture-sha256.txt` records every generated positive input including the copied candidate, synthetic manifest, APK, and all 22 BINs for this run. ZIP serialization can vary by Python implementation/platform. Mutations are precisely defined in the test and start with a fresh fixture. The original project script is not executed, and the real publication files are not read or checked.

## Limits

This preserves the original verifier's policy and existing blind spots; it is not path-hardening or independent provenance verification. The original success message is retained only for behavioral equivalence and refers to whatever manifest it is given. Synthetic success is not a real publication result and does not approve, resolve, or re-seal the reported 450 mismatches. No real artifact identity or readiness claim is established.
