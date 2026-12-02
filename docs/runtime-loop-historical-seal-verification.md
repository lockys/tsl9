# Runtime-loop source proof：公開歷史 seal 核對

執行 `python -B scripts/verify-runtime-loop-historical-seal.py`。此專屬 verifier 只讀 Git blob，不 checkout、不修改 seal、不執行 proof；固定 commit `f23f6bd2b943da416e3e595cefe407fe52554505`、公開衍生 seal `analysis/v4160-runtime-loop-2026-10-21/source/final-audit.json` 的 SHA-256 `3c898051d64296b42a04f06cbead6a4ef8803d33e38287b545e758e0e0c53f46`，檢查所有五個成員的長度與 SHA-256。停用 Git replacement objects，缺失物件或不符即失敗。

**結果：commit 和 seal 可讀，但全部成員無法按 seal 從該 commit 重現，因此 verifier 失敗，不是 gate 通過。** 前四個成員符合；`README.md` 歷史 blob 為 10571 bytes、SHA-256 `18992d9f1918ab17bd596430553a371f6d1dc78a16eb1b12735996936250fec1`，seal 記錄的是 10617 bytes、`0850bd8a3994bbf2d5d2c455a6586561216692a054355a7e445f1f06d9ed5530`。不推測差異原因，也不修補原 seal。

`--require-working-tree-match` 額外要求 seal 與各成員的工作樹 bytes 等於該 commit；它不是整個目前 tree 的驗證。即使歷史一致，也只證明指定 Git bytes 與 seal 摘要一致，不代表目前 tree 一致、不重跑 `inspect-source.py` 的原始 proof、不證明私有原始 seal、生產者、硬體或刷機安全。本 verifier 不建置、不連網、不刷機。

測試：`python -B -m unittest discover -s tests -p test_runtime_loop_historical_seal.py -v`。測試包含真實歷史失敗、缺失 commit/blob、污染 seal/member、工作樹差異；僅在記憶體合成修正後的 seal 測試正向流程，絕不把該 fixture 當成真實 gate 通過。
