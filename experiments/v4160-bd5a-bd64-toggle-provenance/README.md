# BD5A / BD64 provenance：未完成，fail closed

`probe.py` 現階段**只實作來源身分核驗**；一律輸出 `INCOMPLETE_FAIL_CLOSED`、exit 1。這不是 GC / final ELF 驗收，也不是完整 firmware、private ABI 或硬體證明。沒有修改舊實驗或正式檔。

## 已做的離線核驗

- 固定提交 `2b6904a1fc092f411f09eaf75a3d3658b3980342`。本機 Git object database 不含該提交；沒有將目前 HEAD、其他 checkout 或追蹤分支當遠端。
- `COMMIT_BYTES`、commit ID 和 root tree `60dcac1a7077387ae286d87f05e98084e9872f9d` 是程式內固定值；其上游證據、原始 bytes 的推導者與推導過程未知，本次未驗證推導或來源，不能聲稱已重現該推導。僅計算固定 bytes 的 Git commit SHA-1，嚴格要求首個 header 為唯一、完整的 40 位小寫十六進位 `tree` 欄位且等於固定 root tree，再核驗 tree capture 內全部遞迴 tree object。嚴拒 truncated、缺父目錄或重複 path；核對每個輸入的 Git blob 與 SHA-256。這只建立與**固定 commit ID 的內容雜湊**之間的一致性，不認證紀錄來自遠端，也不證明當前遠端 main 指向該 commit；hash 不是供應鏈認證。
- 使用實際 manifest `files` 結構，完整 pin manifest SHA-256 `30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479`。對 action_dispatch 的單一 row 要求 origin、destination、空 replacements、兩個 sha256 完全相符；**實讀 origin** 並比對 source 全部 bytes、兩個 pin 和各自 Git blob。核對 spec 的 source/profile/firmware 關係、spec 和兩候選的 hash、BIN 的 hash 與長度。精確值和 blob IDs 可由 JSON 輸出查看。
- `test_probe.py` 在正常與 `-O` 模式下各 13 項；覆蓋 commit tree 欄位格式、長度、重複與不一致（負例重新計算 commit hash）、tree 缺項、重複、截斷、entry 改動、七個 blob 各自變動、manifest 重複 row、row 與 origin 變動、duplicate JSON key，以及缺 tree capture。測試直接讀取、編譯 `probe.py` 原始 bytes；以同 timestamp、同長度的真實舊 pyc 證明一般載入會接受 stale cache 而此載入器不會。測試 runner 對空、skip、expected failure、unexpected success 皆失敗。

## 非自足的外部輸入

此檢查依賴 repo 根目錄既有、**未提交**的 `bf13-toggle-main-tree.json`，以及程式列出的其他本機輸入；tree capture 不隨本實驗提供，取得方式及其上游來源未驗證。缺檔或權限不足時 probe fail closed（exit 1，無 provenance）；依賴實檔的測試也會失敗。新 checkout 或發布包不能保證重現本機結果，**不得將此實驗發布成自足或可重播的 provenance 證明**。

## 尚未完成：不得聲稱驗收成功

本新實驗尚未 fresh 編譯完整 owner、執行 LLD GC 或 final links；未實作 selected sections 全 metadata、mapping/section symbols multiset、relocation metadata/target/extra references/addends 的嚴格比較與合理 section-symbol 差異例外；未核驗 GC 對其他原區域的丟棄或輸出 addrsig raw。亦未執行 C11/C++17 四個 windows / 46 bytes 正例、錯地址與 missing provider 負例，或不含 PT_LOAD 檢查。**沒有 raw ELF mutation 測試**，包括 selected contents、section symbols、RELA metadata 及 undefined attributes。舊實驗的觀察不可替代這些驗收要求。

## 執行

依本機 tool-index 的 Python，從 repo 根目錄離線執行：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd5a-bd64-toggle-provenance/probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd5a-bd64-toggle-provenance/probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd5a-bd64-toggle-provenance/test_probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd5a-bd64-toggle-provenance/test_probe.py
```

兩次 probe 均應 exit 1；在所有本機輸入存在且測試成功時才 exit 0。須有讀取上述輸入及既有 tree capture 的權限；檔案缺失或權限不足會 fail closed。假設檢查期間檔案不被並行替換；無 OS sandbox 或跨程序 TOCTOU 防護，Python、OS 及依賴亦未 pin。本次未連網、安裝工具、改正式檔、執行／模擬 target 或操作硬體。
