# 105c4：ET_REL addrsig 數值與符號身份觀察

**結論：仍然 incomplete / fail closed；不是正式 split、ABI、完整韌體或 runtime 等價證明。** 僅離線調用固定的 Clang/LLD，未執行 target、模擬硬體、使用網路或 Git。所有工作檔在本目錄暫存並清除。

## 可重現輸入與編譯

`probe.py` 在使用前後校驗 SHA-256：

| 輸入 | SHA-256 |
|---|---|
| `src/native/receive/feature_state_records.c` | `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3` |
| `experiments/v4160-new-leaf-turn/leaf.c` | `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff` |
| `src/source-build-manifest.json` | `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739` |
| `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` |
| NDK 27.1 `clang.exe` | `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6` |
| NDK 27.1 `ld.lld.exe` | `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f` |

工具位置固定為 `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin`：這是本次已驗證的 Windows NDK 環境，固定路徑避免從 PATH 意外選到其他版本；兩個 exe 執行前後仍校驗上表 hash。這不是可攜式配置，也不能在其他路徑或非 Windows 主機直接運行。若已有相同 NDK，workaround 是在隔離的 Windows 環境中把**完整既有 prebuilt 目錄**原樣複製到上述固定位置（保留 resource headers 和相鄰依賴），確認兩個 exe 的 SHA-256 與上表一致後再執行；不要覆寫現有使用者資料或更換工具。若無法提供該路徑和相同工具，probe 會 fail closed，不能聲稱完成重播。僅驗證 exe hash，不保證其他依賴相同或可信。

Split 是原檔只移除**完全匹配、唯一出現**的 105c4 函式定義 bytes（保留註解與其他所有內容），SHA-256 `9078eb7416ee842691b8252179e080194cef32457f9db39527e8ec4a487c376a`。三個 fresh 真實 RISC-V ELF32 ET_REL 是原 owner、split owner、候選純 C leaf；以 manifest `queue-consumer-a0-a5` 原順序完整 C11 / C++17 profile 編譯，leaf 額加 `-Dleaf=tsl9_feature_state_records_provider_105c4 -nostdinc`。兩語言每種 object bytes 此次相同。原 owner 和 leaf 的目標 section bytes 均為 BIN `[0x105c4,0x105d0)` 的 `034535007115133515008280`。各自必須恰有一個目標 symbol，value=0、size=12、global bind、FUNC type、other=0，並定義在指定名稱的 PROGBITS section（flags=ALLOC|EXEC=6）。split 恰有一個同名 symbol，value=0、size=0、global bind、NOTYPE、other=0、shndx=UNDEF。這只是 byte witness，不證明兩種 source 的 C 語意或 ABI 一致。

## 每個索引和 sh_link

執行 `probe.py` 可從當次 stdout 取得完整即時 JSON，包含所有 section 的完整 bytes/metadata、所有 symbol identity、所有 ULEB32 的 offset/encoding/index 及 lookup、逐條 positional comparison，以及逐條 input-to-output 同名 symbol 候選。stdout 的 argv、stdout/stderr 或錯誤訊息可能含本地及暫存路徑，發布前須自行審查及去識別；不要發布未處理的輸出。**不保存逐項資料範本**：即使替換名稱，完整索引、關聯和 object hash 仍可能形成可重新辨識的指紋，無法保證真正去識別；因此也沒有可離線自足核對的範本及其 self hash。下表及統計僅是本地觀測，不是可自足核驗的歷史資料。完整重播不需要 fixture，但必須具備上列固定 source、BIN 和工具；沒有它們就無法離線重建或獨立核對逐項資料。解析檢查 ULEB32 截斷/溢位、表格邊界、section type 與符號表；輸入 `.llvm_addrsig` 的 `sh_link` **實際指向**各自唯一 SHT_SYMTAB，並逐一檢查 index 有界。報告中的 `linked` 才是依此 link 得出的身份。

| object | SHA-256 | 符號數 | addrsig sh_link / symtab section | entries | 105c4 symbol |
|---|---|---:|---:|---:|---|
| original | `a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a` | 255 | 205 / 205 | 112 | 145，定義於 section 25 |
| split | `addb7dafac79cfcca8038e5b58c261e4ff0657d49d4050f8e0466c140fff4656` | 254 | 204 / 204 | 111 | 193，undefined；不在此 addrsig 中 |
| leaf | `4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c` | 6 | 8 / 8 | 1，raw `05` | 5，定義於 `.leaf` |
| `ld.lld -r split.o leaf.o` | `80f97123fe3114833a37f59005207a1e5f9c1b50efb53dec5d6437d876273204` | 373 | **0** / 204 | 112 | 312，定義於 `.leaf` |

這次 combined addrsig raw bytes 恰好是 split raw 接上 leaf raw；輸出 section `sh_link=0`，因此報告中的 `unlinked_numeric_lookup_only` 是把數字當作輸出 symtab 序號的**假設性查表**，不是聲稱 LLD 正確重映或賦予這些數字任何語意。例：split 首項 131 是 `tsl9_feature_state_records_provider_1056e`，combined 數值仍 131，但輸出同名實際 symbol 是 250；leaf 的 `05` 在輸出數值查表是 `$x.3`，實際目標是 312。依名稱全量列舉，112 個輸入 entry 各有一個同名輸出 symbol；112 個數值均不等於其同名輸出索引。這只是名字關聯，完整 bind/type/section 等 metadata 也在報告中；同名本身不是語意等價證明。original vs combined 逐位置 112 項中 35 項數值相同，但假設性數值查表名稱 0 項相同；順序和來源也不同，不能將這一比較視為語意判定。

## LLD 選項及限制

當次 JSON 的 `lld_help` 包含本機 `ld.lld --help` 原文：`--keep-unique=<value>` 是「Do not fold this symbol during ICF」，`--icf=none/safe/all` 為模式。此次 `-r --keep-unique=目標` 產生與不加該選項**逐 byte 相同**的 combined object；這不證明所有 LLD/輸入/後續連結如此。`-r --icf=safe` 和 `-r --icf=all` 均報 `-r and --icf may not be used together`。

另對 original、combined、`-r --keep-unique` output 各做 `--icf=none/safe/all` final link，並分別有／無 final `--keep-unique`；使用 `--unresolved-symbols=ignore-all --no-relax`，僅作靜態工具觀察。none 和 safe 在這些條件下成功、未列 fold；same-source final keep/no-keep bytes 相同。combined 的 safe 明確警告 `conservatively ignores SHT_LLVM_ADDRSIG ... sh_link=0`；不能把此警告當成對其他 linker 或產物的保證。all 報 RISC-V 壓縮 branch relocation out of range，雖列出 fold 選擇但**沒有成功 final 結果**；保留完整 stdout/stderr，不能據此推定成功的 ICF 或執行時行為。這些 final 布局不是指定原始位址的 firmware，undefined 參考也被容許。JSON 逐一記錄 18 個 final 的 exit、stdout、stderr 和成功時的 symbol/sha256，並對每對成功結果比較完整 bytes；任一方失敗則比較結果為 null。此版本上 original 與 combined 的成功輸出不相同，而 combined 與 keep_unique 相同。重播測試逐項核對當次真實 subprocess 結果，包含 6 個 all 的失敗診斷與不可比較狀態；這是已 pin 的本機工具結果，不推斷其他版本。

## 負例與重播

`probe.py` 對 original、split、leaf 及兩個真實 `-r` output 的**每一條** addrsig entry，保留真實 ELF 全結構與等長 raw bytes，嘗試改變一個 entry byte；要求修改後仍可解析、entry 數及 offsets 與 sh_link 不變，然後用完整檔案的嚴格等長 byte 比較拒絕差異。`test_probe.py` 用獨立解析器逐項核對真實 subprocess artifacts 的所有 sections（名稱、offset、size、type、flags、link、其餘 metadata 和 bytes）、符號、ULEB、sh_link、逐項映射及 final symbols。它對實際 symbol table 的名稱、value、size、binding、type、other、section index 和實際 section type/flags 注入突變並要求目標檢查拒絕；另修改 section header 的 offset/size 和報告相應欄位，確認獨立比對會拒絕。既有逐 entry、sh_link、溢位、截斷、pin 和長度負例均保留。section 比對保障的是報告中非核心資訊的完整性，並非 firmware 語意等價證明；完整 byte 比較亦然。

### P2 加強核對

Parser 枚舉所有 SHT_RELA 和 SHT_REL，檢查各節的 symtab `sh_link`、目標 `sh_info`、ELF32 entry size、extent、每條 symbol index 和 target offset，記錄 type、offset、symbol index 及 RELA signed addend；original 與 leaf 的目標 section 均不得有 relocation entries。獨立 parser 逐項核對所有記錄。負控將真實 owner 的 RELA section header `sh_info` 指向目標 section，其他 bytes 不變，必須以 `target section has relocations` 拒絕；另以真實記錄改造 REL，測試兩種格式的 metadata、index、offset 與 extent 拒絕。此限縮的 ET_REL parser 不解讀 architecture-specific relocation 寫入寬度或計算最終值。

測試截獲包含 `--help` 在內的所有實際 LLD argv，獨立以固定矩陣逐字核對工具、輸入、輸出、flags 與順序，再核對報告的 argv；對移除、移位或改錯 keep、以及錯誤 entry/output/flag/order 的報告做負控，並對偽造 capture 做矩陣負控。每個 addrsig entry 的 candidate 依獨立解析的 symbol index 重建全部欄位和 resolution，逐欄注入 metadata 負控，不把 unlinked 數值查表當成 linked identity。測試另由真實 ELF 獨立重建全部 combined symbols（含 index、shndx 和 section 名稱），並以獨立解析的輸入 entries 和完整輸出符號重建所有 input-to-output mapping；逐個完整字典比對，包括 `input_index`、輸入 symbol 與所有同名候選。每條 mapping 的每個 scalar 欄位均做突變負控，並檢查額外／缺少欄位和額外候選。

對兩種語言，測試從當次真正的 ET_REL bytes 以獨立 parser 重建所有 symbols、indices、split/leaf 到 combined 的逐條映射與 original/combined 逐位置比較，並斷言 112 個不同輸入名稱、112 個唯一同名輸出、112 個輸入與同名輸出索引不等、112 個位置中 35 個數值相同及 0 個假設性查表名稱相同。測試也分別以實際 object bytes 計算 original 和 combined 的 SHA-256，斷言等於上表並核對報告；錯誤統計、底層 mapping/比較欄位及兩個錯誤 object hash 均有負控。兩次獨立 CLI 重播的全部 object 結構、symbols、entries、mappings 和位置比較都與該次以真實 bytes 獨立核對過的重播逐欄比較，再各自重算上述統計與檢查 hash；不依賴留存 fixture。這些固定預期只檢驗指定環境的當次重播，並不提供脫離輸入的歷史證據。

在 repo 根目錄：

```text
python -B experiments/v4160-105c4-addrsig-remap-next/test_probe.py
python -OB experiments/v4160-105c4-addrsig-remap-next/test_probe.py
python -B experiments/v4160-105c4-addrsig-remap-next/probe.py
python -OB experiments/v4160-105c4-addrsig-remap-next/probe.py
```

本次兩種模式測試各 3 項通過；測試另以真實子程序在 normal / `-O` 執行 CLI，核對正常觀察與缺失輸入錯誤都 exit 1、JSON `passed=false`。目前 `observation_complete=true` 僅表示觀察已完成；由於 `-r --icf` 和 final all 失敗，`checks_passed=false`，不是驗收成功。Probe 始終 exit 1、`passed=false`。完整結果只能從當次 probe stdout 取得，不以歷史輸出作持久 snapshot 核對；每次重播的暫存路徑可不同。原始完整 source、工具和 BIN 固定身份不代表其可信來源；Clang resource headers、動態依賴、Python、OS 未 pin，並假定無惡意並行修改。此 ELF parser 僅支持本實驗的 bounded ELF32 子集，未知布局拒絕；不應用結果放寬現有 guard。
