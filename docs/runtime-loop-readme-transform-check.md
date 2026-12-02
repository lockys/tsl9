# Runtime-loop README 嚴格轉換檢查

執行 `python -B scripts/verify-runtime-loop-readme-transform.py`。獨立工具先使用既有 mixed-seal 驗證器從固定 commit/path/blob 唯讀取得歷史 seal 與五個成員，驗證 seal SHA-256、成員長度與 SHA-256；並逐 byte 核對工作樹的 seal 和四個非 README 成員。source 目錄必須恰有六個一般檔案，不接受缺失、額外項目或符號連結。

README 只允許一個精確轉換：在已驗證的歷史 README 中找到唯一以 `--verify-historical --workspace ` 開始的行，檢查該行的確切長度及 SHA-256，再替換為引用 `$env:TSL9_ANALYSIS_WORKSPACE` 的固定行；其餘 byte 必須相同。歷史行僅在記憶體處理，不輸出或保存其個人絕對路徑。Git stderr、檔案內容與例外細節均不輸出；使用 `-B` 避免 Python 寫入 bytecode。這不清除既存歷史或其他檔案中的敏感資訊；執行環境和 Git 物件庫仍須受保護。

實測：工具成功，驗證五個 seal 成員；`python -B -m unittest discover -s tests -p 'test_runtime_loop_readme_transform.py' -v` 五項通過，包含合成正例、README 與其他成員變更、換行變更、缺失、額外項目、歷史命令污染與 seal 驗證失敗。既有 `test_runtime_loop*seal.py` 的 11 項亦通過，涵蓋歷史物件與 seal 污染。測試的歷史路徑為合成資料。

這是混合歷史來源加當前 source 目錄的特定內容檢查，不是單一 commit snapshot、完整 proof、整棵工作樹驗證、原 gate 通過或硬體驗證。原 `verify.ps1` gate 仍因歷史 seal 的 README 長度不符而失敗；此工具不修改 seal、不接入或繞過 gate、不執行 proof。檢查是非原子、某個時間點的觀察，不防禦並行修改或惡意本機環境。
