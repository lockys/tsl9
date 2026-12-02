# R57 獨立 memory／GP／linker witness

本包只整理已交付來源、既有 authored ET_REL 與封存 metadata；沒有讀取新的原始函式或資料、編譯或執行 target、模擬 CPU、連網、接觸硬體或改動產品。封存時 live 產品為 **R56，315 files／224 C/H/PS inputs**，manifest SHA256 `4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08`。父流程正在進行的 R57 host checker 不屬於這個產品身分。

## 已確認的證據

- [gp-rows.json](gp-rows.json)：130 筆現有 GP 使用，包含 **74 筆直接存取（41 read、33 write）及 56 筆 address-only**。直接存取寬度為 68 筆 1 byte、3 筆 2 bytes、3 筆 4 bytes。每筆都有來源行、原始 PC、函式及 Runtime／BOOT 分類；GP 初始化另列。所有原始 PC 以既有函式範圍加 authored ELF offset 對照，有原始 PC 註解者再逐筆交叉核對。兩語 ELF 的 GP 指令亦一致。
- [witness.json](witness.json)：**36 個 numeric identities、6 個 linker contracts、152 對 numeric HI/LO**。152 對在兩語 ELF 都有真正 type23 HI 及指向自己 HI 位點的 LO anchor；LO 為 109 個 type24、43 個 type25。LO 本身可確認 37 read、43 write、72 address-only。各筆保存 base、全部實際 addend、原始 HI/LO PC、來源行及可確認寬度。
- 同一份 witness 另列 **21 筆 GP address 之後立即發生的固定存取**：10 read、1 write、10 pointer-load。這些不會回填成原本 56 筆 address-only 的猜測長度，也不追蹤載入指標所指向的未知範圍。
- R56 的 C/C++ 平台及全部 52 個 component objects 只讀核 hash；未執行 producer。所有固定 window 都只是已觀察位元組或它們的 envelope；未知 dynamic extent、allocation、ownership、lifetime 一律沒有因此成立。

## 原始範圍與差異

範圍只來自 sealed R51 reset metadata，未讀 initialized data 內容。區間使用 `[start,end)`。

| 項目 | Runtime | BOOT |
|---|---|---|
| GP／SP | `20004000`／`20010000` | 相同 |
| data load | `1A7E0`，136 bytes | `3E90`，104 bytes |
| data | `20004000..20004088` | `20004000..20004068` |
| BSS | `20004088..2000C950`，35016 bytes | `20004068..200099A0`，22840 bytes |
| ROM entry | `40000` | `40000` |

33 個 SRAM numeric bases 都落在 Runtime 原始 BSS，全部落在 BOOT 原始 data/BSS 外；另 3 個既有表／常數地址在兩者之外。這不是新版 linker placement 或實體 RAM 證明。74 筆直接 GP 存取在 Runtime 是 5 筆 data、69 筆 BSS，在 BOOT 則全部是 BSS；因此兩套 reset metadata 不能互換。範圍 classifier 沿用既有 API 的保守 uint32 endpoint 定義：one-past endpoint 超過 `FFFFFFFF` 即 wrap，連最高位址的 1-byte point 也回 wrap。

六個仍需真正 linker witness 的名字是 `__tsl9_data_load`、`__tsl9_data_start`、`__tsl9_data_end`、`__tsl9_bss_start`、`__tsl9_bss_end`、`__tsl9_rom_entry`。JSON 分別保存 Runtime／BOOT 原值；沒有替新版映像自動指定它們。

## Alias、指標與必須保留的未知

- **C790 共用**：bridge、config/storage 與新增 BLE callback 都使用同一個 `__tsl9_config_records = 2000C790` 身分，不新增 storage alias。現有直接 LO 存取只證明某些 1/2-byte 操作，不能推出完整結構。
- **另一個 numeric coincidence**：`__tsl9_state_bfb4 + 512 = 2000C1B4`，等於 `__tsl9_can_aux_state` 的 original base；原 HI PC `82AC`。這是同位址證據，仍不等於兩個獨立 allocation，也不證明共享 ownership。
- **C91C + 52**：`1836C..18384` 的原指令將 `a2=52`、`a1=0`、地址 `2000C91C` 交給 ROM `40048`。HI addend 只有 **0**。`C91C + 52 = C950` 確實等於 Runtime 原 BSS end，但 ROM 參數單位及副作用未知；witness 維持 address-only／bytes=0，只保存 raw operand 與 conditional byte-unit endpoint。
- **GP+384**：`84CC` 產生地址 `20004180`，`84D0` 讀取 4-byte 指標後由間接呼叫使用；位置屬原 BSS 不代表 zero loop 產生了可呼叫指標。來源、初始化順序、實際 provider/ABI 仍缺直接證據。
- **RAM0／RAM4**：`8198` 與 `18496` 分別讀取 `20000000`／`20000004` 的 4-byte callback pointer；兩者都不在原 copy/zero 範圍。它們的 provider population 尚未證明。
- **RAM8 更正**：`20000008,4` 只出現在舊 R51 的 host 合成負向範圍測試。本輪沒有找到已交付 native 來源的實際 load/store PC，因此明列 synthetic negative control，**不宣稱 observed provider 或決定保留區**；不修改舊封存證據。
- 已知 scheduler 的原 180-byte window 終點是 timer base `2000BEBC`，以及 CAN slots 的原 window 終點是 aux base `2000C1B4`，都只能當邊界／相鄰身分線索；本包沒有新增原始內容或把這些轉成新版 allocation。未知間接指標、ROM 呼叫單位、動態索引、stack/IRQ 最壞深度與實體 RAM/ROM 身分仍需另外的證據。

## 對 ET_EXEC／BIN 真正有幫助的下一步

1. 把這些 witnesses 作為離線檢查的輸入，分開驗證 GP numeric identity、point/window coverage、wrap、pointer-provider 缺口；metadata 一致的 `OK` 不能升格成硬體／ABI 通過。
2. 先取得新版 data/BSS／GP／SP／vector／ROM 的可信 linker-placement 與記憶體容量證據，並處理數值重疊；不可用 dummy、任意原地址綁定或最小 window 充當 allocation。
3. 再確認 initialized data 中的指標重定位、RAM0/4 與 GP384 等 provider 的建立時序和有效目標。本輪不讀該內容，也不以 coverage 取代 provider 證據。

## 重現與封存

`audit_witness.py` 只讀上述已存在的 C/H、metadata 與 workspace ET_REL，產生兩份 JSON。`final_audit.py` 不重跑 native producer，核對輸入 hashes、真實 live 315 members、row/schema／原 PC 完整性及本包六檔後，寫入一次 [final-audit.json](final-audit.json)。最終 receipt 的身分是 **R56 live、R57 independent evidence sealed before any R57 product copy**。封存後不再重跑寫檔腳本或修改此包。
