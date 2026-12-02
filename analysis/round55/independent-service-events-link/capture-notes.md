# Baseline output capture

The initial tool stdout preview of the baseline was truncated before JSON parsing. It was not retained or used as proof. The checker itself exited0. A subsequent read-only run saved the complete 175328-byte stdout in native-output/baseline-run.json; the formal baseline-evidence.json was parsed from complete bounded chunks of that file. This was an output transport limitation, with no target execution, compilation or source/oracle change.

The first alias snapshot attempt found that native-alias-red-input intentionally retained C and verifier only, without its unchanged header. No manifest or test result was accepted from that attempt. The corrected snapshot uses the exact sealed R54 header for RED; its SHA equals the frozen R55 GREEN header. Source paths are recorded explicitly in both snapshot manifests. No missing file was fabricated and no product source was changed.

The first independent alias driver run stopped while formatting its receipt: compact() required the collections import, which this driver omitted. The exact preimage is retained as diagnostic-alias-import.py. Python reported NameError: name 'collections' is not defined; no formal alias receipt was emitted. The correction adds only that host import. Native sources, expected bodies, relocation checks and alias requirements are unchanged.
