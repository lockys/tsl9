# BD64 整合前盤點：未通過／不完整

**INCOMPLETE_FAIL_CLOSED**。這是離線診斷，不是正式整合、整體等價或硬體驗證。`probe.py` 故意以 1 結束；不要將編譯或測試成功解讀為整合成功。未更動正式 source/BIN，未連設備、連網或提交。

## 本次實測

以 `experiments/tsl9-record-continuations/spec-v1.json` 與 `src/source-build-manifest.json` 對上的 `queue-consumer-a0-a5` 原始 C11 / C++17 flags，各在系統暫存目錄新編 original、僅刪除 BD64 定義的 split、既有純 C leaf，以及真實 `action_dispatch.c` caller，八次編譯均 exit 0。原檔、候選、spec、reader、BIN、caller 及工具 hash 檢查見腳本；兩個 manifest 的雜湊列於 JSON 並核對 source entry/profile，但 manifest 本身沒有預設 hash pin。每次 temporary directory 結束即清除。`normal.json`、`optimized.json` 記錄本次觀察；argv 與工具輸出已脫敏，`.stderr` 為空。編譯未加入 medany 或更改正式 flags。

- 正式 profile 下 C 和 C++ leaf 的未連結 bytes 均為 `37050000034505008280`，對 data symbol 的 relocation 為 offset 0 type 26（HI20）、offset 4 type 27（LO12_I），addend 均 0。於 `0xbd64`、ABS witness `0x2000bf13` 用 `ld.lld --no-relax` 連結，得到 **`37c50020034535f18280`**，非參考 **`170500200345f51a8280`**；兩語言均被目標 bytes 檢查拒絕。這是使用正式 profile 的實際失敗，不以先前 medany 實驗取代。本次獨立 leaf 連結有 `_start` 缺失警告；並未驗證完整 ELF 的 section overlap、全部 symbol 或 loadability。
- BIN 假設 base `0x8000`，在 offset `0x3d64` 的 10 bytes 為上述參考值；原 AUIPC PC `0xbd64` 加 `0x20000000` 再加 `0x1af` 得 `0x2000bf13`。此 ABS 僅數值 witness，並非 RAM owner、實際內容或硬體地址的證明。候選函式名 `tsl9_get_bd64` 與原 provider 不同；本實驗沒有做 alias/重命名或完成 caller 連結。
- 從本次 JSON 人工以 section 名稱、size、bytes 比較：兩語言 original 有 34 個 allocated section、split 有 33 個，僅移除 `.text.tsl9_record_dispatch_provider_bd64`，其餘 33 個同名 section 的 size/bytes 相等（包含空 section）。這不是完整 metadata、順序或整個 ELF 相等的自動 gate。
- 原 BD64 是 defined GLOBAL FUNC、size 10；split 內未發現同名 symbol。各語言實際 caller 的 `.text.tsl9_record_dispatch_block_15e5a` offset 0 有指向原 provider 的 type 17 JAL relocation、addend 0。這是原始 source 編出的 object 證據，不是已連結 caller bytes 或所有 caller 的完整枚舉。
- original/split 的 `.llvm_addrsig` payload 分別 33 / 32 bytes，原始 payload 及 symtab link 見 JSON；**未解碼 index、未建立 canonical symbol identity 投影，也未驗證其語義等價**。只記錄 BD64/data 相關 symbol 和 relocation；未完成其他 symbol、所有 relocation 的有限投影及序列比較。因此即使修復 bytes 也不可宣稱通過。

## 負例與重播

`+0x1000` data witness `0x2000cf13` 的實際 link bytes 為 `37d50020034535f18280`，檢查依錯地址拒絕；這不是確認 relocation 語義的完整獨立驗證。缺候選的 link 沒有 input object，lld exit 1 `no input files`，**不是以真實 caller 證明未定義引用**。單元測試另外覆蓋缺/重複 BD64 定義、錯地址和錯 bytes；它們是局部負例，不等於完整 integration gate。

本次下列命令以 index 所列 Python 執行；兩次 probe 均按設計 exit 1，兩次 unittest 均 6 tests / exit 0。`-O` 是 Python 最佳化，不是變更 C profile。

```text
python -B experiments/v4160-bd64-integration-next/probe.py
python -B -O experiments/v4160-bd64-integration-next/probe.py
python -B experiments/v4160-bd64-integration-next/test_probe.py
python -B -O experiments/v4160-bd64-integration-next/test_probe.py
```

JSON 的 argv 以 `<tool>` 與 `<arg>` 代替所有原始參數；非空工具 stdout/stderr 一律為 `<redacted>`，空輸出保持空字串，頂層例外亦不公開原文。此保守作法避免未知路徑洩露，但不保留原始診斷文字。兩個 manifest 各讀取一次，解析及雜湊使用同一份 bytes。工具 hash 不驗證動態依賴、Python、OS、供應鏈、Clang config 或 include 搜尋；未做同時修改隔離。reader 僅適用本次受控 object，不保證處理任意惡意 ELF。未驗證 runtime ABI、間接 caller、整個 firmware、linker ICF 或實體行為。下一步需另行完成嚴格 section/symbol/relocation/addrsig 投影、真實 caller 的受控連結及有效缺候選負例，並解決正式 profile 的位置 bytes 失配；不能以診斷代替這些工作。
