# A968 + B3E4 離線整圖資料流

重播（使用可信任的工具目錄）：

```powershell
python -B experiments/v4160-a968-b3e4-pic-image/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
```

`result.json` 是一次實測；須以退出碼及 `passed` 判定。兩模式從固定的雙 leaf aggregate 私有副本實際 strict link，精確核對九個 undefined、分別省略及錯置兩個 RAM witness、caller relocation/alias、兩 leaf 與四個 JAL、6266 sections 的位置和 digest，以及無 PT_LOAD。aggregate/unplaced、mapping、reference 皆固定 hash，並執行 aggregate audit。

從空 buffer 寫入通過驗證的 linked sections 與兩段獨立 pin 的 opaque payload；檢查初始單次 coverage，重新編譯/link/extract TX，覆寫指定 280 bytes，檢查最終 coverage，再逐 byte 比對 76800-byte pinned BIN。執行既有 TX proof 和 branch guard。負例涵蓋兩段 payload 同步修改 digest、linked ELF、缺口/重疊/越界/錯誤覆寫區間及已組裝 image。TX coverage 負例從正常初始組裝的 buffer 和 coverage 副本，實際以起點偏移一 byte 或長度縮短一 byte 覆寫，再要求最終 coverage guard 以 `final coverage` 拒絕；並非重新編譯錯誤的 TX source。另從空 buffer 重組，分別修改 linked section、兩段 payload、提取的 TX bytes，確定整圖比對拒絕；linked section 變異不等價於修改 object 後重新 link。

**限制及未完成：**來源變異測試操作的是已讀取的 linked section、payload 和 TX 提取 bytes，並非修改 aggregate object 後重新 link 或修改 TX C 原始碼後重新編譯；未對 mapping、reference、unplaced 檔分別做 mutation 測試。這些固定 hash guard 存在，但不能聲稱已實測各來源檔變異。定點負例不是完整範圍窮舉。audit、TX proof 與 TX 編譯另讀原路徑，假設執行期間無並行修改；Python、工具、parser 和既有驗證程式需信任。這不是純 source image，數值 witness 是診斷假設；不證明可刷寫、語義或安全性。只執行離線工具，未執行固件或硬體，映像僅存在記憶體。
