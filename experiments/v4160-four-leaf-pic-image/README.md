# 四 leaf 離線整圖驗證

重播（Python 3 與可信任 RISC-V LLVM 工具目錄）：

```powershell
python -B experiments/v4160-four-leaf-pic-image/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
```

`result.json` 為一次實測；以退出碼及 `passed` 判定。固定四 leaf aggregate 的 C/C++ candidate 與 unplaced 物件、mapping 和 reference hash，執行新版四 leaf aggregate audit。每模式以私有物件副本真實 strict link，核對 11 undefined、四個 witness 各自缺失與錯址、四 leaf bytes、6 JAL、6266 sections / 73672 bytes 的 placement 與 digest，拒絕 PT_LOAD。

從零 buffer 寫入已驗證 linked sections 和兩段分別獨立 pin 的 opaque payload，檢查逐 byte 初始 coverage；重新編譯、link、extract TX source，覆寫 280 bytes，檢查最終 coverage 並與 pinned reference 全部 76800 bytes 逐 byte 比較。另執行既有 TX proof 與 branch guard。負例明確核對拒絕原因：缺口、重疊、越界、錯誤覆寫，兩段 payload 分別連同自帶 hash 修改，四 witness 錯址，以及 linked section、兩段 payload、提取的 TX bytes 和成品 image 篡改。

## 界限

這不是純 C/C++ source image：它需要 opaque 原始 payload、既有 aggregate 物件和診斷 witness；witness 地址是連結假設，不證明實際依賴實作。四 leaf source 未在本 probe 重新編譯，來源與物件關係依賴 aggregate 建置與 audit。來源變異是在已讀取的 linked section、payload 和提取的 TX bytes 上做，不是修改 aggregate object 後重新 link 或修改 TX source 後重新編譯；mapping、reference 和 unplaced 的 hash guard 未另做變異測試。定點負例並非窮舉。

工具、Python、ELF parser、audit 和既有 TX proof 是信任鏈的一部分，linker hash 僅記錄而非信任根，並假設執行期間輸入不被並行修改。此實驗不修改、不宣稱完成最終正式 `src`，不證明可刷寫、語義或安全性；未執行固件、模擬器或硬體。image 僅存在記憶體，暫存 link 產物自動清理。
