# ID2966 core／init 整合獨立審閱

**PASS，沒有 blocking findings；`target_ready=false`、`native_bin=false`。** 這只確認指定原始載體、實際 C/C++ ELF 的儲存／引用／符號整合一致；不代表完整韌體閉包、實體可啟動或原 BLE OTA 相容。

本審閱等 parent 明確交付成功 receipt 後，才以獨立 Python ELF32／RISC-V bits parser 讀取 actual artifacts。沒有 import／執行 producer、compiler、linker、RV32、模擬器或連線；沒有修改 producer、來源、D 或前輪 seal。

## 唯一來源及本次 artifact

- 原始檔：`exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。未借用 V4.1.00 或相同 prefix 的其他映像。
- 最終 receipt：`experiments/tsl9-v4160-startup/build/extension-2a6656ea0ee84c99b6da78f92beb4e09/verification.json`。其 exact SHA 在 `review.json.receipt_sha256`；完整 baseline receipt／source／tool hash 鏈均已核對。
- 實際 C/C++ integrated objects 相同：SHA-256 `858e00b30f53ed210ffaa8eb0acf942cac47b404c2dadb864f73de1bdc80dc0c`。
- 兩個數值 witness 相同：SHA-256 `12d8f50d6a60d3aee224b705b009823d49ac78c22ba6c52e4cb8d541b4de7792`。這個 ELF 只用於原數值地址／bytes 核對，沒有提供未知實作，不能執行或燒錄。

## 實際通過的核對

| 項目 | 獨立實際結果 |
|---|---|
| 已配置 bytes | 4494 code＋456 RO＝4950 file-backed bytes，逐 byte 等於固定原 BIN 對應區間 |
| allocations | 45 total＝44 file-backed＋1 個 35160-byte NOBITS RAM；原始物理區間不重疊 |
| 舊資料與符號 | 全部 26 舊 allocations／原 bytes，94 個舊 global provider/views 與 77 個舊 local allocated symbol views 保留 |
| semantic relocations | 舊 223 筆完整 multiset 保留，新增 214 筆恰等 plan，總共 437；不是只用 site-name dict 核對 |
| 新內容 | 19 個 section-backed FUNC、2788 code bytes；core 194B／27 relocs，init 2594B／187 relocs |
| 直接／PC-relative operand | 新增 150 個 direct control transfers 與 32 組 AUIPC HI／LO pairs＝214 relocs；每個原 AUIPC 均有配對，raw bits 的 target 與 actual relocation 一致 |
| RAM views | 總共 24，均同一既有 NOBITS section、NOTYPE、size0、原 offset，沒有配置新值；相對原 8 views 新增 16 個唯一 view |
| 最終 strict link | C／C++ 各精確 79 個 undefined-symbol error，無其他 error 類別，exit 非0，實際不存在 `strict-incomplete.elf` |
| actual ABS 反例 | 實際 `COUNTERCASE-ABS-provider.o` 只把選定 FUNC 的 symtab `st_shndx` 改成 ABS，其他 bytes 相同；獨立 provider gate 拒絕。C／C++ countercase SHA 均為 `10f8d775f2c06c1f7fe73dd91bd056150e8b0bddb9b85c957c0f450ae94b2367` |

合法 local mapping symbols（例如不同 object 的 `$d.0`）會同名。本 parser 用 section/name/offset/size/type/binding/other **multiset** 核對 local views，global provider 另以唯一名稱核對，沒有將合法同名 local 覆寫成一筆。原223 relocs 在此次 snapshot 沒有同 site 多筆，但 checker 本身仍完整核對 multiplicity。

模組 source、header、plan、獨立 CFG evidence 皆另驗 spec digest；CFG ranges／bytes／hash 與實體 sections 恰相同。core 的 callee 正常返回假設及 init 的本地有限 CFG，不表示未知 callee、尾跳目標或 ABI 已閉合。

## 地址角色及仍未解的前緣

79 個 UND 各有不同原數值地址，保持：68 direct code targets、2 materialized-code entries（176F8／178F8）、8 opaque materialized Flash addresses、1 resident ROM 入口40000。兩個材化 code entries 沒有當成新增 direct call；8 個 opaque 地址沒有猜成函式或資料物件。每筆數值／角色及解析分類在 `review.json.stages[].undefined_symbols` 與 `new_address_role_ledger`。

RAM view 只表示位址關係，不代表 runtime 值、型別、存取範圍、生命週期或實體 RAM 相容。本 snapshot 另外保留 baseline 的四個 **ABS literal address constants**：SP=20010000、RAM0/4/8=20000000/20000004/20000008。它們均 NOTYPE、size0、與 baseline 完全相同；它們不是 stack／RAM storage、內容或 FUNC providers。其他 ABS 是 local STT_FILE／mapping metadata，沒有把它們當作實作。所有19個新 FUNC 都有真實 executable section 本體，ABS 數字不能代替。

另從全部已捕獲4494B code 的原 bits 獨立分類出 **48 個 indirect callsites＝舊6＋core4＋init38**；有23個 ra-RET、10個 mret、沒有非RET間接 jump。這些 caller 指令被保留，不等於 pointer 實際值、callee body／ABI／效果已知。逐 PC／opcode／register 與來源 section 記在 review JSON，沒有推斷成 SDK 函式名稱。

ROM 本體／版本／ABI／可執行性、initializer raw pointers、邏輯向量／IRQ 及 stack 契約、精確 MCU／PCB／記憶體、完整功能／資料閉包、最終配置和原 BLE OTA 驗收均未證明。79 是此次整合的有限引用前緣，不是整份韌體的總缺口。

## 凍結文件及重做範圍

parent 停止修改後已閱讀並固定四份 docs：experiment 的 `README.md`／`CORE-FLOW.md`，以及本 analysis 的 `README.md`／`REPLAY-NOTES.md`。`reviewed_document_hashes` 為 W 相對 path→SHA256，可供交付核對文件沒有漂移。文件的4950B／45總alloc／437RELA／79分類／48 callsites與實際結果相符，並明示未知條件及數值 witness 不可作韌體。

這是 W 的歷史 artifact 審閱快照。D 交付需執行正式 `verify-extension.py` 重新建置，再比對 fresh integrated／witness hashes；不宣稱歷史 standalone generator／analysis 預設路徑搬移後即可直接重跑。

在原 W 執行以下命令只做本審閱的 host metadata／原 bits 重算，不會呼叫 compiler 或 target：

```powershell
python -X utf8 -B "apk-analysis/tsl9-v4160-core-flow-2026-10-20/integration-review/inspect.py" --receipt "experiments/tsl9-v4160-startup/build/extension-2a6656ea0ee84c99b6da78f92beb4e09/verification.json"
```

`review.json` 的 `passed`／`blocking_findings`、top-level receipt／receipt SHA、各 stage hashes 與 `reviewed_document_hashes` 為交付讀取介面。`final-audit.json` 固定本 scope 的三個成員；存在 seal 後 `--write` 會拒絕，唯讀重算並驗全部 member hashes。
