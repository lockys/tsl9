# Six-leaf 真實連結與離線整圖驗證

從 repo 根目錄執行（需可信任的 RISC-V LLVM 工具鏈）：

```powershell
python -B experiments/v4160-six-leaf-image-real/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
```

以退出碼及 JSON `passed` 判斷；`result.json` 是一次本機收據。每個 C/C++ 模式真實連結 four-leaf baseline 與 six-leaf final，執行 strict undefined、GP、witness、10 個 JAL、6266 sections placement/digest、baseline 比較及 PT_LOAD guards。final ELF 在同一暫存流程內驗證並提取 sections，寫入全新零初始化 image；兩段 opaque payload 分別以獨立 hash pin，逐 byte 檢查初始 coverage。TX 原始 builder 以 C 或 C++ 編譯、連結、提取 280 bytes，覆寫一次，再檢查 coverage 並將全部 76800 bytes 與 pinned reference 比較。另執行 TX proof 與 branch guard。

每個模式對舊四個 PIC witness（`state_byte`、`state_b3e4_byte`、`witness_b3ee`、`witness_b3f8`）及兩個新增 witness 各自做一次單獨缺失的 strict link，檢查 undefined set 恰好只有該 symbol；再各自加 1 做真正的 relaxed link，檢查由對應 leaf bytes guard 精確拒絕。先前 four-leaf probe 的負例位於其 `main`，以 `runpy` 載入並不執行；此處的負例是本流程自行實跑，不是僅 import。其他負例包括錯誤 gp、JAL rd、linked section、兩段 payload（包括同步修改其內建 hash）及提取後 TX bytes，也測試 coverage、越界與重疊。這些是定點負例，不是窮舉；來源變異不代表重新編譯變異 source。

此 probe 對 aggregate 只 pin 既有 objects，**不重建或驗證 aggregate source-to-object**；另有部分腳本、reference 和 opaque payload 的 pin，TX builder 則另外編譯。這不是純 C/C++ source image；witness 及 object audit 不證明實際執行行為。hash pin 是身分檢查而非外部信任根，並非可執行依賴 closure 認證：Python 與 LLVM 工具鏈，以及未完整 pin 的直接或間接 audit、TX proof、branch checker 及其執行依賴，都是必須事先信任的可執行程式；linker hash 僅作收據而非信任驗證。假設執行期間輸入、程式和工具均無並行修改。image 僅在記憶體中，暫存 ELF 自動清理；未修改原始檔，未執行固件、模擬器或硬體，也不宣稱可刷寫。
