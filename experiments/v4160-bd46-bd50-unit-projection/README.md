# BD46 / BD50：保守 ET_REL projection（目前不通過）

**本機實測驗證器仍非零，不是 split proof。** 原與 split 的 C11、C++17 均確實編譯，但物件含非空 `.llvm_addrsig`（原 33 bytes、split 31 bytes），它是聯結到 `.symtab` 的符號索引資料。本驗證器目前只支持空 addrsig，不猜測如何投影非空資料；兩種語言均報 `unsupported addrsig`。沒有用舊 probe 的 `differences()` 或其差異清單作成功依據。測試通過不意味真實 projection 已通過。

## 做法與限制

- 從固定 SHA-256 的原 source 一次讀取，精確刪去兩段唯一的完整定義；source manifest、build manifest、原 profile spec、repository ELF reader、Clang 和 `stdint.h` 均核對固定 hash，manifest/profile 也互相核對。各輸入 pin 在 `probe.py`。reader 以已驗 hash 的同一組 bytes 載入；各暫存 ELF 讀取一次，同一快照用於 hash 與解析。編譯失敗必定非零，四次編譯全部嘗試；都成功且兩語言 projection 都通過才返回零。原 profile 使用 `-Oz`；下方 `-O` 指 Python 最佳化而非更改編譯 flags。
- 兩個 leaf section 的 type、flags、address、size、link、info、alignment、entry size 和原始 bytes 皆固定；原各唯一 GLOBAL FUNC、size 10、正確 section，split 各唯一 GLOBAL UND NOTYPE、size 0。原 leaf 每個只允許其 FUNC 和一個有效未引用 `$x.N`。所有三條 incoming 精確核對 owner/offset/type/addend/target 多重集及兩側 target 完整屬性；其餘 25 條及整體 RELA 序列按完整 symbol 屬性比較。
- 只有完整匹配 `$x.[0-9]+` / `$d.[0-9]+` 且 local、NOTYPE、default visibility、size 0、owner 和 offset 有效、無 relocation 引用者才抹去數字；kind、owner、offset、其他屬性及多重性保留。其他 symbols 用完整屬性多重集比較；STT_FILE 只允許相應編譯的 `original.c` 或 `split.c`。保留 section 的順序、metadata 和內容比較；對 symbol/string/RELA table 以解析後資料和已檢查的連結關係比較，不把它們當原始 bytes 相等。拒絕 LINK_ORDER、GROUP、未知 section 類型、未知 flags、無法支持的連結、非空 addrsig 和未知 relocation；如無法讀取則 fail closed。
- 測試使用本次實編的物件，僅在記憶體把兩側 addrsig 的 size 設為零以構造 **synthetic 支持案例**，再逐項變異；這不是對實際非空 addrsig 的證明。覆蓋各 incoming 兩側每個欄位、target 屬性、兩 leaf bytes/metadata、mapping 參照及屬性、額外 symbol、RELA 順序/類型、section link/info/flags、各語言與各 form 的編譯失敗，以及空測試套件非零。正常與 `-O` 測試各 10 項通過（含多個 subtests）。
- 暫存檔在 `TemporaryDirectory` 並清理；不修改原 source、其他實驗或 git；不連網、安裝、執行或模擬 target。假定本機工具及其依賴不被並行替換；固定執行檔和 `stdint.h` hash 不等於固定所有 Clang 動態依賴、OS 或 Python，也不證供應鏈。

## 重播（Windows，repo 根目錄）

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd46-bd50-unit-projection/probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd46-bd50-unit-projection/probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd46-bd50-unit-projection/test_probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd46-bd50-unit-projection/test_probe.py
```

實測前兩條均 exit 1（非空 addrsig），後兩條均 exit 0。當前不支持的結構須先獨立設計、核對語義與負例，不能只刪除資料或將差異列為允許項。

即使未來通過，這也只是保守的 ET_REL projection，不證函式語義、ABI、行為、完整 firmware 或候選整合；沒有引入、編譯或宣稱整合兩個 candidate。
