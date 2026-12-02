# Runtime-loop 當前工作樹重播紀錄

本紀錄是當次觀察，不是新的 seal，也不是整棵工作樹證明。未修改歷史 seal 或其成員，未刷寫。路徑差異只分類、不公開歷史本機路徑。

## README 差異與來源

以 Git replacement objects 停用的混合來源 verifier 核對：原 seal 的五個成員均可從指定兩個歷史 commit 的 blob 組合重現；這不是單一 commit snapshot。歷史固定 commit 的 README 仍不符。將當前 README 與符合 seal 的歷史 README 逐行比較，只有一行被替換：`--workspace` 的個人絕對路徑改為環境變數引用。屬於文件命令的路徑去識別化；其餘行相同。這不是 byte 相同，也不推斷變更動機或來源。當前 seal 尚記錄舊 README 的長度與雜湊。

## 獨立重播與負向測試

- 選定韌體檔存在，長度與 SHA-256 依 checker 硬編碼核對。將當前 source package 複製到臨時目錄執行 `inspect-source.py --check --firmware <firmware> --source-root <temporary-copy>`：因 README seal 成員漂移而失敗，符合預期。
- 僅在臨時副本移除 seal，再用相同命令：通過，重產的 source-map 與 contract 均 byte-exact 一致；220 bytes、80 條指令、45 個記憶體內原始運算元突變遭拒。這是**未封存的來源檢查**，不是 sealed package gate 通過，也不代表 C 實作自動獲證。
- 再在臨時副本的 contract 末尾加入空白，同一命令非零退出，驗證 byte-exact 負向情況。原檔未改動。
- 在臨時目錄使用已安裝 MSVC，依 `tests/run-tests.ps1` 的 C11／C++17、`/W4 /WX /Od` 與相同三個 include 目錄，分別編譯當前 `runtime_loop.c` 和 `test_runtime_loop.c` 並執行合成測試：兩種語言各通過 6 組、1431 checks。這是獨立測試套件重跑，不是完整 `verify.ps1` receipt，也未驗證所有 provider 或原機 ABI。
- 原 `verify.ps1` 及 `verify.ps1 -Cpp` 都在編譯前以 `Contained proof member` 失敗（當前 README 與 seal 記錄長度不符），因此完整 verifier 目前不能通過；未繞過後宣稱通過。
- `python -B scripts/verify-runtime-loop-mixed-seal.py` 通過；`python -B -m unittest discover -s tests -p 'test_runtime_loop*seal.py' -q` 的 11 項測試通過，包含 seal 與成員污染等負向案例。

目前不建立 current-tree derived seal：雖然來源重算及模型合成測試分別通過，但完整現行 gate 對歷史 seal 必然失敗，這些分離觀察不足以聲稱已建立完整新 proof。舊 seal、歷史 provenance 及無關工作樹改動均保留。未執行或模擬原 ISA，未使用網路或硬體，未證明實體記憶體、回呼 ABI、OTA 或刷機安全。
