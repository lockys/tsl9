# B0B0 + BD46 combined reference link（離線）

局部、不可載入的 selected-window 實驗，**不是完整 firmware**。C11/C++17 均保留原 `record_helpers` split + 純 C b0b0 selected-facts 對照；另編譯已提交的 `experiments/v4160-bd46-symbolic-c/candidate.c` 成真實 ET_REL，將其 `.leaf` 放在 `0xbd46`，**不是** `--defsym` 函式。鏈接使用 **18+1 個人工 ABS data/code witnesses**：其餘 17 個 external 加 b0b0 `destination=0x2000beeb`，再加新增 data witness `record_flag_bd46=0x2000bf11`。17 個 external 值來自 pinned BIN 的列舉 references 解碼，並與舊 spec-derived 值逐名交叉檢查；destination 由 b0b0 原指令解碼；flag 是人工選定值。這些都不是 owner 證據。

## 實作界線與檢查

不呼叫舊 `run_mode`：那條路會為全部 19 個原 witnesses 建 ABS，並不保留 bd46 section。本實驗自行 compile/partial-link、呼叫 pinned 舊 `q.compare` 檢查 selected facts，再以獨立 script 把 verified bd46 object 加入 final link。combined object 的 undefined inventory 必須正好是原 18 external 加 destination；最終 defsym 明確移除 bd46 並加入 flag。bd46 ET_REL 的 `.leaf`、全域 FUNC、HI20 到 undefined flag，以及 LO12_I 到本 section 的 HI20 local anchor、offset/type/addend 均由 pinned bd46 checker 核驗。

最終 ELF 檢查 entry=0、無 PT_LOAD、未解符號或 relocation；拒絕 REL、RELA、RELR、DYNSYM，並要求唯一常規 SYMTAB。其他 section type 並未被完整分類，這不是對任意 ELF 的安全認證。唯一 bd46 必須為 GLOBAL FUNC、非 ABS、指向 `.text.tsl9_record_helpers_provider_bd46`：PROGBITS、flags 6、address `0xbd46`、size 10。flag 必須唯一且是指定 ABS 值。最終全域符號清單須精確符合 68 個 selected 函式、bd46 與 19 個 witness。逐 byte 比較原 68 sections／910 bytes，以及 bd46 10 bytes；`0xf034` 的 resolved JAL 指令及解碼 target 也分別核對 BIN 和 `0xbd46`。

來源、guard、reader、spec、BIN 與工具沿各 pinned 檢查；Python 依賴先讀 bytes、SHA-256 比對後執行同一 bytes。b0b0 leaf 實際已檢查 bytes SHA-256 `87e2f32124ff79e6e034845c0edb9ed33dc9b3dc96a491cf46eab279433a8884`；bd46 來源 `candidate.c` SHA-256 `39d194961f6aba4d503a3fe122a9b312e372d5e45273a4871ccaaf425d29949f`；BIN 76800 bytes、base `0x8000`、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。同一 spec/BIN 快照用於 decoder、layout、witness、最終比對。Clang SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`；LLD `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`；每次呼叫工具前後驗 hash，所有輸出路徑均限定新臨時目錄，不覆寫第三方工具。臨時 object、script、ELF 僅離線使用，在本實驗下的臨時目錄產生並於結束清理。

本程式直接讀取原 BIN 時以 `read(76801)` 後要求精確 76800 bytes；產生的 object/ELF 在本程式讀取時以 `read(4194305)` 後限制最多 4 MiB，再把同一快照交給舊 parser/preflight。此上限不是完整資源沙箱：舊 replay 自己讀取的依賴、guard 和工具 hash 使用無界 `read_bytes`；本程式直接讀取的其他來源、spec、臨時 source 和 verifier 自身亦未有同等大小上限。工具的輸出檔寫入及 subprocess stdout/stderr 緩衝也不受這些讀取上限限制。

重要限制：舊 replay 及多個依賴尚未提交，**clean main 不能直接重播**。工具 resource headers（包括 `stdint.h`）、DLL、Python、OS 未 pin；hash 不是來源認證，也不防讀取/執行之間並行替換（TOCTOU）。receipt 中本 verifier 的 `verifier_file_observed_sha256` 僅是執行期間重新讀取路徑的檔案 hash，未 pin、未驗證，也不證明並行替換下正在執行的 bytes 身份。臨時目錄並非安全沙箱。只解碼 spec 列出的 reference，部分初始指令邊界是未獨立證實的假設；不證資料 owner、真實 ABI、完整 CFG、行為或整機純 C。沒有執行、模擬、燒錄 target 或操作硬體，沒有安裝或網路。

## Receipt 與本機驗證

stdout 在兩模式全部檢查通過、臨時目錄清理之後才輸出一個 JSON 物件（`schema=combined-bd46-replay-v1`、`passed=true`）；歷史逐行診斷與錯誤在 stderr。失敗不輸出成功 receipt，應同時檢查 exit code。每次 replay 的 receipt 來自該次編譯／連結所得實際 bytes 和 pinned parsers，不是預先保存的結果：`inputs.b0b0_leaf_sha256` 是實際通過 pin 的 leaf 快照 hash；`inputs.checked_dependencies` 記錄各 verifier、decoder、layout、兩個 parser、flags 和兩個 guard 的路徑及已成功比對的精確 pin。verifier/decoder/parser/flags 是比對後載入同一 bytes；guard 是事前讀取比對，舊比較程式執行 guard 時再讀取比對。這些欄位不代表未列出依賴已檢查。receipt 另包含其他輸入與工具 hash、人工和解碼 witnesses、每個模式的 final ELF 全 section metadata、全部 symbols、program headers、REL/RELA/RELR/DYNSYM 檢查清單、final unresolved/relocations、目標 FUNC 和 flag；69 條逐區段雙方 hex 與計數；combined object 的 undefined reference inventory；bd46 ET_REL 完整 section/symbol/relocation 和 checker 實得 HI/LO anchor facts。數字為 JSON 整數，section/symbol 欄位保留各 parser 定義；final parser 的 symbol `index` 是 section index，bd46 parser 的 `index` 是符號表 index、`section` 是 section index。可重跑命令以取得新的 receipt；receipt 不是 ELF/object 本體、簽章或獨立驗證證明，也不保證未記錄的工具依賴不變。

使用 `-I -S -B`，synthetic tests normal、`-O` 各 **12 項通過**；含完整合成 ELF 正例、ABS 冒充函式、section/symbol 地址尺寸、LO anchor、缺/多 symbols、witness 錯值、selected/bd46/f034 bytes 變異、匹配但錯誤 JAL target、禁用 section、entry/PT_LOAD 與 CLI 錯工具。BIN 精確長度及 object/ELF 4 MiB 邊界與超額、`read(limit+1)` 均有單測。工具負例隔離前置依賴，以臨時小檔的真實 bytes 通過正確 hash、再拒絕錯誤 bytes，確認命中 pinned tool hash 檢查，不依賴實際工具內容；模式負例隔離前置依賴但保留真實 decoded-witness 轉換，直接調用 `v.run()`，分別讓 C 或 C++ 失敗，確認順序、另一模式執行且整體失敗；另檢查 decoder 不一致阻止模式執行。合成測試不是任意 ELF 完整測試。

本機真實 replay 的 Python normal 和 `-O` 各退出 0；每次 C11/C++17 均成功：partial selected facts match；各 69 sections 共 matched **920**、mismatched **0**、missing **0**（原 68/910 加 bd46/10）。每模式 receipt 為 75 sections、180 symbols、2 program headers、2 個 bd46 ET_REL relocation；`0xf034` JAL bytes `efc03fd1`，target `0xbd46`。兩次均清理臨時檔。這是靜態 byte 結果，不是 runtime 證明。

## 重播（repo root，PowerShell）

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
$bin = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
$test = 'experiments/v4160-b0b0-bd46-combined-link/test_verify.py'
$verify = 'experiments/v4160-b0b0-bd46-combined-link/verify.py'
& $py -I -S -B $test
& $py -I -S -B -O $test
& $py -I -S -B $verify --clang "$bin\clang.exe" --lld "$bin\ld.lld.exe"
& $py -I -S -B -O $verify --clang "$bin\clang.exe" --lld "$bin\ld.lld.exe"
```

需要本機既有 decoded BIN 及 README 中記載的舊實驗依賴，無下載或安裝。各命令需各自檢查 exit code；verifier 只有兩種語言均通過才返回 0。可將 verifier 的 stdout 重導至本實驗目錄內的 JSON 檔以保留 receipt；stderr 為診斷，不要合併到 JSON。
