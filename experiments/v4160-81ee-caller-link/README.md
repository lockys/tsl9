# 0x81ee／原 caller 的有界離線 link 觀察

**狀態：`INCOMPLETE_FAIL_CLOSED`，不是整合驗收。** `probe.py` 即使所有觀察成立仍刻意回傳 1。`test_probe.py` 驗證兩種 Python 模式下該 fail-closed 行為及各觀察；測試成功不等於管線驗收成功。

## 選擇與來源

選正式重建的 `src/native/receive/input_state_decoders.c` 完整 translation unit；其中 private region `[0xa132,0xa136)` 只有一個 4-byte `jal ra`，是已檢視的 spec 中最小的 0x81ee direct JAL caller section（另一個 4-byte section 可同長；不聲稱已搜尋所有可能單元）。這不是自己重寫的 caller asm，也不是可獨立呼叫的完整函式：它是依賴周圍控制流、暫存器與 frame 的原始布局區塊；source 本身包含 inline asm。spec 對應 type 17、offset 0、PC `0xa132`、目標 `0x81ee`。

每次執行固定 SHA-256 的 manifest、curated source、origin source、spec、候選 C、BIN、reader、Clang、LLD 及 resource `stdint.h`。Clang 固定 `-resource-dir`、`-nostdinc -isystem`，工具 subprocess 環境採 allowlist（僅 `PATH`、`SystemRoot`、`WINDIR`），不繼承 `CPATH`、`C_INCLUDE_PATH`、`CPLUS_INCLUDE_PATH`、`INCLUDE` 等。各語言、各 source 分別以相同編譯選項執行 `clang -H -E`：核對 header trace 和 preprocessor line markers 僅包含預期 source 與 caller 的 pinned `stdint.h`（candidate 無 header），重新驗 hash，將 command、trace、markers 和正規化 temp path 的 preprocessed SHA-256 記錄於 JSON。這是獨立的前處理重播，並非監控隨後編譯的實際檔案讀取；不防止並行替換，亦不證所有 DLL／Clang 內建資料或 OS 依賴。**probe 不查 Git**，不依賴指定 commit、未提交 tree 或 promisor network；hash 只證與此實驗所 pin 的 bytes 一致，**不證 Git membership、目前 GitHub main、真實來源或完整 provenance**。`candidate.c` 是先前 `experiments/v4160-81ee-symbolic-c/candidate.c` 的逐 byte pin 複本，放在本目錄，因為後者不在下述本地 cached main tree。其餘六個輸入沿用 repo 路徑；若缺失或不同則 fail closed。manifest 的 origin 指 `experiments/tsl9-input-state-decoders/src/input_state_decoders.v1.c`，replacements 為空；其 hash、curated hash 和 spec source hash 均為 `6371472d2f45e2a9635b3f216321b87424b2aaba3ab12e161de550789f43699d`，兩份 bytes 相同。這只驗證 pin 資料內的受限來源鏈，不證生成器／全部上游 provenance。

離線查核時，本地 cached `origin/main` 為 `d6e2391030eee86cc73426c206c47c7750e00c57`；以 `git --no-replace-objects --no-lazy-fetch ls-tree` 查到上述六個路徑的 blob ID，與各本地檔案 `git hash-object` 相同，物件亦可離線讀取。這是一次本地觀察，不證目前 GitHub 遠端 main 或其未來版本；測試和 probe 執行均不需要該 commit。`normal.json` / `optimized.json` 為此次 probe 的記錄。

## 做法與結果

- 以 spec 原 `queue-consumer-a0-a5` flags 真編譯**完整** caller unit，C11 和 C++17 各一次；用 `ld.lld -r --no-relax --gc-sections -u tsl9_input_state_decoders_block_a132` 僅保留選定 alloc section。完整和 GC ET_REL 中均核對所選 section bytes、function/undefined symbol 與唯一 JAL RELA 的 type 17、offset 0、symbol、addend 0；原始指令 `ef000000` 的 opcode/rd 是 `jal ra`。GC 前後比較該 section 的非 section symbols。
- 原 `candidate.c` **獨立**以 medany C11／C++17 編譯，使用 `-Dtsl9_81ee=tsl9_control_gates_provider_81ee` 以映射 caller 要求之名稱。這只是受限名稱映射 witness；candidate 返回 `unsigned int`，原 source 的 region 介面及 private ABI 並未由此證明。ET_REL 檢查 leaf 固定 bytes、未定義 data symbol、HI20 type 23/offset 0/target/addend，以及 LO12_I type 24/offset 4 指向同 section 的 offset 0 local anchor。
- 固定 `.leaf` `0x81ee`、`.caller` `0xa132`；`tsl9_81ee_byte = 0x2000bed5` 是**人工 ABS witness**，不是配置記憶體或證其 owner。Final ET_EXEC 只允許兩個 alloc sections，無 PT_LOAD、undefined、剩餘 relocation 或額外 globals；檢查 symbol/section 及 `jal ra` 的解碼目標。C11 和 C++17 均與 pinned 76,800-byte BIN（base `0x8000`）逐 byte 相同：caller `efe0cf8b`、leaf `17450020034575ce8280`。
- 負例均保持 leaf `0x81ee`、caller `0xa132`：wrong target 透過人工 ABS `0x81f0` 指向 caller，candidate 用另一個名稱置於原址，caller 變 `efe0ef8b` 而 leaf 不變；wrong data 將 ABS 改 `0x2000ced5`，caller 不變而 leaf 變 `17550020034575ce8280`；missing provider 僅接受 LLD exit code `1` 且 stderr 含完整獨立行 `ld.lld: error: undefined symbol: tsl9_control_gates_provider_81ee`，JSON 記錄實際數值與 stderr；其他非零值（包括 Windows/MSVC crash `0xc0000005`，及其 signed 表示）不算預期拒絕。前兩者由相同正例 gate 拒絕。
- 每種語言測 12 個**原始 ELF bytes** 突變後重新解析：caller RELA addend/offset/type、caller rd、leaf HI 類型及 LO anchor、final PT_LOAD、caller/leaf bytes、額外 alloc、undefined、額外 RELA。這是列舉的拒絕案例，不代表通用 ELF 驗證或突變完備。

## 重播與邊界

在 repo 根目錄：

```
python -B experiments/v4160-81ee-caller-link/probe.py
python -B -O experiments/v4160-81ee-caller-link/probe.py
python -B experiments/v4160-81ee-caller-link/test_probe.py
python -B -O experiments/v4160-81ee-caller-link/test_probe.py
python -B experiments/v4160-81ee-caller-link/verify_subset.py
python -B -O experiments/v4160-81ee-caller-link/verify_subset.py
```

前兩個預期退出 1，但**手動 probe 不能只檢查 exit code**：必須解析 stdout JSON，確認 `status == "INCOMPLETE_FAIL_CLOSED"`，並確認 stderr 有 `INCOMPLETE_FAIL_CLOSED: observation only; acceptance not established` marker，再核對所需 modes／結果；若 stdout 無有效 report 或 stderr 為 `FAILED: ...`，即使同樣退出 1 也是錯誤，不是預期觀察。測試與 subset 重播預期退出 0。每次完整測試 **exact 5 個 test ID 的 multiset、0 skips、0 expected failures、0 unexpected successes**；重複同一項五次、篩選部分測試或有 skip／xfail／xpass 一律退出 1。每套測試內再執行 normal/optimized probe，逐一核對 C11/C++17 正例、兩個負 link、missing provider 與各 12 個 ELF 原始變異。測試直接讀取並編譯 `probe.py` 原始 bytes；`-B` 本身只能防止寫入 `.pyc`，不能防止讀到同秒同大小的 stale cache。測試另構造確實會誤導一般 import 的 stale `.pyc`，驗證 source loader 讀到新內容。subset 在兩種 Python 模式的實際 CLI 分別注入 synthetic skip／xfail／xpass，並選取單項及同項重複五次，核對各自測試結果及 fail-closed marker。另以合成結果檢查其他 exit code、Windows crash code 和缺少 diagnostic 字串均被拒絕。測試結果以實際重播的輸出與退出碼為準，不依賴本機 log。

現行 probe 不使用 Git；保留的 `git_blob` 為歷史 helper。此次為遵守禁止 Git，測試只以 mock 核對 helper 的參數、精簡環境與不支援 `--no-lazy-fetch` 的拒絕，**不再實測** replacement ref、repo 向上搜尋或環境重導；不證 hostile repo／Git 威脅。probe、測試及 subset 均不執行 Git。

`verify_subset.py` 將 pin 檢查後的必要資料及本目錄程式複製到本目錄內臨時乾淨樹，兩種 Python 模式下在空 `PATH` 及指向含 `#error` 的假 `stdint.h` 之 `CPATH`／`C_INCLUDE_PATH`／`CPLUS_INCLUDE_PATH`／`INCLUDE` 下執行 probe，驗證被隔離；並實測候選檔變更與缺失時退出 1、無 report；再執行完整測試與上述 CLI 負例。這是 isolated subset 重播，不是完整 GitHub checkout 或遠端驗證。所有暫存檔只在本目錄內產生與清除。使用固定路徑的既存 Windows NDK Clang/LLD，未安裝或網路操作；工具 OS／DLL、其他可能的 compiler dependencies 與並行置換不受 pin 保證。

GC 物件的 `.llvm_addrsig` 是 324 bytes、`sh_link=0`，僅記錄 raw bytes；未證其跨單元語義及 metadata 完整投影。**不因未連結其他 section 而證其餘 unit、實際 ABI、原始 data owner、可達性或完整映像。** 既有 ELF reader 是 bounded parser，並非 hostile ELF 通用驗證器。沒有執行、模擬、燒錄目標，亦沒有操作 GUI。
