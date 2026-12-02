# A968 PIC image 資料流離線驗證

```powershell
python -B experiments/v4160-a968-pic-image-probe/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
```

JSON 的 `passed` 為真才代表整個檢查通過；失敗回傳非零。選段、strict inventory、witness、linked bytes digest、leaf/JAL/PT_LOAD guard 和 aggregate audit 延續相鄰 link probe。實際 witness-linked ELF 的 6266 個 section 直接放入全新空 image，兩個缺口取自原始 opaque payload，檢查原工具的 schema、範圍、長度及 payload 內 SHA-256；不以 reference 或 baseline 初始化。逐 byte 計數確保初始恰覆蓋一次，再單獨編譯/link/extract TX 並明示覆寫 280 bytes，最後逐 byte 比較固定 reference。另執行原 TX proof 和 branch guard；C、C++ 均實測 witness、selected、TX、payload 定點負例。

兩個 payload 範圍另有獨立 SHA-256 pin；逐段測試同步改變 bytes 與內嵌 digest 仍被 pin 拒絕。初始 gap、overlap、越界與錯誤 TX 覆寫範圍分別確認各自 guard 的拒絕原因；old branch mutation 也確認由 branch guard 拒絕。既有三個 image-byte negative 是對已組裝的記憶體 image 副本改 byte，**不是修改來源檔或測試來源修改**。

映像僅在記憶體中，編譯及 link 中間產物在自動清除的系統暫存目錄。mapping 與 reference 在本程序中使用已驗證的記憶體 bytes；aggregate 以已驗證 bytes 寫入私有暫存副本供 parser/linker 使用。但 audit、TX proof 及其依賴仍會另行讀取原始路徑，TX 編譯亦讀取原始來源；並非所有輸入均已快照，**仍假設整次執行期間沒有並行修改**。

**信任邊界：** caller 提供的 `--tool-dir` 內工具會被執行，不能安全使用不信任的目錄。工具鏈、Python、aggregate audit、ELF parser、TX proof、branch verifier 及其可執行依賴均未經認證，必須信任；linker 的版本和 SHA 僅為記錄，不是認證。這不是純 C image：包含 opaque 原始資料，數值 witness 只是 link 假設。沒有執行韌體或硬體，也不證明可刷寫、執行語義或安全性。
