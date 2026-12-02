# ID2966：十處間接控制轉移與四個有限表域

此離線靜態審查確認十處原始間接控制轉移中的四處為有局部範圍證據的相對跳轉表，共 64 word／256 B。以全部實際表目標為 roots，新增必要 case code 的物理 union 為 978 B／293 instructions；其餘六處仍未知。這是固定原始 image 的有界原碼證據，不是整份韌體、原始 C 函式 extent、SDK 名稱或硬體行為的證明。

來源為 `ID-2966-V4.1.60-decoded.bin`，76800 B，model base `0x8000`、end exclusive `0x1AC00`，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。輸入 inventory 是已封存的 69 roots／12434 B 加上 `1069E` 的 34 B；既有 storage 另由實際 old226 ELF 逐 section 對照原始 bytes。來源路徑、輸入 seal、actual ELF／receipt、工具及 decoder hash 均在 [review.json](review.json)。

## 四個有限域

| Root | JR site | Table base | word 數／bytes | 從本次 LBU 取得的 u8 source | 通過 guard 的 index |
|---|---|---|---|---|---|
| `BD88` | `C158` | `19E08` | 18／72 | `C12C` 讀取 `16(s2)`，減 1 後 AND 255 | `0..17`，source `1..18` |
| `BD88` | `C1BC` | `19E50` | 11／44 | `C19C` 讀取 `16(s2)`，減 6 後 AND 255 | `0..10`，source `6..16` |
| `BD88` | `C2A4` | `19E7C` | 11／44 | `C284` 讀取 `16(s2)`，減 6 後 AND 255 | `0..10`，source `6..16` |
| `DBCC` | `DBFE` | `1A0DC` | 24／96 | `DBD0` 讀取 numeric RAM `2000BF6E`，減 1 後 AND 255 | `0..23`，source `1..24` |

各處先以 unsigned `BLTU limit,index` 排除越界，再將 index 左移 2、加 base、以 `C.LW` 讀取 word、加回相同 base，最後 `C.JR`。四個直接排除 guard 分別在 `C144`、`C1A8`、`C290`、`DBEA`。guard 至 JR 間沒有外部 call。範圍取決於當次已載入且受檢查的 register，不借用未證的全生命週期 RAM writer invariant；第一處也沒有沿用較早的另一筆 LBU 檢查。

每個表項均保存 raw word、signed 顯示、raw pre-JR address、清除 bit0 後的 target、原始目標指令 bytes 及 r2 解碼。以 RV32 加法：`pre = (base + raw_u32) mod 2^32`、`target = pre & ~1`。本 image 的 64 個 pre 地址全為偶數，故 target addend 均為 0。未來重建需保留 `target + addend - table_base` 的相對式 relocation；不能把這些 raw offset 當作可任意移動的絕對常數。此處僅證明各 caller 讀取所需的有限範圍，不推定原始完整 object 型別或 extent。

## 必要 case union 與連結接口

64 表項共有 49 個 unique target，其中 `C194`、`C2B6`、`C308` 已在 sealed69 code；其餘 46 個 target 也逐一作為 CFG root。新增物理範圍採 end-exclusive：

| Start | End exclusive | Bytes |
|---|---|---:|
| `C184` | `C194` | 16 |
| `C1BE` | `C27A` | 188 |
| `C2A6` | `C2B6` | 16 |
| `C2C0` | `C308` | 72 |
| `C318` | `C35A` | 66 |
| `DC00` | `DC22` | 34 |
| `DC36` | `DE80` | 586 |

共享 tails 只計一次；`C2A6` 是可達共享 tail，不能因不是原始表項而漏掉。`C318..C35A` 超出先前 root span，仍依實際 CFG 延伸。family-local inventory 選擇只將明示向外控制邊列為外部義務，linear fallthrough 不因 span 截斷。對既有 code 的停止點必須是已證的真實 instruction boundary。

[relationships.json](relationships.json) 提供逐 root CFG、物理 union、已知邊界的 raw bytes／CFG hash／fragment offset、直接 call 與 PCREL sites。`C194`、`C19C`、`C27A`、`C2B6`、`C308`、`DC22` 六個共享點均在 sealed69 code；`C19C` 的非零 fragment offset 明列。這些點應引用同 module 的真實 instruction labels，不能重複配置 storage。既有 `__tsl9v4160_existing_code_12b7a` 仍保留 `existing_code_section_relative_view_no_storage` 角色，不能改為 ABS 或配置新 bytes。本 delta 不需要新的 old226 code view。

978 B 中沒有新增未知間接控制轉移。八個直接 call sites 指向 `D8E2`／`D90E`（各四處）；它們是仍待提供的真實外部 code 義務，ABI 未證。八組 PCREL materialization 指向 `D7A4`、`D7B0`、`D7BC`、`D7C8`，僅保留取址及 consumer 證據，不猜 callback ABI 或 object extent。

## 六個仍未知的原始間接轉移

| Site | 觀察 | 仍未證明 |
|---|---|---|
| `82CA` | `C.JR t1`；`82A8` LUI、`82AC` LW 取 `4004C` slot | slot 內容、tail 目標、ABI、讀寫範圍 |
| `A0E0` | `C.JALR a5`；`A0D4/A0D8` 取 `4004C` | 同上 |
| `D1E8` | `C.JR t1`；`D1D2/D1D6` 取 `4004C` | 同上 |
| `D24E` | `C.JALR a5`；`D23A/D23E` 取 `4004C` | 同上 |
| `D2D4` | `C.JALR a5`；`D2C0/D2C4` 取 `4004C` | 同上 |
| `10846` | `1083E` 將輸入 a0 搬至 a5，`10840` 將 a1 搬至 a0，再間接 call，RA=`10848` | 輸入指標域、所有 callers、目標 ABI |

前五處的可見引數值及方向選擇已保存，但 numeric 長度值不能證明未知 ROM callee 的實際存取 extent，也不能據此命名為某種記憶體函式。`82CA` 路徑中 `2000C1B8 + 12*original_a1` 的索引沒有局部上界。`10846` 的 callback 回傳值可見被存至 s0；後續外部 call 是否保持 s0 仍需 callee ABI 證據。已捕獲 `1069E` 本體亦不能證明整個 callback domain 或 ABI。

## 重播與限制

從 workspace 執行：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-post-table-code-2026-10-20/indirect-review/inspect-indirect.py'
```

此 host static checker 會重寫本目錄兩個 JSON，使用既有固定 W 路徑，並核對 input seal、原始 bytes、實際 ELF storage、raw opcode/register/immediate、256 個來源值的有限列舉與所有表項 target。四個把 unsigned guard 改為 signed guard 的 raw mutation 均被同一 proof core 拒絕。r2 僅讀取靜態 disassembly，並核對十處上下文、七個新增範圍及全部 49 個 target 的指令邊界。沒有 CPU stepper、原韌體執行、硬體模擬、網路或 native provider 生成。

成功收據為 JSON 的 `passed: true`，新增 code 978 B／293 instructions、四表 256 B、`new_unresolved_indirect: []`。空清單只描述新增 case code，不能覆蓋上表六處原始未知 transfer。此審查不證明所有其他 holes 已閉合、外部 callee 已提供、RAM alias／ROM mutation 不存在、完整功能等價或可執行／可燒錄／可 OTA／適用使用者硬體。元件整合及其實際 ELF 驗證由另一獨立 scope 負責。

機器檔封存 SHA256：

- `inspect-indirect.py`: `58b6d74dc4bd243a3c52166fd7570d604c988b2d3af6fc6bccfc5d0143c1156d`
- `review.json`: `16966e22b07f198f61c57e3f97c5c0e05250e54711a5eb7a02979bde31ca263c`
- `relationships.json`: `4bf87903d4d4e1be8307f47f65a50c5453e1c9d2bbdd926e3998d2df747238c1`

文件完成後停止此 scope 寫入；重新重播會產生檔案，應另外保留新執行收據並核對差異。
