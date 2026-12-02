# Independent APK receiver/acceptance model review

PASS under the model's stated restrictions, with no remaining blocking findings.
The reviewed scope is initialized receive-parser state, byte-array Verify, and
the W acceptance expression. It excludes updater Read retries, Write/index/timer/
updataIng handling, UI, server reporting, sender/transport and physical OTA.

The model is checked against the independently sealed exact APK1.2.7 source
sections. `source-map.json` is byte-identical to sealed `apk-contract/sources.json`
(SHA256 `adb37a96b215077525fe109990fcf8fde4ffc630b59e4c217365c98297ff8129`).
The independent APK ZIP/package/module replay and the inspected model source
verifier both passed read only; the latter was run from outside the workspace
root. Python UTF-8 mode is explicit for source replay. No JavaScript is evaluated.

Manual source correspondence and the final tests support these behaviors:

- Timestamp updates once per notification, including an empty notification.
  A gap of at least500ms resets state only;499ms does not. Backward time does
  not trigger a reset but becomes the next timestamp.
- Checksum accumulation wraps as U8. A zero declared payload retains the prior
  buffer. Checksum/format failure and timeout do not clear retained data.
- Successful checksum calls the callback before resetting to clean `[0]` and
  state0. Callback throw/unknown stops before that cleanup and any later bytes
  in the same notification. Outside exception handling remains unknown.
- Verify accepts a nonempty matching prefix. Empty input returns NO before
  accessing a page; a missing page on nonempty input is UNKNOWN, while reads
  beyond a valid expected byte array compare unequal. W has the distinct
  one-zero-byte shortcut or PageSize-length echo gate.

The preliminary review found a real representation difference: JS replaces the
buffer object; C reuses fixed storage and overwrites its first byte on reset.
The final header/README resolve the claim by requiring callback-only borrowed
use, no retained pointer, no callback parser mutation/reentrancy, no notification/
parser storage alias, and successful original TypedArray allocation. The C
algorithm has not become a model of JS array identity/lifetime. Callback may
still modify its borrowed bytes synchronously. `preparation.json` is the
historical pre-final-pin assessment, superseded by `review.json` and these
explicit restrictions.

The two final receipts are:

- `build/78a8ff6537ee498ebf91b72482cd2b42-c/verification.json`
- `build/7592c93544b34f38a748bf2e32dd9d2f-cpp/verification.json`

Each records12 groups /4,679 synthetic checks. All seven current source hashes,
source-chain receipts, terminal output and actual host executables were read
back and matched. The independent PE inspection confirms x64 PE32+ host EXEs;
they are not original firmware or RV32 artifacts. Existing passing host tests
were not redundantly executed by this reviewer. The retained initial RED receipt
really records exit1 on the first nonempty-prefix acceptance assertion; it is
historical evidence, not a passing or current-source receipt.

The tests cover all1,033 split positions of a1,032B echo, clean/stale empty
replies,499/500ms boundaries, backward/empty timestamp behavior, callback
mutation/throw/unknown,4096-byte limit, all256 data/checksum values, missing-page
and prefix/bounds decisions. Five independent static C-source mutations reject
changed timeout, zero-length behavior, Verify emptiness/bounds and W length
predicate. These are bounded tests and source review, not universal formal
equivalence or original runtime validation.

Replay from any directory:

```powershell
python -X utf8 -B path/to/model-review/check-review.py --check
```

Replay only reads/rechecks source/artifacts and invokes inspected inert source
verifiers. It does not invoke production verify.ps1, compile, run original APK/
JS/firmware, use a network or device, or write production/D. UNKNOWN remains the
port's evidence boundary, not an original JS return value. Native providers,
unresolved ROM/ABI contracts and image readiness are unchanged; no BIN or
OTA-ready result is produced.
