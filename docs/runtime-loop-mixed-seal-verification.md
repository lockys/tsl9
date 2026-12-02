# Runtime-loop 混合來源 seal 驗證

執行 `python -B scripts/verify-runtime-loop-mixed-seal.py`。獨立驗證器只讀 Git 物件，不 checkout、不修改工作樹或舊 seal、不執行 proof；停用 Git replacement objects。程式固定記錄 seal 與每個成員的 commit 和 blob ID，驗證 commit/path 實際指向指定 blob，再以固定 SHA-256 驗證 seal，以 seal 中的長度及 SHA-256 驗證五個成員。輸出只有來源識別、狀態與限制，不輸出 blob 內容或 Git 錯誤內容。

seal 與四個成員來自 `f23f6bd2b943da416e3e595cefe407fe52554505`，README 來自 `99de4f9d4da22f0cd28e039e0197defebf48fb72`。這是混合來源內容驗證，不是同一 commit snapshot、目前工作樹 proof、proof 重跑或硬體驗證；原歷史 verifier 的 README 不符結果不變。若物件不存在則失敗。

以 `python -B -m unittest discover -s tests -p 'test_runtime_loop*seal.py' -v` 執行正負測試，涵蓋實際來源、錯誤 commit/path 或 blob、缺失物件與各成員及 seal 的記憶體 mutation。敏感內容未輸出。
