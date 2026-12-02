# BD46 / BD50：直接 `.llvm_addrsig` 差異觀察

這是**限定於兩個新編譯 ET_REL 中 addrsig 的觀察**，不是 split 正確性、函式行為、ABI、linker/ICF 語義或整體等價 proof。沒有連結、執行、模擬或燒錄 target，沒有安裝或連網。無 CI。

## 本機實測

`observed-normal.txt` 和 `observed-optimized.txt` 是**先前版本的歷史記錄**，當時尚未加入 `--no-default-config`，使用本地 reader 副本；保留原檔，不冒稱為新版本 log。其完整 stdout 包含所有輸入 hash、profile/flags、四個編譯命令、實際 include trace 與 ELF hash，C11/C++17 原/split 的 addrsig、symtab metadata、null symbol 原始 bytes、解碼 index 和 canonical identity/section provenance、兩個 leaf symbol 和原始 leaf bytes。命令中的 temp 路徑僅是該次記錄。修訂後本機以 normal/-O 各自 fresh 重播，均 exit 0；每次兩種語言皆有下表結果，ELF hash 與先前相同：

| | original | split |
|---|---|---|
| 項數 | 33 | 31 |
| bytes | `292a2b2c2e3031323435363338393a3c3e3f3b404243454446484a494b47414c4d` | `27282a2c2d2e3032332f353637393b3c383d3f4042414345474648443e4a4b` |
| section link | 60，本物件 `.symtab` | 58，本物件 `.symtab` |
| 本次 C/C++ ELF SHA-256 | `93b44375739aea2e64f42ff6c9cd87e9bcb2633ac92e098eab8c09d1952ebd3f` | `3fe3a5f25c7738bd5a10958244f54e160c8565378aecdb44a07b78c7c0921f7f` |

表內 ELF hash 與 addrsig raw bytes 是本次觀察，**不是 pin 或重播時必須相同的值**；相同結果也不證整體等價。原 entries 頭兩個依序為 BD46、BD50，後 31 個的 canonical symbol identity 和順序與 split 的完整 31 個一致；兩側各自的索引不同，**不是原始 bytes 相等**。原兩者均為定義於對應 `.text.<name>` 的 GLOBAL FUNC、size 10，section bytes 分別 `170500201305b51c8280`、`170500201305051c8280`。split 中同名 symbol 實際為 GLOBAL **UND NOTYPE**（`info=0x10`），不是原本的 defined FUNC；本次沒有觀察到 UND FUNC。測試把它改為 UND FUNC 也會拒絕，不能把 undefined subject 當成原 FUNC 或把兩者混同。

## 邊界及方法

- 使用 repository 中固定 hash 的正式 `src/native/receive/record_continuations.c`、`src/source-manifest.json`、`src/source-build-manifest.json`、`experiments/tsl9-record-continuations/spec-v1.json`；直接使用 `experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py`，明確核對 `spec['reader'] == READER` 及 spec 所列 hash，不使用本目錄的副本。不載入其他實驗腳本、歷史 ELF 或預先編譯的物件。每次正式 source 只讀取一次並 hash，同一 bytes 衍生 original 和精確各一次完整刪除兩個函式的 split；manifest 項及 profile/flags 逐一核對。pinned spec 的 33 個 region 名稱及順序也核對明列常數，並非任意 symbol 名稱放行。
- 固定 Clang executable 和其 `lib/clang/18/include/stdint.h` 的 SHA-256；以 source 原 profile 的 `-Oz` 等完整旗標、C11/C++17 各編譯 original/split。`-H` 和 `--no-default-config` 均是**此觀察工具額外加入的 flags**，並非來源 manifest 的原始 profile；前者取得 include trace，後者抑制 Clang 預設 config。測試核對各次 `compile_pair` 的完整 argv 與順序。不加會改 profile 的 `-nostdinc`/`-isystem`；每次**實際編譯**的 include trace 必須恰為 pinned 的 `stdint.h` 一個路徑，並重新核對 hash，缺失、額外 include 或路徑不符均拒絕。本機四次 trace 均為 `C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/lib/clang/18/include/stdint.h`，hash `7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34`；加入 `-H` 的四個 object hash 與先前記錄相同（此為本機對照而非 pin）。四次都嘗試，任何失敗或檢查不符均非零。物件各只讀一次，同一 bytes 同時 hash 和交給已驗 hash 的 reader 解析。
- 預設 config 的實測：測試在暫存受控目錄複製並 hash 核對 Clang（約 127 MB）及 pinned `stdint.h`，不修改正式 exe 或工具目錄。此測試僅為複製 Clang 的子程序構建 PATH，以**原安裝 Clang 的 bin** 為首，其後只放 Windows 系統目錄；不修改父程序或永久環境。先以複製工具編譯四個基準物件，且未建立 cfg 時移除 `--no-default-config` 的四次編譯也成功並逐 byte 相同，再在其 `bin/clang.cfg` 寫入 `--definitely-invalid-clang-option`。以同一四個 argv 僅移除 `--no-default-config` 時，四次皆因該 flag 失敗，證明該 cfg 確實被讀取；保留它時四次編譯成功，並與無 cfg 的四個物件逐 byte 相同，也與正式工具的四個基準物件相同。此對照只證明本機此 config/工具/環境，不排除其他依賴或競態。
- 使用者回報原版本四次複製編譯失敗；先前 README 的 normal/-O 測試通過是**先前執行環境的記錄**，不是使用者那次失敗的結果。本次以 PowerShell 系統目錄 PATH 重現：四個子程序均 returncode `3221225781`（`0xC0000135`，Windows DLL 載入失敗狀態），stdout/stderr 均空；整套測試 exit 1，其餘 17 項通過。`checked_run` 現在在失敗時明示十進位及 32-bit 十六進位 exit code 和分開的 stdout/stderr。
- 獨立暫存最小對照：僅複製 clang、系統目錄 PATH 下執行 `--no-default-config --version` 得同一 `0xC0000135`；僅再複製原 bin 中 `libwinpthread-1.dll` 後 exit 0，該 DLL 當次 SHA-256 為 `5348f65f2c9803b250389dfb3844f36bcb2edc419dbf1cd80bd1f1f9207675fa`。這支持該 DLL 是本機缺失原因，不證明其他系統沒有其他依賴；測試實際採用上述 PATH 方法，**不複製或固定 DLL hash**。原 bin 及其動態依賴、Windows loader 搜尋順序、OS 和並行替換均未固定；`BD46_CLANG` 指定的安裝目錄仍需提供可用 runtime。
- 子程序環境清除 `CPATH`、`C_INCLUDE_PATH`、`CPLUS_INCLUDE_PATH`、`OBJC_INCLUDE_PATH`、`OBJCPLUS_INCLUDE_PATH`、`COMPILER_PATH`、`LIBRARY_PATH`、`GCC_EXEC_PREFIX`、`SDKROOT`、`INCLUDE`、`CCC_OVERRIDE_OPTIONS`、`CLANG_CONFIG_FILE_SYSTEM_DIR`、`CLANG_CONFIG_FILE_USER_DIR`、`DEPENDENCIES_OUTPUT`、`SUNPRO_DEPENDENCIES`；一般編譯保留 `PATH`、`SYSTEMROOT` 等正常執行環境，TEMP/TMP/TMPDIR 指向暫存目錄；複製工具的 cfg 測試 PATH 例外如上。污染測試將上述變數指向含 `#error` 的假 `stdint.h`，fresh 四個編譯產物與未污染的四個 bytes 完全相同。這不等於封閉所有 OS、工具依賴及並行替換風險。
- 每邊都必須 ET_REL、唯一 `.symtab` 及唯一同時匹配名稱/類型的 `.llvm_addrsig`：type `0x6fff4c03`、flags `0x80000000`、link 指向自己的 symtab、info 0、align 1、entsize 0；兩邊同時缺失或改名改型不會通過。address 0。symtab 要求 flags/address 0、align 4、entsize 16、size、entry indices 和 local/global boundary；null symbol 全部欄位（包含原始 `st_name`）均為零，原始 16 bytes 也記錄。
- 按 section size 的完整 payload 解碼，拒絕截斷、超過 32 位、非最短 ULEB、0 或超出 symbol table 的 index。**32-bit ULEB 是此驗證器的解讀假設，不是格式規範聲明**；目前四個實測 payload 的每個 entry 都是單 byte。測試也涵蓋多 byte 假設解碼，不據此聲稱規範。
- 每個 subject 要求 GLOBAL FUNC、唯一名稱、defined section `.text.<symbol>`、相符的 symbol/section size 和完整 extent；canonical identity 保留 name、value、size、info、other 以及 section 名稱、type、flags、address、size、alignment、entsize、link、info（兩者對受控函式 section 均要求 0），忽略會因刪除 section 而改變的數字 section index。要求原 33 項名稱精確按序為兩 leaf 加 split 31 項，且 31 個 retained canonical identities 逐項相同；重複不通過。這不比較其他 symbol、relocation、所有 section bytes 或 linker 行為。
- 固定檔案 hash 不保證 Clang 動態依賴、OS、Python 或供應鏈，亦假定讀取後至執行期間工具不被並行替換。pinned reader 是對受控 ELF 的有限 parser，不是惡意 ELF 的完備安全驗證器。輸入 pin、編譯或**所檢查的不變量**不符時非零；未 pin 的 object hash 或 raw addrsig bytes 不同本身不一定失敗，也不應視為反證 ABI。

## 遠端重播（Windows）

需要同 repository 固定內容、Python 3 和相同 hash 的 NDK Windows clang；無網路或安裝步驟。本機工作樹的 reader 在目前 HEAD 是未追蹤檔，但同 hash 的指定路徑存在於本機歷史提交 `04516d91`；重播必須確保該依賴及其他 pinned 輸入已存在，不能只憑本次三個檔案假設目前 HEAD 包含它們。可在不同的絕對位置指定 `BD46_CLANG`，其相對 `../lib/clang/18/include/stdint.h` 必須同樣 hash；預設路徑和所有 pin 在 `probe.py`。例如 PowerShell：

```powershell
$env:BD46_CLANG = 'C:\absolute\ndk\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe'
python -B experiments/v4160-bd46-bd50-addrsig-evidence/probe.py
python -B -O experiments/v4160-bd46-bd50-addrsig-evidence/probe.py
python -B experiments/v4160-bd46-bd50-addrsig-evidence/test_probe.py
python -B -O experiments/v4160-bd46-bd50-addrsig-evidence/test_probe.py
```

`-O` 僅指 Python 最佳化，不改編譯 flags。本次修正後以 PowerShell `-NoProfile`、PATH 限定為 `%SystemRoot%\System32;%SystemRoot%`，使用 `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe` 分別執行上述四個命令並檢查 `$LASTEXITCODE`：四個均 exit 0；測試 normal/-O 各 18 項通過（含多個 subtests），每套都 fresh 編譯。這是本次執行環境結果，不是使用者先前失敗那次的結果。既有 `test-normal.txt`、`test-optimized.txt` 是修訂前 16 項的歷史記錄，未覆寫；新 replay 結果未另存完整 log。測試包含真實預設 cfg 正負對照與四個產物逐 byte 比較、reader path 異變拒絕，以及 1–5 byte ULEB 邊界、各長度截斷、最大 u32、overflow、非最短、0/越界；精確 block missing/duplicate/mutated（隔離 hash）、真實 split、manifest 重複與 profile/flags，以及捕獲四次完整 argv 和注入逐次失敗；空 payload、ET_REL、header、local boundary、symtab/null symbol、subject link/info、addrsig metadata 的單側及雙側異變；污染 include 環境、CLI 未知參數、空測試套件、真正 compiler subprocess 失敗。測試不修改原檔，人工合成負例不等於 target 或真實觀察。
