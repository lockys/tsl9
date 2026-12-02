# 0x167a6 整體函式離線 C 語意候選

`full_candidate.c` 把兩個既有候選合併成單次執行，使用注入的 32-bit 位址讀、寫、呼叫 callback；數值位址加法以 `uint32_t` 迴繞，不解參照 host 指標。它還按觀察到的順序模擬固定測試暫存器的 stack 保存及恢復讀取。第一迴圈每次重新讀 GP+96、比較完整 event，命中才讀 value 並呼叫；第二迴圈每項依序重新讀 GP+100、GP+104，將 low 與 high bit 0 組成九位 key，high bit 1 啟用時呼叫。callback 可改變同一記憶體，因此第一迴圈的呼叫可改變第二迴圈 slot。

`test_full_candidate.py` 將此檔實際使用本機 MSVC 編成 host DLL：C11 與 C++17 各 `/Od`（O0）及 `/O2`，`/W4 /WX`。每個組合與原 BIN 指令窗比較，而非兩份 Python 語意模型互相比較：先以既有 `first.original()` 驗證完整 image，再由 `test_full_execution.CPU` 有限逐指令執行原始 0x167a6–0x16858；C 和 CPU 各自使用相同初始化的 shared RAM 與相同 callback。比較完整有序讀、寫、call trace 和最終整個有限 RAM，並檢查 CPU 返回位址及 SP。測試包括第一 callback 改 GP+100、第二 callback 改 GP+104、event 0 的 70 次雙表命中、9-bit 命中/不命中、high 無關高位、超過九位的 event。另外將兩個 slot 預設指向含 `(low=5, high)` 的 C 表，以 event 261 獨立斷言 high 3 與 0x83 的六次正向 dispatch，及 high 1 與 0x81 停用時無 dispatch。事件參數及 high 組合見程式碼。

負控制在暫存 translation unit 真編三個語意 mutant：第一迴圈截斷 event（261）、第二迴圈固定第九位為 1（event 5、high 2），以及永遠清零第九位（直接指向 C 表、event 261、high 3）；每個語言與最佳化組合均用同一 CPU trace/RAM 比較確認不相等。原候選、BIN 均未改寫。

```text
python -B experiments/v4160-167a6-full-offline/test_full_candidate.py
python -B -O experiments/v4160-167a6-full-offline/test_full_candidate.py
```

本機兩個命令各通過 1 個 unittest；Python `-O` 與 C compiler `/O2` 是不同概念。編譯器及 Windows SDK 路徑依賴 `test_existing_candidates.py` 的本機設定。DLL 與中間檔僅存在暫存目錄。

## 界限

這是有限 CPU 的成功路徑、固定初始保存暫存器與測試 callback 的差分，不是完整 ISA、所有輸入、正式 ABI 或實機證明；也未執行外部 callee 的指令。callback 的呼叫參數是研究用介面，不宣稱真實 ABI。模型不回傳恢復的暫存器或控制流結果：**stack 與 slot/表交疊、callback 寫入保存區或變更返回位址的情況不在支持／驗證範圍**，不可據此推論這些情況的完整函式語意；本測試的 stack、slot、表互不交疊。雖然 C 模型使用無號運算實作 32-bit 位址迴繞，本測試未涵蓋地址 wrap，不能據此宣稱已驗證迴繞行為。有限 RAM 缺頁及異常 callback 也不屬成功模型；不保證任意重入或副作用。沒有連接設備、網路或修改 firmware。
