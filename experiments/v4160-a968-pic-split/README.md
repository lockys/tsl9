# V4.1.60 A968 PIC 分離實驗

僅離線編譯與連結單一單元，不是完整映像重建，也不證明執行語義、RAM 所有權或硬體行為。未執行韌體、模擬器或硬體；未修改既有來源或 manifest。

`probe.py` 用既有 source-build metadata guard 驗證整個來源 inventory 與 manifest，驗證參考 BIN 長度及 SHA-256；在新建 run 目錄建立來源副本，依唯一標記精準移除 A968 區塊。原檔、分離後共用單元、獨立 `leaf.c` 均使用該單元 manifest 的各語言 flags；只有 leaf 額外使用 `-fpic`。分別使用 C11、C++17 真正 `ld.lld -r` 匯合。

檢查唯一 leaf 定義、hidden undefined `state_byte`、PCREL HI20/LO12_I 配對及 B082 caller 指向原 symbol；比較其他所有 allocated sections（名稱、類型、flags、alignment、大小及內容）、選定非 allocated metadata sections，以及其他所有 relocation（owner、offset、type、addend，及 symbol 名稱、section 身分或特殊 section index、value、size、binding/type、visibility 與其他位元）；section 名稱不唯一時拒絕。不宣稱 symbol/string table、addrsig 或完整 ELF byte-identical。witness 在 `0xa968` 以絕對 `state_byte=0x2000bed1`、`--no-relax` 和 GC 連結，只比較 leaf 14 bytes；BIN 映射基址為 `0x8000`。錯址的 symbol guard 和 14-byte guard 分開測試，並要求錯址的 14 bytes 確實不同；亦測試匿名 symbol 的 section、value、info、visibility 變異、重複定義、缺 leaf、缺 extern、無 PIC。預期 ValueError 必須精確匹配指定 guard 訊息；無 PIC 由 PIC relocation guard 拒絕。

## 實測

`run-04/results.json`：C 和 C++ 全部通過，原始來源 SHA-256 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`，BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，兩者 witness 均為 `17150020034595563335a0008280`。`run-01` 初次測試錯把虛擬地址當 BIN 偏移而被 14-byte guard 拒絕；修正減去映像基址後，`run-02`、`run-03`、`run-04` 通過，後兩次增加檢查。工具鏈本身未被上述 source guard 認證。

本次審查修正的 `run-review-20261103-final/results.json`：C/C++ 正負測試均通過；leaf 快照 SHA-256 `9011f780da9a96f71e486a46bfa89e0f92f3f93e2197c21d92a5760ccbb58200`。正確地址 bytes 為 `17150020034595563335a0008280`，錯地址為 `171500200345a5563335a0008280`。前述舊 run 保留原狀，另一個新 run `run-review-20261103` 是加入匿名 symbol 負例之前的中間執行。

## 重播

從 repo 根目錄執行，`run-N` 必須是本目錄尚不存在的直接子目錄：

```powershell
python -B experiments/v4160-a968-pic-split/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-a968-pic-split/run-N
```

本次使用 Android NDK 27.1.12297006 的 clang 18.0.2 和 LLD 18.0.2；工具鏈及其依賴未經 hash 認證，其他版本不保證產生相同結果。每次先在新 run 以獨占建立方式快照 `leaf.c`，所有 leaf 編譯（包括無 PIC）均讀該快照，記錄 SHA-256 並於每次編譯前後檢查。假設工作目錄、來源、快照、參考檔、metadata、工具鏈可信且執行期間無並行修改；這不是防篡改鎖，也無法排除編譯期間短暫改動後還原。不同 run 可使用不同目錄，但共享輸入及工具鏈仍須保持穩定。輸出為診斷物件，不可刷寫。
