# A968 source-build prototype — incomplete diagnostic snapshot

This directory is a copy of `v4160-a968-source-path-integration/run-01/`, not a completed or independent source-build prototype. No source-build changes, new leaf, generated manifest, inventory pins, or undefined-symbol guards have been implemented. Do not use this tree as a verified build.

## Observed blocker

`python -B experiments/v4160-a968-source-build-prototype/test_metadata.py` fails in replay metadata before its assertions: the copied verifier computes its policy location using `ROOT.parents[3]`; after relocation it resolves to `C:\Users\locky\Documents\projects\experiments\v4160-a968-derived-schema\verify.py`, which does not exist. Even at its original location the policy loads a separately pinned prototype, receipt, original manifest, verifier, parser and compiler from outside the sandbox. Merely fixing the relative path would not make this an independent snapshot.

The generator calls full `metadata()` and requires a new output outside its project tree. It cannot safely be replaced with a hand-written manifest. Moreover, `audit()` compares the complete selected object facts of original and curated units unconditionally; deleting A968 from only the curated unit necessarily invalidates that comparison. A correct design must retain the original comparison as an independently checked contract, separately prove the pinned exact derivation and its fixed receipt delta, and check the derived/curated pair and the new leaf without substituting self-approved hashes for the original evidence. This has not been implemented or verified here.

The original record, origin hash and receipt in the copied tree have not been deliberately changed. The existing source-build manifest still describes the old inventory and does not represent the derived curated source. No curated C/C++ or aggregate verification was completed, and no firmware, emulator or hardware was executed. The copy includes inherited files and external references and is not a self-contained snapshot.
