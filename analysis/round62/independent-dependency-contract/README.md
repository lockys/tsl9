# R62：兩個相依函式的獨立靜態契約

先在獲准最大 code windows 內，依 returning-call 抽象 CFG 尋找最小完整範圍，再對窄化結果做**一次** fresh r2 batch，以獨立 RV32/RVC immediate decoder、原始 bytes、canonical 交叉核對。結果 **172B／53 條指令全部相符**，無需擴大 admission、沒有 canonical 衝突，也沒有漏掉 RET 後可達區塊。本輪沒有讀取引用資料或下游函式本體、編譯／執行／模擬 firmware、連網／接硬體，亦未改父方 staging、產品或舊封存。

| Root／獲准最大 end | 最小完整範圍，end exclusive | 指令／bytes | 出口 |
|---|---|---:|---|
| `17A22`／`17D52` | `17A22..17A84` | 29／98 | `RET17A82` |
| `95EC`／`9770` | `95EC..9636` | 24／74 | 非零尾至 `9388`；零路徑 `RET9634` |

兩個 CFG 的全部53節點皆 syntactic reachable，合計51個 instruction edges，所有本地目標都是指令邊界，沒有跨 end fallthrough。這只證明在「opaque call 正常返回」抽象下的程式形狀，不能證明語義路徑實際可行、呼叫者／被呼叫者 ABI、終止或實體可用性。沒有閱讀最大窗口中未到達的其他函式。

機器證據：[static-evidence.json](static-evidence.json)；重現程式：[audit_static.py](audit_static.py)；[contract.json](contract.json) 分開列已確認、推論限制與未知。固定 Runtime base=`8000`、SHA256=`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；canonical SHA256=`82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。全檔 hash 僅供身分核對，不解讀資料內容。

## `17A22`：保留部分初始化與先讀後寫

- `17A22` 配置32B frame。`17A28` SH `1267`（`04F3`）到SP+4，`17A2E` SB3到SP+6。
- `17A32/17A36` 是 I-form address pair，原 target=`2000C91C`；`17A3A` 以 LW+8讀取原 `2000C924` word。R61 已見 `17D52` 在 `17D8A/17D8E` 把原 C920 word 保存到 C924，然後於 `17D92` 直接呼叫本函式。本輪僅核既有程式地址／訪問身分，沒有讀取 C924 的內容。
- 將該 word 依低至高 byte 寫到 SP+7、+8、+9、+10，但**每個 byte 均先 LBU 後 SB**：讀點 `17A3C/17A52/17A62/17A6A`，寫點 `17A46/17A56/17A66/17A76`。讀取前這些 bytes 未在本函式顯式初始化，不能把它們當零或刪作無影響的死讀。
- `17A72` 只將 SP+15 清零。傳出的 a0=`SP+4`；若只看SP+4..15這段，SP+11..14沒有顯式寫入。不能擅自補成完整零初始化 record、猜定傳遞長度或允許 provider 保留這個 stack pointer。
- `17A70` 才保存RA；`17A7A` **4B JAL rd=1→12864**。呼叫前 a3 保留先前SP+9的讀值，a4保留先前SP+10的讀值，a5為 snapshot 的最高 byte；a1/a2沒有在此函式重設。這是原寄存器效果，**不等於已證明這些都是 callee 的 formal arguments**。
- 返回後僅恢復RA/SP並RET，保留 callee 的 raw a0。沒有宣稱傳送成功、資料已複製或指標壽命已延長。

目前產品 `src/target_can_transmit.h:9` 已以 `__asm__("tsl9_runtime_unported_12864")` 宣告 public carrier。此 declaration 可核名稱身分，不能單獨證明完整 register／ownership ABI；本輪沒有解讀 `12864` 本體或重新證明其86B實作。

## `95EC`：保存 pointer 後分支，保留兩種出口

`95EC` 配置16B frame，a0=3，在 `95F2` 使用 **2B C.JAL rd=1→93EE**。`95F4/95F8` 是 S-form word-write PC pair，將 raw 返回 a0 寫至原 `2000BECC`，**先寫後判零**。這和 R61 `94E6` 的 PC pair 指向相同數值身分；不因此推得物件配置、同步或 provider 成功。

非零分支按原序寫 pointer halfwords：`9602 +0=1165`、`960A +2=130`、`9612 +6=1465`；`9616` 已恢復RA後，再寫 `961C +4=0`、`9620 +8=150`、`9624 +10=0`、`9628 +12=0`，恢復SP後由 `962E` **2B C.J rd=0→9388**。不把常數轉為實體時間單位，也不把 pointer 稱為已配置成功。零分支由 `9630..9636` 恢復RA/SP並RET，a0仍為0；非零尾路徑的最終回值取決於下游，不能統一成成功碼。

本輪共3個直接跨 body 轉移：4B JAL rd1一處、2B C.JAL rd1一處、2B C.J rd0一處。PC pairs合2組（I1／S1），**沒有 GP 指令、間接呼叫或直接 ROM operand**。下游可能仍依賴ROM／GP，但本輪不追讀、不以陰性掃描否定此依賴。

## Caller、界線與封存

R61 `17D92→17A22` 為直接呼叫。`95EC` 則是 R61 的 `10EA2/10EA6` 生出的 address operand，之後交給9102；本輪不把它宣稱為已被實際呼叫的 callback。所有原 C91C／C924／BECC 地址只作數值身分，最小訪問 window 不是 allocation、struct 或實體RAM證明。

最終 host checker 第一次寫 receipt 後，JSON readback已相等，但最後 member guard 誤用 Path subscript 而非 path join，發生 TypeError，故該次未封存。已修正本機 checker；前次5110B receipt 的 exact text與SHA在最終receipt內保留為失敗前像。原 firmware／靜態證據沒有改動，亦沒有重跑 fresh r2。

本包仍只讀 R61 live：343 files／237 inputs，manifest SHA256=`6c2b06cbd1e515a15926b8d35a593b5f214748eb1eb0757f87646fe014191880`。保留指令原序、raw回值與 partial frame，並不能補足 final linker／provider／stack／hardware 證據；本輪沒有產出可燒錄 BIN。[final-audit.json](final-audit.json) 封存5個先決檔與輸入 guard，全包恰6個非build檔案，封存後停止修改。
