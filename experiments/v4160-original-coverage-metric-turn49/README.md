# V4.1.60 historical original-coordinate coverage index

Run from any directory with `python experiments/v4160-original-coverage-metric-turn49/index.py`. This offline index reads and SHA-256 pins the complete reference BIN, historical receipt and README in one run, checks their snapshots again before emitting output, and validates selected receipt fields and arithmetic. It does not replay the historical proof, compile, execute a target, or write a receipt. A drift or read failure exits 1 without partial JSON. `--global` requests global completion: it prints the audit result with `global: false` and exits 1. Without that flag a successful audit exits 0.

The receipt reports **73,538 / 76,800** reference bytes at original coordinates: **95.75260416666666666666666667%**, rounded to **95.75%**. This is a historical, source-curated diagnostic byte-coverage claim, not newly verified byte equality. The 3,262-byte residual is reported as 3,128 withheld plus 134 other unselected bytes. The retained 548 parent objects and 2,240 rehashed parent inputs are historical receipt metadata, not objects revalidated by this index. The historical receipt explicitly says the parent objects were not all reparsed at that time.

There is **no high-level C percentage**: the source includes inline assembly, so byte coverage cannot measure high-level C reconstruction. No full image verification, firmware readiness, execution, or hardware behavior is established here. The reference hash identifies the input, not the correctness of a rebuilt image.

Tests: `python experiments/v4160-original-coverage-metric-turn49/test_index.py` and `python -O experiments/v4160-original-coverage-metric-turn49/test_index.py`.
