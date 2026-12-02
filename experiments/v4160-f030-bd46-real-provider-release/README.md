# F030 → BD46：真實 provider 的離線選區連結

這是依賴 repo 主樹固定輸入的 **selected-link 靜態實驗**，不是完整 firmware 建置。直接從完整 `record_helpers.c` 編譯 formal caller，從完整 `record_continuations.c` 編譯真實 BD46 provider；並非前次未發布的 verify/evidence，也沒有替代 provider、`--defsym` 或人工 ABS。兩種語言均使用 manifest 的 `queue-consumer-a0-a5` profile，額外加上 `--no-default-config`、`-nostdinc -isystem <temporary include> -H`，這些額外旗標不是 formal profile 的內容。LLD `--gc-sections --no-relax --discard-all` 以 F030 為 linker entry、依 relocation 保留 BD46，再 strict link。

核對 caller 真實 ET_REL 的 function value 為 0、section 為唯一的 8-byte executable PROGBITS，F030+4 `R_RISCV_JAL` 指向 info 為 global NOTYPE、other/value/size 為零的 undefined BD46；provider ET_REL 中 BD46 是自己 `.text.*` 的 GLOBAL FUNC、10 bytes，沒有其區內 relocation。final 符號為 section-defined GLOBAL FUNC、非 ABS；分開拒絕 named undefined 和所有非 local-FILE 類型的 ABS（包括空名），允許 info 恰為 local FILE 的 ABS；未驗證 FILE symbol 全部 metadata。檢查 final section 名稱 inventory（拒絕重名），並精確檢查兩個 alloc sections 的 type、flags、address、size；兩者均為 executable PROGBITS，所有 18 bytes 逐 byte 比對 BIN，並解碼 JAL target。其他 sections 的 metadata 並非逐項精確比對，另有 relocation/dynamic section、symtab 數量和 non-alloc executable 的限制。final ELF 的 header version、header size、section zero、section-name string table 和 symbol string table 類型另有有界檢查；`e_entry` 必須為 `0xf030`，且無 PT_LOAD，不執行它；這只是選區連結的 entry 欄位，不證實際 firmware 入口。`--discard-all` 清除本地 mapping symbols；不等於原始物件沒有其他 symbols。

本機 normal / Python `-O` 各 8 tests 通過；各次都真的跑 C11、C++17 編譯和連結，各得 `.caller` `23059400efc03fd1`、`.provider` `170500201305b51c8280`。每模式真的省略 provider、要求 LLD 非零且診斷該 undefined；另外測試錯 provider 原址、BIN byte 改變、實際編譯 ET_REL 的 relocation type 變異均拒絕。對真實 final ELF 的 symtab raw bytes 加入空名 ABS、具名 ABS、具名 undefined 均驗證由相應檢查拒絕；加入 FILE ABS 則通過完整檢查。將真實 final `.comment` 的 type 變更為 `SHT_DYNAMIC` 也遭拒絕；另以真實 final ELF 複本僅更改 `.provider` 的 section address，核對拒絕原因確為 section layout。將真實 final ELF 的 `e_entry` 分別改為 0 和 `0xbd46`，解析後確認變更生效，均須由 entry 檢查以指定原因拒絕。另改動真實 caller object 的 symbol value、section flags、section 名稱使其重複、provider reference 由 global 改為 weak，以及 final 中 global-FILE ABS、JAL（同步改比對 image 避免先被 byte guard 拒絕）、program header 的 PT_LOAD、header version/size、section zero、兩個 string table 的類型，解析後確認變異並由指定 guard 拒絕。未支援的命令列參數在讀取輸入及啟動工具前拒絕。測試逐一改動複本中的每個固定輸入，確認 hash 拒絕且不輸出成功結果；加入額外檔案及目錄後重播仍成功；此測試不攔截所有額外路徑的讀取，因此不證明它們未被讀取。測試建立 timestamp/size 與 source 相符、含副作用標記的 stale pyc，先以正常 import 正向驗證該 cache 確實會執行，再確認 verifier 成功且不觸發；另於 hash 後替換磁碟上的 parser source，確認真實重播使用已核對的 immutable bytes。給 verifier 非空 stdin，並檢查工具 subprocess 的 stdin 設為 DEVNULL。另在暫存 clone 複製已核對的 clang、bin DLL 和已核對的 `stdint.h`（不是整棵 resource include tree），清空 PATH，分別在 clone 的 driver 目錄放置 synthetic `riscv32-unknown-unknown-elf-clang.cfg`（實際正規化 target + driver）及 `clang.cfg`（driver）；C/C++ 各自做自動搜尋對照。真實 `-###` 輸出分別包含 `Configuration file: <clone>/bin/riscv32-unknown-unknown-elf-clang.cfg` 或 `Configuration file: <clone>/bin/clang.cfg`；未帶 flag 的真實編譯均非零且輸出 `error: synthetic config loaded`、不產生 object，帶 `--no-default-config` 均 exit 0、stderr 空且產生 object。測試另以靜態 call-site 檢查及攔截真實 subprocess 的 exact argv 確認 verifier 四次 clang 編譯帶該 flag。clone 使用實體複製、不修改 NDK；此結果只涵蓋所測 driver、target 與搜尋位置。沒有 target 執行、模擬、網路、Git 或安裝。

## 重播（Windows PowerShell）

需要下表的 repo 主樹檔案、Windows Python 3.9+ 標準庫、Android NDK 27.1.12297006 Windows x86-64 的 LLVM 工具及 resource header；無其他 repo 檔案、Python package 或網路依賴。設定 `TSL9_NDK_BIN` 為該 NDK 的 `toolchains/llvm/prebuilt/windows-x86_64/bin` **現有目錄**，依本機環境自行設定，不需寫入文件。此 pin 是 Windows build，其他平台的 binary 即使同版本也不會通過。相對路徑可用；若 NDK 與 repo 位於不同 Windows 磁碟，無法表示兩者間相對路徑，該相對路徑負例將跳過。

```powershell
python -I -B experiments/v4160-f030-bd46-real-provider-release/test_verify.py
python -I -B -O experiments/v4160-f030-bd46-real-provider-release/test_verify.py
python -I -B experiments/v4160-f030-bd46-real-provider-release/verify.py
python -I -B -O experiments/v4160-f030-bd46-real-provider-release/verify.py
```

每個命令分別確認 exit code；成功 verifier 會在所有檢查及臨時目錄清理後輸出 JSON（含 section inventory），失敗非零且不輸出成功 JSON。暫存檔只供本機編譯／解析，正常退出會清除。每次 tool timeout 120 秒，不是完整 sandbox 或整體 deadline。工具執行前後、複製到暫存 include 的 header 和原始 header 均 hash；`-nostdinc -H` 要求實際 include trace 恰好是複製的 `stdint.h`。本機 NDK、OS、繼承的 PATH 與動態載入環境須可信；Python、OS、DLL、環境與 tool resource 的其他部分未 pin，未盤點或釘住實際載入的 DLL。hash 不證來源可信、不能排除 TOCTOU 或惡意工具，parser 也不宣稱可安全處理任意敵意 ELF。

## 輸入與 pin

程式明列下表相對 repo 根目錄的固定輸入路徑，不需要本實驗 `inputs/`；額外檔案及 `__pycache__` 的測試不是全面檔案讀取監控。以下是發布所需的路徑與 SHA-256 pin；六項輸入的 Git blob 與 SHA-256 曾從 GitHub main commit `14cd3e4bc1042d19b70b56b4f309f5dfc9e8d70c` 核對，並搭配當時本機實驗檔在臨時目錄測試。該次測試時實驗工具尚未發布，因此該次不是公開樹完整重播。所有檔案 SHA-256 執行時核對，parser 核對後對同一 bytes 載入；manifest 驗證兩個正式 unit 身分與 hash、profile，spec 驗證 profile、caller range 與 relocation target。spec 所列其他歷史工具、evidence 與參考檔不是本實驗依賴。

| repo 必需路徑 | SHA-256 |
|---|---|
| `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` |
| `experiments/tsl9-record-helpers/spec-v1.json` | `f658349a73f7b246cbb037fc32185afbd12773cf2fa1f924eafbf6687a081d44` |
| `src/source-build-manifest.json` | `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739` |
| `src/native/receive/record_helpers.c` | `deebd11bf4d9f852eade96fb581004ae2edbbbc14e3fbd11c5811bcd64e9e2f6` |
| `src/native/receive/record_continuations.c` | `8f3e6bf141c89a8236e9eb075aa7d6af604c58e7ff8aec5b382462dd5a52d85e` |
| `analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py` | `00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141` |

固定工具 SHA-256：`clang.exe` `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`；`ld.lld.exe` `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`；`bin/../lib/clang/18/include/stdint.h` `7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34`。Clang 18.0.2，Windows NDK 27.1.12297006。測試自身與 verifier 是本目錄交付的 source，不以自身 hash 作信任根。

## 假設與盲區

BIN 假設 base `0x8000`，F030 位於 `0xf030..0xf038`，provider 位於 `0xbd46..0xbd50`，由本實驗 linker script 固定；原 PC-relative AUIPC 對應的 RAM 位置不代表資料 owner 已證。入口只是選取 GC root，不證 firmware 真實入口或整體 layout。GC 丟棄完整兩個 object 的其他 sections 和未解析引用，因此 final 沒有具名 undefined **只限選中子圖**，不代表其餘依賴解決、CFG 閉合或整機可連結。final 拒絕重複 section 名稱及兩個目標函數各自的重複符號，但不檢查其他符號名稱是否重複；未命名 undefined 不在拒絕範圍。所有 info 不等於 local FILE 的 ABS（包括無名）均拒絕，local-FILE 類型 ABS 允許，但未檢查其全部 metadata；實測以上 ABS 與具名 undefined 變異，未測所有重名或無名組合。正式 source owner 未改動：F030 主體仍是 inline assembly，BD46 含 inline assembly／寄存器綁定；這不是宣稱將正式 owner 換成純 C。private ABI、相鄰 fall-through、caller registers／stack 語意、RAM owner、行為與硬體執行均未證。
