# RC → RI → ML → SF host composition

This independent harness links the actual existing reset contract, candidate resident entry, reset-entry bridge, runtime-loop and new system-clock-query implementations. All original/candidate BINs are input data; no target instructions execute or are emulated. All models use one synthetic RAM/known-mask store and CSR bank. Initializer and register effects come from the real model implementations; whole callees such as middle9A42 and the loop task remain explicit synthetic providers.

Strict primary-only candidate coverage stops at6EAA4; primary+captured136-byte tail stops at6EB2C. Neither may reach ML or SF. A separately explicit unknown-word provider permits the conditional MRET9008 pipeline without modifying the carrier. Existing RAM-helper BIND checks still attest18+30 actual bytes. Wrong/unknown MRET target and changed helper code remain refusals.

ML9254/925C call the real `sf_ml_init_call` bridge, which transfers represented live registers and explicit returned-to knowledge. The tests exercise fresh clock/MMIO/table/global reads, software quotient byte and halfword stores, opaque9A42 changes of GP/SP/A0/clock and saved-RA aliases, synthetic environment changes of GP or clock between SF requests, unknown conditions, wrong/unknown return routes and HALT/TRANSFER/budget prefixes. SF and ML limits remain distinct, and no limit is successful main completion.

The MMIO snapshots are declared synthetic values, not actual oscillator/PLL measurements. The table bytes are read from the same RAM populated by the original128-byte Runtime initializer, not an SDK replacement. The middle9A42 provider may change the later GP/global; query values cannot be cached as the1973C input. Narrow byte/halfword writes must preserve adjacent memory.

Both actual Windows C11 and C++17 runs passed 18 groups and 652,914 assertions per language. The three compiled negative classes replace the SF bridge with a status stub, retain an earlier clock value despite a fresh read, or widen the halfword write to a word. All six language/case combinations compiled successfully and then exited with their specific behavioral assertion failure. Compilation failures and earlier tool configuration failures are not negative-test successes. `review.json` binds the unchanged 14 source pins, actual executable hashes, negative reasons and final source-gated SF receipts (7 groups / 1,414 checks per language).

The active user entry is portable Python/sh, reusing `scripts/portable_verify.py` for compiler/environment discovery and execution. It does not install tools, serialize environment variables or invoke PowerShell. Windows uses existing MSVC with `/W4 /WX`; Unix uses an existing CC/CXX compiler. Platform execution is claimed only for actual recorded runs.

```sh
./verify.sh
./verify.sh --cpp
./verify.sh --countercase cached-clock
python -B check-composition.py --check
```

On Windows invoke `python -B build-host.py` and `python -B build-host.py --cpp`. `--countercase` also accepts `stub-SF` and `word-not-half`. Read-only checking does not launch any executable. New builds after sealing require a new revision/member seal.

Two earlier CMake compiler-identification attempts and a failed shared-environment probe are preserved as failed attempts, not current PASS evidence. `CMakeLists.txt` is their archived configuration; the active build path uses the direct portable compiler backend. Historical failures do not weaken a current gate or establish any model outcome.

This is reference-selected synthetic host composition, not installed resident identity, physical MCU/crystal evidence, IRQ/C ABI, hardware capacity, instruction coherence, Flash/BLE/OTA readiness or an implemented native ROM provider. No network, hardware, actual UID or new BIN is used. Parent code, native ROOT/D and prior sealed scopes are not modified by this producer.
