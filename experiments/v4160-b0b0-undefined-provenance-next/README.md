# B0B0：19 個 undefined 的輸入來源（離線、未完成）

**`INCOMPLETE_FAIL_CLOSED`**。此處的 19 是前一實驗所用三個輸入 ET_REL（刪除 B0B0 的 record-helpers、替代 leaf、完整 reset-data）及其 `-r` 合併結果的 **named undefined 聯集**；不是完整 firmware 的 global inventory，也不是所有 formal native units 的聯集。沒有 ABS 假 provider、Git、網路、target 執行／模擬／燒錄。`verify.py` 即使檢查成功也返回 1；失敗時不輸出結果 JSON。

## 可重播證據

`evidence.json` 對 C11 和 C++17 分別列出全部 19 個 name、**36 條輸入 undefined relocation**（split 35、leaf 1、data 0）。每條記錄 input object、被修補 section、section-relative `offset`、實際 RELA section 名、entry index、ET_REL 檔案 byte offset、數字與命名類型、symbol name、addend。這些是重建後輸入 object 的位置，不是合併 object 的位置；object 是暫存產物，檔案 offset 只適用於此固定編譯。`spec_pc` / `spec_target_pc` 對 split 是 pinned spec 的原址與目標假設，不是 ET_REL 檔案 offset；對 leaf 分別是 B0B0 和從固定 BIN AUIPC/SB 得到的 `0x2000beeb`，不是 leaf object 中的一個定義。leaf 的 `destination` relocation 為 `.text+0`、`R_RISCV_PCREL_HI20`（23）；另一條 LO12 指向 local anchor，**不直接引用 undefined destination**，故不在 undefined relocation 列表中。

對 split，逐筆以 `(owner, offset, target, type)` 和已發布 spec 的 18 external names 所列 control / PC-relative pair 交叉核對；要求集合及重數完整一致。這不證 spec 未列出其他 firmware 引用或 CFG。split block 的唯一原文須匹配，leaf 是本工具內嵌的同樣 C 候選及相同 flags，不依賴前一實驗目錄或未發布的 verifier。兩種模式都真的編譯、`-r`，核對 input undefined 聯集與 combined undefined 集合一致。

## 工作樹候選定義與 manifest 身分

下表是對目前 `src/` 下 `.c/.h/.cpp/.cc/.S/.s` 逐行 exact-token 搜索並人工分類的候選；`evidence.json` 也列出所有 token 命中、行號、行內容與 build manifest native unit 欄位。`native` 僅表示該路徑列於 pinned `src/source-build-manifest.json` 的 `native_units`，不是說已加入此連結或實現／ABI／地址已證明。詞法搜索不是 C 預處理器或全語言定義分析；例如同名 local `destination` 不是全域 provider；宏、跨行及條件編譯仍需獨立確認。

| undefined name | 本工作樹候選（`src/native/receive/` 下，除非另註） | manifest |
|---|---|---|
| `destination` | 無同名全域定義；`src/native/startup/reset_data.c` 有不同名真實 `tsl9_runtime_reset_ram` carrier，不自動定義 destination | carrier 是 native；alias／放置是另行假設 |
| `tsl9_callback_external_9124` | `scheduler.c:32` | native |
| `tsl9_callback_provider_entry_13d48` | `callback_providers.c:399` | native |
| `tsl9_callback_table_entry_90b0` | `callback_table.c:171` | native |
| `tsl9_feature_external_82a8` | `state_access.c:36` | native |
| `tsl9_feature_external_f1c2` | `record_actions.c:461` | native |
| `tsl9_output_builder_provider_d810` | `output_dependencies.c:252` | native |
| `tsl9_record_dispatch_provider_1811a` | `action_primitives.c:586` | native |
| `tsl9_record_helpers_provider_1a430` | `record_sequence_pool.c:26`，組語 `.set` 到 pool +0、zero-size object | **非 native unit** |
| `tsl9_record_helpers_provider_1a454` | `record_sequence_pool.c:27`，pool +36 | **非 native unit** |
| `tsl9_record_helpers_provider_1a478` | `record_sequence_pool.c:28`，pool +72 | **非 native unit** |
| `tsl9_record_helpers_provider_a3cc` | `callback_completion.c:270` | native |
| `tsl9_record_helpers_provider_bd46` | `record_continuations.c:22` | native |
| `tsl9_record_helpers_provider_bd50` | `record_continuations.c:32` | native |
| `tsl9_record_helpers_provider_edf2` | `record_continuations.c:52` | native |
| `tsl9_record_helpers_provider_ee30` | `record_continuations.c:98` | native |
| `tsl9_record_helpers_provider_ee9a` | `record_continuations.c:180` | native |
| `tsl9_record_helpers_provider_eee0` | `record_continuations.c:244` | native |
| `tsl9_rom_driver_external_9792` | `rom_dependencies.c:37` | native |

三個 pool 名不是「沒候選」：其同名 `.globl/.set` 指向同一真實 data section；但目前 manifest 未列該檔為 native unit，尚未在此連結或證明 data 內容與所需實際語意。`destination` 的 RAM 歸屬與 section-relative alias 只在前一個局部 carrier 假設下探索過，沒有在這裡以 ABS 或其他 alias 注入。

加入 provider 後的 14 個 target 另有 `after_provider_source_candidates`，包括新增的 `tsl9_queue_external_12a08`：候選定義為 `src/native/receive/record_dispatch.c:21`，列於 pinned manifest 的 native units，但尚未加入此連結。其餘 13 個 target 的命中與 native membership 亦逐項記錄，並非只記錄新增者。初始及加入後全部詞法候選定義所在的 12 個完整 source 檔均以 `verify.py` 固定 SHA-256，並記在 `candidate_source_sha256`；掃描使用已核對的同一批 bytes，新候選所在檔若未 pin 則拒絕。這不會把詞法判斷變成完整 C 語意分析，也不 pin 沒有候選定義的所有檔案。

## 真實 provider 的局部 strict link

在兩模式下以 manifest profile 編譯真正的 `record_continuations.c`，把整個 object 加入 combined 的 `-r`。原有六個 continuation names（BD46、BD50、EDF2、EE30、EE9A、EEE0）不再 undefined；該 object 新引入 `tsl9_queue_external_12a08`，因此此時仍有 **14 個 undefined**，逐名見 `after_provider_undefined`。`after_provider_input_relocations` 完整列出這 14 個 target 在四個原始輸入 object 中直接引用的 33 條 RELA（split 26、leaf 1、data 0、provider 6），依 split、leaf、data、provider 的輸入順序，再按 ELF section 表及 RELA entry 原順序排列，包含 section、entry 與原始檔 offset；並非所有 local 或已解析 symbol 的 RELA。queue 的一條是 provider 的 `.text.tsl9_record_continuations_block_ee00+38`、`R_RISCV_JAL`。對整體實際 strict final link，不提供 fake provider，LLD 真實失敗；原始診斷保存在 `strict_failure`，不要把 `-r` 成功誤認為全圖閉合。

再從 combined + provider 的真實 object 用 GC 以 `tsl9_record_helpers_block_f030` 為根，選出它的 `R_RISCV_JAL` 所指 BD46；strict link 把 F030 放 `0xf030`、BD46 放 `0xbd46`，無 ABS definitions、無 undefined、無 PT_LOAD。兩個輸出 section 均逐 byte 匹配 pinned BIN；BD46 為 `170500201305b51c8280`。這是**只含該 caller section 和真實 provider 的選定子圖**，不等於其他 14 個已解決、正式全圖、ABI 或可執行韌體；地址與入口是實驗的原址條件，未證正式 linker script。

## 測試與限制

```text
python -I -B -X utf8 experiments/v4160-b0b0-undefined-provenance-next/test_verify.py
python -I -B -O -X utf8 experiments/v4160-b0b0-undefined-provenance-next/test_verify.py
```

`run-normal.txt` / `run-O.txt` 記錄兩次各 8 tests、無 skip。完整 replay 在兩模式實際編譯和連結；每模式實際測試 **缺 BD46 provider 的 strict link 報 undefined**、**重複真實 provider object 報 duplicate**、把真實 split ET_REL relocation type 改成 255 後 inventory 拒絕。測試包另外檢查缺 pinned spec、原 BIN 單位元組 mutation、source-ledger 干擾及 relocation-ledger mutation 均 fail closed；後兩項是輸出快照負例。另複製完整 `src/` 到此目錄內的暫存樹，實際變異 `record_dispatch.c` 一個無 token 命中的既有註解行，測試 source 掃描拒絕，再還原驗證可通過。

測試先讀取 `verify.py` bytes、核對 SHA-256，才對**同一批 bytes** `compile` / `exec`；不以 import 或 pyc 載入 verifier，真實 replay 也使用該已核對模組。額外測試實際 verifier source hash mutation 在執行前拒絕，並建立 timestamp/size 有效但含惡意程式的 stale pyc，核對 header 與 bytecode 後確認 loader 仍使用已驗證的 source、未執行該 pyc。evidence 亦有獨立 SHA pin；正常／`-O` 均不依賴 `assert`；`-O` 是 Python 模式，不是新增 compiler profile。

依賴固定 spec `experiments/tsl9-record-helpers/spec-v1.json`、raw BIN、兩個完整 source manifests、formal source（owner/data/provider 依 build manifest hash）與已發布的 `analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py`；具體 SHA 在 `verify.py`。候選掃描讀本工作樹 `src/` 中上述副檔名的檔案，不對非候選的所有掃描檔案整體 hash，也不掃描樹外、其他副檔名或未建置的生成內容；snapshot 不證所有來源內容完整性。

**不可移植的 Windows 工具依賴：**固定 `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe`、同目錄 `ld.lld.exe`，及其 NDK `lib\clang\18\include\stdint.h`，三者均須符合 `verify.py` 的 SHA-256；無 PATH fallback 或可配置替代。每次工具執行前後校驗，受限 include trace 要求只讀固定 header。另需 Windows Python 3.9+（標準庫；使用 `str.removeprefix`），且 repository 固定輸入必須存在。Python、標準庫、環境、DLL 和工具供應鏈未全部 pin；hash 不消除 TOCTOU、來源可信性或並發替換。

上述命令以 Python 直接執行，沒有總體 deadline wrapper；每次工具 subprocess 的 timeout 為 120 秒，並非整體執行期限。此 timeout 不保證 Windows 後代程序或其管道獲得清理，也不保證臨時檔案或目錄清理；正常退出時會嘗試清理，強制中止或清理失敗可能造成殘留。完整 firmware layout、真實 RAM ownership、資料內容、private ABI、其他 provider 的實際連結、group/addrsig 下游語意及 runtime 行為均未證。此報告的原址和 spec target 均屬靜態條件，不作全局或執行結論。
