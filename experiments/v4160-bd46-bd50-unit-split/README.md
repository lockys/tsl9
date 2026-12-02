# BD46 / BD50 單元拆分：未完成的離線觀察

**不是完成的 split proof，也不是可供接入的候選。** `probe.py` 無論觀察成功與否均返回非零；`observations.json` 永遠是 `passed: false`。此目錄只保留有界分析，沒有排除目前未能批准的 symbol 或 relocation 差異來宣稱成功。未更改正式 source、其他實驗、worktree 或 git。

## 已做

- 原 `src/native/receive/record_continuations.c` 自身仍包含大量 inline asm；本實驗只在記憶體中從讀取一次且 hash 固定的原始 bytes，各移除一次完整、精確的 BD46/BD50 定義，寫入實驗目錄內的副本。來源、原始 source manifest、build manifest、原 profile spec 和 ELF reader 各自固定完整 SHA-256；manifest 及 spec 的原 unit、profile 和 flags 互相核對，沒有為本實驗臨時改寫 flags。原 source hash `8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e`，split `4e4598c12a9aef3292b0e7f88dcf8e113b433100565894ad8cc58b89c372f08a`。
- 使用 tool-index 原路徑 Clang，執行前校驗 hash `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` 及 spec 中的 `stdint.h` hash。使用 `queue-consumer-a0-a5` 原 profile，C11/C++17 原單元及 split 均離線編譯；normal 與 Python `-O` 均有實際編譯，產物分別在 `normal-02/`、`optimized-02/`。完整命令和實際 flags 在各自 `observations.json`。工具依賴、OS、Python、全部 compiler headers 未全固定；hash 不證供應鏈或可信時間，假設工具不被並行替換。
- 既有 ELF reader bytes 讀一次、hash `2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15` 核對後執行，分析受控 ET_REL 而非惡意 ELF。31 retained FUNC 的 symbol 屬性和 raw bytes、32 retained SHF_ALLOC sections 的 type/flags/address/size/alignment/entry-size/bytes 相等；不把非 alloc section 全體 bytes、ELF header 或完整 object 當成相等。限定 28 條 RELA 的符號索引、owner、addend、類型與 offset；未知 relocation 類型和超出 section 的完整 relocation width 拒絕。RELA 和所有 symbol 的差集原樣列出，**沒有把差集當成已批准**。

## 具體差異（兩種語言、兩種 Python 模式一致）

移除的兩個 section 都是 PROGBITS、flags 6、alignment 2、size 10：

| section | 原 bytes |
|---|---|
| `.text.tsl9_record_helpers_provider_bd46` | `170500201305b51c8280` |
| `.text.tsl9_record_helpers_provider_bd50` | `170500201305051c8280` |

原有兩個 global FUNC（各 size 10）在 split 變成 global UND NOTYPE（size 0）。三筆 `R_RISCV_JAL` type 17、addend 0 的 incoming reloc 位置未變，但 target symbol 的上述屬性改變：`ee58` section offset 8 → BD50、`ee9a` section offset 4 → BD50、`ef5c` section offset 0 → BD46。兩側 RELA 均 28 筆；沒有丟棄這三筆。另有編譯器 `$x.N` / `$d.N` mapping symbol 名稱重編號：原 78 個 symbol、split 76 個；詳細所有變動保留在 JSON，尚未作特別正規化或證明其可接受性。原/split 的 `STT_FILE` 檔名僅限 `original.c` 和 `split.c` 正規化成 `<source>`。

## 重播及測試限制

Windows、本機 tool-index 的 Python；從 repo 根目錄執行，輸出名稱必須是本實驗下不存在的新單一目錄：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd46-bd50-unit-split/probe.py my-normal
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd46-bd50-unit-split/probe.py my-optimized
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd46-bd50-unit-split/test_probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd46-bd50-unit-split/test_probe.py
```

前兩條**預期非零**，不構成完整 proof replay；部分失敗可能留有部分輸出。後兩條各 7 項通過，測試以 `normal-01/` 實際物件解析後在記憶體中變異：缺失/多餘 section、變更 bytes、雙側空 inventory、FUNC symbol、過寬 relocation、source hash，以及其他 symbol/relocation 差異須被記錄。這不是完整 synthetic ELF 測試：對一般 symbol 和非目標 relocation 的變異目前只是報告差集，尚未實作逐項 fail-closed 差異政策；也未測 C 或 C++ 任一編譯失敗的矩陣、所有 required 負例，測試通過不是 proof 通過。

## 明確未驗

兩份既有純 C `candidate.c` 尚未在本實驗編譯，未做 `lld -r --no-relax`、full exact partial/final isolated link、BIN target pin/undefined 數量分類、原 BIN 相等、錯誤位址 witness 或完整 synthetic 負例。`0x2000bf11` / `0x2000bf10` 即使未來用作 ABS witness，也只是測試假設，不代表真實 data owner。亦未證 ABI、runtime、整機純 C、完整固件或實際硬體行為；未連網、安裝、執行/模擬或燒錄 target。
