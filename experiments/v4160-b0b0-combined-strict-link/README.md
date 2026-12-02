# B0B0 combined strict-link：臨時離線診斷

這是**選定 object** 的探索，不是完整 firmware link、正式 source C reconstruction、final BIN 或 ABI 證明。沒有執行生成的 ELF、目標程式、模擬、燒錄、硬體或網路；未安裝工具。若 raw linker 成功，它可能建立 PT_LOAD；此處僅靜態讀取結果，不執行或載入。

## 本機觀察（非通過認證）

原始紀錄保存在 [`replay-output.txt`](replay-output.txt)；修正後重播完整輸出包括兩個模式的 linker stderr、各 symbol 的 object relocation 數量及失敗原因，保存在新的 [`replay-output-2.txt`](replay-output-2.txt)，原紀錄未覆寫。兩模式 original/split/leaf 都實際編譯，三次 partial link 後現有 selected-facts compare 均通過。68 個非空 allocated input sections 符合名稱、大小上限、alignment 和對應 symbol 檢查。兩次以 68 個原址 `KEEP` section 的 strict final link 均退出 1。

兩個 combined object 的 19 個具名 SHN_UNDEF 與各 linker 報出的 undefined 名稱交集為全部 19 名（無 object-only 或 linker-only 名稱）；數量為 object RELA 筆數，不是假設的 linker 引用數或 provider 證據。然而 linker 對 `tsl9_callback_external_9124` 顯示 `>>> referenced 3 more times`，省略引用明細。兩次都報 diagnostic mismatch，整體退出 **1**。任何一次 strict link 非零都必定整體非零，即使名稱完全匹配、stderr 看起來格式完整也是如此。僅比對名稱；即使沒有截斷提示，linker 引用位置明細完整性仍然**未知**，不認證完整診斷等價。這也無法排除 unresolved 被修正後才顯現的其他 link faults。linker 的 `leaf.c` 參考標籤是其原始輸出，不推斷各函式來源。

## 依賴與邊界

- 必須存在本機前回合 `experiments/v4160-b0b0-partial-relink/verify.py`，SHA-256 `06ab4325eedafdb07524d649e06fbe6a95297f2b78636b5f29b5502005f3f33f`；此本機依賴及其 split/guard 依賴不能假定 clean main 上存在。本實驗不能聲稱 clean main 可重播。
- 執行的是雜湊通過的相同 Python bytes。該 verifier 再按其既有 hash pin 載入 split、comment guard；split 對 flags、ELF parser、RELA guard 按其 pin 載入。現有 manifest check 驗 source、origin、unit、profile 身分；manifest 全檔並未 pin。leaf、編譯 flags 和 leaf 額外 flags 均沿用前回合。
- layout verifier `experiments/v4160-record-helper-layout-map/verify.py` pin SHA-256 `4099afa2be9ec699119c5e67a31bdd75b0cd6017642889c1848b778bb4183b5c`；它驗 spec 路徑 `experiments/tsl9-record-helpers/spec-v1.json` 的精確 SHA-256 `f658349a73f7b246cbb037fc32185afbd12773cf2fa1f924eafbf6687a081d44`、source、image、每個窗口 hash、bounds、偶數邊界、size、suffix、重名和 overlap；本實驗另要求恰好 68 個 regions。spec 地址只作 section 佈局，不作外部符號 provider。
- Clang 與 lld 須為絕對路徑；每個 subprocess 前後核驗既有 pin，timeout 120 秒。資源、動態庫、系統環境未 pin，前後 hash 仍有 TOCTOU 風險；臨時目錄不是安全沙箱。
- `selected.ld` 每個 region 只放 `.text.<name> <start> : { KEEP(*(.text.<name>)) }`，沒有 `/DISCARD/`、符號賦值或 `--defsym`。最終 linker 使用 `--no-relax --error-limit=0 -T ... -e <target> combined.o`，沒有允許 undefined 的選項。`--error-limit=0` 僅移除錯誤數量上限，不是允許 undefined。沒有讀取 spec 內數值來定義缺失符號。
- 預先檢查非空 allocated section 必須恰好對應 regions、section size 不超過窗口、地址符合 section alignment，且每個 region symbol 唯一並位於 section 起點。不是聲稱窗口 padding 已有實體 bytes，也不是 final ELF 成功布局證明。`-r` / final 都使用 `--no-relax`。
- named SHN_UNDEF inventory 從 combined parser 的 symbol table 及逐筆 RELA 直接統計，包含零 relocation 的具名 undefined，拒絕重名與非表內 relocation symbol。失敗後印 linker stderr，並列出名稱交集與差集；額外診斷、可見截斷（包括 lld 的省略明細）、空引用位置、重複/不匹配均另報診斷錯誤。只比較名稱，無法從 stderr 證明 reference sites 已全部列出：完整行可能被無提示省略。無論診斷是否匹配，strict link 失敗皆令整體失敗。若 linker 意外成功，則靜態檢查 ET_EXEC、各 section 位置、named undefined 及剩餘 relocation；不稱 firmware 完成。
- Python `TemporaryDirectory` 清理所有中間 `.c`、`.o`、script 和任何 linker ELF，包括失敗路徑。未在此保留 final binary。`replay-output.txt` 是文字紀錄，包含當次已清除的暫存路徑。

## 執行命令與輸出

從 repo 根目錄，合成測試不呼叫工具、不讀 ELF：

```text
python -I -S -B experiments/v4160-b0b0-combined-strict-link/test_verify.py
python -I -S -B -O experiments/v4160-b0b0-combined-strict-link/test_verify.py
```

兩者各 `Ran 7 tests ... OK`，涵蓋 duplicate JSON key、region/section/symbol duplicates、overlap、bounds、alignment、section/symbol 形狀、script injection、undefined duplicates、重定位 identity、空 location、整筆 reference 靜默省略、錯誤、截斷及 hash pin。另以 mock 模擬兩模式 strict link 非零且名稱匹配，確認整個 `main()` 仍退出 1。這些是 synthetic tests，不代替真實 parser/linker 行為測試。

重播命令（不重導 stdout、不覆寫紀錄）：

```text
python -I -S -B experiments/v4160-b0b0-combined-strict-link/verify.py --clang "C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe" --lld "C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe"
```

修正後重播當次退出 1；完整輸出見 `replay-output-2.txt`。若要另存紀錄，請選新的路徑並使用獨佔建立，例如 Python `open(path, 'xb')` 後將 subprocess 的 stdout、stderr 指向該檔；若檔案已存在會失敗，不能使用 `>` 覆寫。暫存路徑每次不同。上述工具 EXE hash 分別為 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` 和 `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`。
