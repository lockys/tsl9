# B0B0 decoded reference link — 離線診斷

這是 reference-only selected-window 診斷，**不是正式整合或完整 firmware**。連結仍使用 19 個人工提供的 `--defsym` ABS witness，不提供 provider code/data。18 個值來自 pinned raw BIN、按 spec 列出的 sites 解碼所得 `result.external_targets[name].address`，而非直接把 spec `target_PC` 當地址；舊 replay 的 spec-derived 值逐名與其比較，只用於一致性檢查。第 19 個 `destination` 仍由舊 replay 從相同原 BIN 的 b0b0 AUIPC/SB/return 計算，得到 `0x2000beeb`；禁止 destination 進入 external 名單、地址碰撞或缺失/多出名稱。

解碼器只驗 spec 列出的 51 controls、11 AUIPC/ADDI pairs，不證完整 CFG、未列出的參考或間接呼叫。八個連續區段組的首個指令邊界 `a6aa`, `b0b0`, `b572`, `b594`, `de82`, `ef76`, `f47e`, `18218` 是**未獨立證實的假設**；其餘邊界依此向前走訪。結果不證 provider function/data、ownership、ABI、行為或整機純 C。BIN 身分 hash 不證其來源。

## Pin 與操作

- 原本機 reference-link `experiments/v4160-b0b0-combined-reference-link/verify.py` SHA-256 `31dd22ea5252bdbc3b631a32a94a297cd0ef0d1cc77fb67a49f10f6be3fddf3c`；不符即停止，不執行其 bytes。靜態解碼器 `experiments/v4160-record-helper-reference-targets/verify.py` SHA-256 `53da1b9827c055d9c0f4e078aa26bab279146c659868a797f925a36b58b99b65`。兩者都讀一次、驗 hash 後執行同一 bytes，並非 import 時再讀檔。
- 解碼器驗 spec SHA-256 `f658349a73f7b246cbb037fc32185afbd12773cf2fa1f924eafbf6687a081d44`、原 BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`（76800 bytes，base `0x8000`）；同一不可變 spec/BIN 快照亦供 layout、舊 witness 與逐 byte 比對。解碼器會拒絕重複 JSON key、undefined/target 重名、引用衝突和地址碰撞。
- strict `b064147def4b10a016108c834174720572708a9ac11941863c32502827cfb1c1`，partial `06ab4325eedafdb07524d649e06fbe6a95297f2b78636b5f29b5502005f3f33f`，split `f7675ad917980ed87cc69ba3c19e486d55698d23d4b86f854078803df8a4adb2`，layout、comment/RELA guards、flags、ELF parser、leaf 沿既有 exact SHA pins 核驗；載入 Python 均執行剛驗證的 bytes。guards 也在啟動工具前核驗。manifest 驗相關欄位而非全檔 hash。上述 reference replay 及多個依賴尚未提交，**clean main 不可重播**；參考相鄰實驗 README 的完整依賴及 parser 邊界。
- Clang SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`、LLD `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`，每次執行前後核驗；編譯器 resource headers（包含 `stdint.h`）及其依賴、工具 DLL、Python runtime 和系統環境均未 pin。這些是供應鏈與 TOCTOU 限制，hash 不消除 TOCTOU，不能稱為完整環境固定；臨時目錄不是安全沙箱。
- 自行 prepare 輸入，呼叫未修改的 `run_mode`，不 patch 既有程式或全域環境。原 `run_mode` 印出「18 spec target_PC ... not independently decoded」是它的歷史固定文字；**本次傳入的 witness 已由本 wrapper 解碼並比較**，啟動時另有提示。C11、C++17 各自編譯 original/split/leaf、執行 3 次 partial link 與 selected-facts 比較，再 final link。原 bounded ELF gate 在 parser 前檢查快照，final 核驗 entry=0、無 PT_LOAD、symbols、section 形狀，68 sections 與 BIN 的 910 bytes 逐 byte 比對；不代表一般 ELF 認證。
- 臨時 source/object/script/ELF 都在此新目錄的唯一 `TemporaryDirectory` 中，結束清理；不執行、載入、燒錄或模擬 ELF，不使用硬體，不安裝、不連網。工具程序取得精簡的 subprocess 環境，沒有改動外部環境。

## 本次實測

使用下方 Python `-I -S -B`，synthetic tests normal 與 `-O` **各 16 tests OK**；覆蓋缺少/重名/增加/修改 target、舊值不一致、destination 名稱與地址碰撞、惡意型別及值、hash mismatch 不執行、單次讀取快照，以及 witness 與模擬 `run_mode` handoff 均保留 decoder 的整數物件，而非數值相等但不同物件的 spec 值。物件身分測試是程式接線檢驗，不是一般語義證明。這些測試自包含、不讀舊 verifier/BIN、不啟動工具；duplicate ledger 在 dict 轉換後以缺少的名稱拒絕，不聲稱 dict 能保存重複 key。真實重播另外使用原 pinned verifier 的檢查。

實際離線 Clang/LLD 重播退出 0，C11/C++17 的 original、split、leaf 各成功編譯；兩模式 partial selected facts 通過，final linker 均 exit 0、stdout/stderr 空，entry=0、無 PT_LOAD；各 68 sections：**matched 910、mismatched 0、missing 0**。最終暫存檔已清理。此觀察不是 provider 或整機等價證明。

## 執行（repo root，PowerShell）

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
$clang = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe'
$lld = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe'
& $py -I -S -B experiments/v4160-b0b0-decoded-reference-link/test_verify.py
& $py -I -S -B -O experiments/v4160-b0b0-decoded-reference-link/test_verify.py
& $py -I -S -B experiments/v4160-b0b0-decoded-reference-link/verify.py --clang $clang --lld $lld
```
