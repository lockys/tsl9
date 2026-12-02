# BD46 / BD50：addrsig 與 partial relink 離線探索

**不是重連等價證明。** `probe.py` 無論資料收集是否完成，均輸出 `passed: false` 並退出 1；工具、hash、結構或解析有問題亦保持失敗。`complete: true` 僅表示本次觀察資料已收集，並非允許任何區段相等、驗證成功或產品可用。未執行、模擬或燒錄 target，未安裝、連網或接觸硬體；只執行本機 host Python、Clang 與 ld.lld。

## 操作與資料

固定 hash 載入前一版 projection，沿其完整來源、manifest、build manifest、spec、reader、Clang、stdint 檢查和精確刪除兩段 source 的方法；原 unit 的 C11/C++17 旗標使用其原 profile，沒有為此實驗修改原 profile。兩個已提交的純 C candidate 各自核對既有來源 hash，並按各自 verifier 所列相同 candidate flags 編譯兩種語言；candidate verifier 亦固定 hash。所有旗標及每次真實命令、工具版本、輸出和 hash 見各次 `report.json`。`-O` 是 **Python** 的優化，非替換編譯器 `-Oz`。

每種語言各產生原、split、兩 leaf 共四個 ET_REL；分別以 `ld.lld -r --no-relax` 連結原 unit，和 split + bd46 + bd50。第二個 link 的獨立 script 僅把兩個輸入 `.leaf` 定向到 `.text.candidate_bd46` / `.text.candidate_bd50`；檢查兩名存在且無剩餘 `.leaf`，不修改 candidate source。檔案均在全新實驗子目錄，拒絕覆寫舊結果。來源快照、split、script、六個物件均保留。每個物件的 JSON 詳列所有 section metadata 和原始 bytes（NOBITS 明示無檔案 bytes）、所有原始 symbol、每一筆 RELA 和完整目標 symbol、ELF header、program headers、addrsig metadata/raw bytes/逐項 ULEB index 及本地 reader symbol。`full.diff` 是兩個 linked 完整 JSON 的未正規化 unified diff；不刪掉 mapping symbols、section tables、relocations 或任何非 alloc 資料。各物件和 JSON/diff 均有 SHA-256；source、spec、reader、工具及 script 的 hash 見報告。原 ELF bytes 也完整保留，供查核 padding 和未解讀欄位。

本地固定 reader 僅接受 little-endian ELF32 RISC-V，檢查識別、表邊界及索引；本 probe 要求 ET_REL、entry 0、無 program headers、唯一 symtab、不接受 REL/DYNSYM/RELR。addrsig 使用有界 ULEB32（最多五 bytes），拒絕截斷、溢位和超出 symbols 的索引。這是受限資料解析，不是任意 ELF 的安全審查。符號表和 relocation 由固定 reader 解析；未對資料做等價正規化。

## 本機結果

`normal4/`、`optimized4/` 為完成收集的兩次真實 replay，皆 `complete: true, passed: false`、exit 1。每次 C11 和 C++17 的計數如下（兩次收據列出獨立 object hash）：

| ET_REL | sections | symbols | RELA | addrsig ULEB 項數 |
|---|---:|---:|---:|---:|
| 原 unit | 61 | 78 | 28 | 33 |
| split | 59 | 76 | 28 | 31 |
| bd46 / bd50 各自 | 10 | 8 | 2 | 2 |
| 原 unit partial link | 62 | 114 | 28 | 33 |
| split + 兩 leaf partial link | 64 | 124 | 32 | 35 |

原始 unit addrsig 類型 `0x6fff4c03`、flags `0x80000000`，link 指向本身 symtab；33 bytes 的首兩項指向 bd46、bd50；split 有 31 bytes。兩 candidate 各 `0607`，分別指向自身 provider 和 undefined `record_flag_bd46` / `record_flag_bd50`。但 **不能假設這補回原 leaf 的 addrsig**：本機 LLD 18.0.2 的兩個 partial link 輸出 `.llvm_addrsig` 的 `sh_link` 都是 **0**；bytes 看起來分別是原 unit 的 33 bytes，及 split 31 bytes 後接 `06070607`，沒有宣稱這是正確跨單元重映射。JSON 對 link=0 僅為診斷而以唯一輸出 symtab 做「暫定索引」列舉，並明示不是由 sh_link 建立的語義連結；例如 split-linked 的尾部 6、7 暫定對到輸出 mapping symbols，而非 candidate 本來的 provider/flag。不得把這些暫定名稱作為實際 addrsig 意義或宣稱其保真。

三筆 incoming RELA 在兩個 linked 物件中均可見：`ee58+8 -> bd50`、`ee9a+4 -> bd50`、`ef5c+0 -> bd46`，均 type 17、addend 0；split 時目標 undefined，partial link 後指到 candidate sections。其餘 retained relocs 也全部逐筆保留；候選各有 HI20/LO12 配對，HI20 指向對應尚未定義 flag。並未證明 retained/incoming reloc 的語義、重排、最終配置或 runtime 行為；差異應查看完整清單，不能只憑計數判等。

仍待解：候選純 C pointer-return 與原 inline-asm leaf 的呼叫/回傳 ABI、暫存器使用、原來固定寄存器 profile 和跨單元呼叫是否兼容；undefined data flag 的 owner/地址及最終 relocation 求值；所有 retained 和 incoming reloc 的目標、順序及語義；以及 LLD partial link 的 addrsig `sh_link=0`、串接與 symbol-index 跨單元重映射對後續 linker/ICF 的實際含義。沒有做最終 executable link 或 firmware 證明。也不推論任何 section 的相等。

## 測試與重播

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd46-bd50-addrsig-relink/probe.py fresh-normal
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd46-bd50-addrsig-relink/probe.py fresh-optimized
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd46-bd50-addrsig-relink/test_probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd46-bd50-addrsig-relink/test_probe.py
```

兩次測試各 4 項通過；每次都真正編譯及 partial link C11/C++17，並確認 probe 非零且 `passed=false`。合成測試涵蓋正常多 byte ULEB、索引越界、截斷、溢位、錯誤 symbol index、hash 資料異動；另修改實編物件的 addrsig 資料測試越界和截斷，修改 object bytes 驗證 pin 拒絕。這些測試本身通過不代表 relink 等價。`normal/`、`optimized/` 是先前工具上限過小而 fail 的收據；`normal2/`、`optimized2/` 為載入前一版腳本時缺 `__file__` 的失敗收據；`normal3/`、`optimized3/` 因當時未允許觀察 link=0 而失敗，均保留不覆寫。所有讀取/工具使用假定沒有並行替換；可執行檔 hash 不保證其動態依賴、OS 或供應鏈。
