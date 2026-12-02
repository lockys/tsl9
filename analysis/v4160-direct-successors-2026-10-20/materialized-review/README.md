# ID2966：49 個 materialized-only UND 與 E244 必要有限分派

本輪離線證據分為兩部分：最新實際 ELF 的 49 個取址符號／65 組 HI+own LOW consumer ledger，以及 E244 與必要 nested dispatch 的五個有限表域。可供下一批重建的保守範圍是四份有限 readonly carrier 共 61 B、五份相對表共 756 B，以及必要 case code 的單一物理 union `E246..EBAA` 共 2404 B／772 instructions。未生成 native provider，也未執行原始韌體。

## 固定輸入與原始指令證據

原 BIN 為 `exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 B，model base `0x8000`、end-exclusive `0x1AC00`，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

實際 baseline receipt 是 `experiments/tsl9-v4160-startup/build/table-extension-2767800224b5423e908e515501c1a862/verification.json`，SHA256 `86ca0554708a6f058d7d86caaf0c1c5c7828a93fcd3676c3264c0a74949ab84d`。實際 C／C++ `native-extension.o` 同 SHA256 `4ce1796cef520fb8c94b62e078ae3538a58745200cde038037a35f679a8051b4`。本 checker 自行解析 ELF，核對 315 allocated sections、3174 RELA、116 UND，與 spec 的 66 direct-only／49 materialized-only／ROM1 相符。

49 個符號均是零值、零大小的 UND NOTYPE；其 65 筆引用均為真 `R_RISCV_PCREL_HI20`，有同 section、指向該 HI 自身 anchor 的 `LOW12_I`，並由原始 AUIPC／ADDI 的 register/immediate 算回 spec numeric address。它們均未落入 baseline 已配置 storage。這裡的「materialized-only」是此 ELF relocation 角色，不能直接當成「純資料」。

[raw-ledger.json](raw-ledger.json) 保留 actual ELF relocation、anchor、每筆 raw pair、原始 section 與長度最多 88 B 的 r2 context；[contexts.txt](contexts.txt) 是其可讀索引。[review.json](review.json) 另含 49 筆人工核對分類、補充 consumer 原碼、有限 literal proof 與負例。工具路徑及 SHA、來源 hash 與 replay command 均保存在 JSON。Code／非相對表 RO section 與原 BIN 比對；相對表在 ET_REL 中是 ADD/SUB fixture，未被誤當原始 table bytes 直接比較。

## 49 地址的可證用途與未知

| 地址組 | 已觀察用途 | 尚未證明 |
|---|---|---|
| `901A B0D0 11442 119C8 17476 1995C` | 以 a0 傳入未知 indirect callee | 物件範圍、目標 code/data、callee ABI |
| `9F74 A2EA A4CC B5F6 FD3E 10630 106E0 107C0 1333C 176A0` | 以 a0 傳至已捕獲 `9124`／`90B0`；後者可見把此值與 RAM slot+4 比較 | 不能由取址或 key 比較單獨證明 callback target ABI／完整執行域 |
| `1056E 1059C 105C4 105D0 105EC` | 一類 caller 將地址以 a0 交給 `1083C`，由 `1083E mv a5,a0`、`10840 mv a0,a1`、`10846 C.JALR a5` 作間接控制；另一類將地址以 a3 傳 `107C6` | 有 code-pointer 用途，不等於已取得目標本體、整個 callback domain 或 ABI |
| `D7A4 D7B0 D7BC D7C8` | 每地址兩處：a0→`D8E2`、a1→`D90E`；helpers 在選定分支再把地址作 a0 傳 `9124` | helpers 不直接由這些地址 load/store，鄰接 12 B 不能證明 12 B 資料物件 |
| `174EE` | `1764C` 把取址結果寫入 sp+16，sp 交給未知 callee | record ABI、地址是否 callback、目標 extent |
| `1979A 197BE 197F0` | 分別存 sp+72／sp+76／sp+60 的 pointer 欄位，附近 record 傳給 `18F56` 等 | 欄位目標 code/data 及後續 callee ABI |
| `19CA8` | a1 傳給未提供的直接 callee `19BF0` | 後續另一個 `128FE` call 的常數 96 不是此地址的 extent 證據 |
| `19DE0 19DEC 19DFC 1A0D8 1A69C 1AB1C` | 傳給未知 ROM／indirect callee | 附近 13／16／3 等數值只是引數，不能當成已證讀寫長度 |
| `19EA8 19EB8 19EC8` | 直接 indexed LBU，可見低 nibble masking | 提出局部 16 B carrier 候選；本輪未把其所有 incoming paths／aliases 完整證成，不納入 61 B 正式候選 |
| `19ED8 1A018` | shared `CB2E`／`CB32` 的多 register row/column LBU | 不用相鄰 table 間距猜 row 上界或原始 object extent |
| `1A078` | `CF5A` 直接 indexed LBU，位址含 RAM 來源 a4 的 shift 與 a3 | 後面的 REM／writeback 不能倒推第一次讀取前的 RAM 域；不猜 96 B 表 |
| `1A4E4 1A518 1A528 1A538` | 原碼與局部域證明的四份 finite LBU carrier | 僅 caller 讀取 coverage，無完整原 object 型別／extent 宣稱 |
| `1AAE8` | 首次 LW 在 REM7／writeback 之前 | 沿用既有 writer-review：u8 index0..255 需 1024 B，僅剩 280 B；缺 744 B 不填補，生命週期 invariant／ROM／alias 未閉合 |
| `1AB48` | `A146` fresh LBU gp+176，scale2 後 `A158 LHU` | raw u8 域需 512 B、image 剩 184 B；另一條路徑 AND3 寫回不等於生命週期不變量 |
| `1AB50` | `F8BE` 再讀 byte、`F8C6 SRLI5`、`F8D4 LBU`，保守 index0..7 | 可另證 8 B 候選；前一筆 byte 的非零檢查不能直接套用到重讀值，本輪未納入 61 B carrier |

精確各地址 reference PC、raw pair 與 consumer 指令由 machine ledger 定位。此分類的否定結論僅限實查 caller／context，沒有宣稱整個 image 沒有其他 references、writers、alias 或任意 indirect entry。最新 sealed66 inventory 沒有新增指向這 49 地址的直接控制使用；這只是該 inventory 的結果。

## 四份 literal：61 B 正式局部讀取 coverage

| Base | Bytes | 原碼讀取 | Index 公式與範圍 |
|---|---:|---|---|
| `1A4E4` | 16 | `1091C LBU` | `10900 LBU`，`((u8+16)&255)>>4`，0..15 |
| `1A518` | 15 | `10A64 LBU` | `10A38 LBU`，`(u8+1) REM 15`，0..14 |
| `1A528` | 15 | `10A90 LBU` | 同一次已計算 register，經分支到此讀取，0..14 |
| `1A538` | 15 | `10AAE LBU` | 同一次已計算 register，經另一分支到此讀取，0..14 |

REM 是 signed 指令，但 dividend 為 1..256，故沒有負餘數或 overflow 問題。normalization 至讀取間無外部 call。checker 逐 raw operand 與 256 個 source 值核對；actual315 直接控制入邊掃描沒有繞過 normalization 的讀取入口。兩個來自區域外的分支只到 `10ABE` restore／RET epilogue，raw bytes 另行核對。這不證明任意 mid-block／indirect entry 不存在。

四份 carrier 均與 actual315 storage 無重疊，保存原始 bytes／hash，不補零。建議未來保留原 `__address_*` 為 section-relative NOTYPE size0 view，另有僅涵蓋觀察 bytes 的獨立 OBJECT carrier；不補齊到鄰接地址或宣稱原始完整 object。checker 拒絕 -1／256／UINT32_MAX 的非 u8 source，以及 shift、REM denominator／opcode 的 raw mutation。

## E244 與必要 nested dispatch

[dispatch-proof.json](dispatch-proof.json) 及 [dispatch-relationships.json](dispatch-relationships.json) 綁定 sealed66 inventory、actual315 基線與原始 bytes。這部分從五個 initial case targets 開始，遇到另外四個可證 nested 域就核 guard 再續走所有表項，不依先前 bounded span 截停。

| JR | Guard | 有限 register index | Table | Words／bytes |
|---|---|---|---|---|
| `E244` | `E222 BLTU a5,a2,EBAA`，a5=4 | incoming a2 的 unsigned 值 0..4 | `1A13C` | 5／20 |
| `E27E` | `E26A BLTU a4,a5,E288`，a4=29 | `(current s0-43)&255` 的 0..29 | `1A150` | 30／120 |
| `E826` | `E812 BLTU a5,s0,E72E`，a5=82 | `(current s0-5)&255` 的 0..82 | `1A1C8` | 83／332 |
| `E974` | `E960 BLTU a5,s1,E99A`，a5=9 | `(current s1-1)&255` 的 0..9 | `1A314` | 10／40 |
| `EA6C` | `EA58 BLTU a4,a5,E99A`，a4=60 | `(current s0-14)&255` 的 0..60 | `1A33C` | 61／244 |

每處逐 raw opcode/register/immediate 核對 guard、base AUIPC／ADDI、scale4、ADD、LW、add-base、JR。E244 在 LW 與 JR 間插有 stack 保存與引數搬移，這些原始 instructions 亦被逐筆核對，沒有 clobber table base／offset register 的未知 call。五份 unsigned→signed guard 負例都由同一 raw proof core 拒絕。

189 word 共 756 B；每個 entry 保留 raw word、base、pre-JR 地址、清除 bit0 後的 target 與 ADD addend。所有真 targets 均是已知／新 CFG 的真 instruction boundary。相對 word 必須維持 `(target+addend-base) mod 2^32` 的 ADD32／SUB32 語義，不能任意搬動 raw table constants。局部 guard 是當次 index 的約束，不需要假設未知 callee 永久保持某 RAM 變數；原始 table bytes、正常 guarded entry、無 code/register corruption 是結論的條件。

72 個 unique targets 的新物理 union 為 `E246..EBAA`，2404 B／772 instructions，一次配置；原 sealed66 的 `E220..E246` 與 `EBAA..EBAC` 沿用。沒有用 linear hardcut 製造閉包。family-local 邊界 `E220..EBAC` 只用來把明示向外 tail 留作外部義務，不是完整原函式 extent。共享 code 及原 storage 不重複。

新 union 有 64 direct call sites、22 個仍未提供的 unique external code targets；它們的本體／ABI 不因此閉合。六條 explicit outward tail 的原 PC／raw edge 保留。actual315 被引用的已知 targets 都有 exact public provider，無新增 interior code view 需求；new66 的 targets 附 fragment base+offset。既有 `existing_code_section_relative_view_no_storage` 角色保留，不改 ABS、不配置新 bytes。

新 cases 有十組 PCREL：四組 nested table bases，以及 `FE08` 兩處、`99E8` 兩處、`954E`／`95BC` 各一處。後六組仍只是 address materialization；不憑位址或 bytes 猜物件／ABI。五個有限 dispatch 的已知直接 guard-bypass scan 都為空，範圍僅 actual315＋sealed66＋本次 cases。新增 cases 的 `unknown_indirect: []` 不代表原 sealed66 其他七個間接 sites 已解；ROM slot／callback 的內容與 ABI 仍未知。

## Host replay 與封存

依序在 W 執行下列三份 host scripts，可重建本目錄 JSON／contexts，會覆寫同名輸出。它們只讀原 BIN／ELF、使用 r2 靜態 disassembly、解析 operand 與有限整數集合，沒有 CPU stepper、執行 RV32、硬體模擬、網路或 native build。

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-successors-2026-10-20/materialized-review/inspect-materialized.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-successors-2026-10-20/materialized-review/classify-materialized.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-successors-2026-10-20/materialized-review/inspect-dispatch.py'
```

路徑預設為此 W snapshot；移交後不保證原路徑可直接重播。所有正式檔案由 `seal.json` 列 hash。Producer 的 native 整合及 actual ELF／negative checks 是另一個 scope，不能把本 host 靜態證據當成 target 執行、完整功能等價、硬體適用、可燒錄或 OTA 接受證明。README 與 seal 完成後停止本 scope 寫入。
