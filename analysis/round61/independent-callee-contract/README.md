# R61：事件相依函式的獨立邊界與控制流程

本輪只對獲准的八段原始 code 做一次 fresh r2 靜態反組譯，再以獨立 RV32/RVC immediate decoder 核對控制轉移、原始位元組及 canonical。結果為 **8 個完整範圍、1,252B、442 條指令**，每條都相符。沒有執行或模擬原碼／重建碼、編譯 target、讀取所引用資料內容或下游未獲准本體，亦未改產品、父方 staging 或舊封存。

完整機器證據在 [static-evidence.json](static-evidence.json)，重現程式為 [audit_static.py](audit_static.py)。它只讀下列範圍的 raw code；原 BIN 全檔 SHA 僅用於輸入身分核對。固定 Runtime base 為 `0x8000`，SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；canonical SHA256 `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

| 完整範圍（end exclusive） | 位元組 / 指令 | 框架及出口 |
|---|---:|---|
| `8386..843A` | 180 / 68 | 80B；`RET8434` 後仍有 `8436..843A` 回到 `83BE` |
| `10BDC..10C16` | 58 / 22 | 16B；`RET10C14` |
| `10CFE..10D2E` | 48 / 16 | 32B；`RET10D2C` |
| `10D2E..10F74` | 582 / 207 | 48B；`RET10EEE`、尾呼叫 `10EAC→9102`／`10F66→10AF6`；RET 後區塊可達 |
| `17DFA..17E26` | 44 / 13 | 無新框架；`17E22` 為 **4B JAL x0**，尾至 `17D52` |
| `94E6..952C` | 70 / 23 | 16B；非零路徑尾至 `9388`，零路徑 `RET952A` |
| `10AF6..10B5C` | 102 / 40 | 32B；`RET10B5A` |
| `17D52..17DFA` | 168 / 53 | `17D76` 先尾至 `9102`；另一分支才配置 16B；`RET17DC4` 後仍有可達區塊 |

每個範圍的全部指令在「被呼叫者正常返回」的抽象 CFG 下都可達，所有本地分支／跳躍目標都落在指令邊界，沒有跨 end 的 fallthrough。這是**語法層級的閉合證據**，不能證明每條路徑實際可行、間接指標可呼叫、被呼叫者必定返回或整體必定終止。八圖合計 442 節點、457 個 instruction edges、82 個 lexical blocks；原始 edge 清單保留於 JSON。

直接跨 body 轉移共 15 處：12 個 4B JAL（8 個 rd=1、4 個 rd=0）、2 個 C.JAL、1 個 C.J。另有 15 個間接呼叫與 28 組相鄰 PC pair（I19／S9），全部 own-source HI/LO、原始計算目標及直接 load/store 寬度都保留，沒有讀取目標內容。這些 target 是原映像的數值身分，不是新分配或 C 結構證明。

初始最大窗口的兩項缺口已由父方明確擴充 code admission：`17E22` 的 4B 指令需要 end=`17E26`；`952A` 的 2B RET 需要 end=`952C`。初始 `8386..8518` 最大窗口所見 canonical `8516 illegal/4B` 會越到 `851A`，但**真正函式止於843A**，因此本輪沒有該衝突，亦沒有 fresh 讀取該鄰接點。canonical 保持原樣；沒有為了吻合而改動解碼輸入。

## 已確認的資料流與重建限制

- **`8386`**：`8394/8398` 指向原 `2000C790`。兩輪索引 0／1、步距 4，讀每槽 halfword+2、byte+4／+5；檢查 halfword 不等於 `FFFE`、byte+5 等於2、byte+4 非零。這些欄位跨 stride 的重疊原樣保留，不推成兩個已知大小的結構。輸入長度以 unsigned 比較 cap30，之後截低8並帶到下一輪。`8390 SLLI32`、`839E SRLI32`、`83BA OR` 後才於 `83F0 SH` 截16，**先截成uint16再byteswap會改變 bits16..23 非零的輸入行為**。`8402` fresh-loaded ROM4004C 的 operands 是 SP+2、原輸入指標、cap 值；其單位／ABI 未證。`8414→8CFA` 使用 halfword、192、SP、cap+2，之後 a0 明確改成來源 byte+4，不能把8CFA回值宣稱傳送成功。
- **`10BDC`**：原基址 `2000BFD0` 的 +8 word 先判零。非零分支以當時指標的 halfword+32 呼叫由 ROM4017C 載入的函式；之後從 ROM40068 重新載入另一指標，並且**重新讀取 state+8** 作 a0，呼叫後才清 state+8。不能假設兩次 state pointer 相同、清除前已釋放成功或原 null 路徑回傳統一狀態。
- **`10CFE`**：SP+12 的 halfword=6、SP+14 為 incoming a0 低8，正好初始化三個 bytes；其餘 frame 不補零。讀原 `BFD0+6` halfword 作 a0，先清原 byte+4，再以 a1=240、a2=SP+12、a3=3 呼叫 `13CAC`；保留原回值。
- **`10D2E`**：entry48B 保存 RA 與 s0..s7；state+8 非零／零兩大分支共用完整 epilogues。所有原 pointer／byte／ROM load 保留 fresh 次序。經 GP+92 讀出的指標使用三個43步距的候選；ROM4003C／40040 的 raw 回值只控制原分支，沒有把它們命名成已證的 compare／clear ABI。三次 ROM4004C 的 a2 原 operands 為6、24、10，目的相對位置為3、9、33；不推導外部單位或成功。`10E54→12EF6` 僅保留 target；不解其本體。另一條路徑以 incoming index 乘12 的 wrap32 位址讀取資料、呼叫 `10AF6` 後 fresh 讀 state pointer，再把 byte+35 加1後 SB。RET 後的零 pointer 分支仍掃描43步距，對 byte+10 先檢查 `>9`，再加1並依 candidate byte 是否為零回跳。所有索引與 pointer extent、GP+92 provider／ROM effects 仍未知，沒有補 bounds、修復 pointer 或改寫 loops。
- **`17DFA`**：先 SB incoming a1 低8 到原 C91F，再清 C91E；incoming a2 為零時，才把 a0 與 fresh C920 word OR，隨後 SW C920。最後 a0=0，以4B JAL x0尾至 `17D52`；不能統一成固定成功回值。
- **`94E6`**：`94EC` 的 C.JAL 呼叫 `93EE`，原 a0=3。回傳值先 SW 原 `2000BECC`，再判零。非零指標才依原順序 SH offsets0/6=435、2/4=80、8=130、10/12=0，再恢復SP並 C.J 尾至 `9388`；零值經 `RET952A` 返回。不把未知 pointer 稱為已配置物件或啟動成功。
- **`10AF6`**：沒有 direct callee，四次 fresh indirect call 來自 ROM40128、4004C、4010C、4012C。32B frame 僅明確初始化 SP+2、+4、+6、+8、+12 的部分欄位，且指標／回值／資料生命週期由外部 provider 決定。原結果分支與 raw return 不重寫，不能因 source 形狀推得 ROM allocation／ownership ABI。
- **`17D52`**：先讀原 C92A／C93C byte gates；命中才以自身位址、0、100、0 尾呼叫 `9102`，此時尚未配置16B。另一支保存 C920 word 到 C924，再呼叫未解的 `17A22`，之後重新讀 C920 與 C91E／C91F。`17DE6/17DEA` 的 SH `0x0300` 同時寫 C91E與C91F，接著清 C920；`17DF6` 是 **2B C.JAL self-recursion，舊16B frame尚在**。其後仍回 `17DB0`，counter 低8加1寫回。不能證明 opaque `17A22` 不改狀態、遞迴一定終止或實體 stack 足夠。兩個 self-address pair `17D6E/17D72`、`17DD2/17DD6` 若移植，必須保留真 symbolic HI/LO；不能讓 same-section 提前組譯結果冒充 relocation 證明。

所有以 s-register／GP 跨 call 保持值的靜態說明，都以外部被呼叫者遵守相應保存契約為條件；本輪不宣稱原 ROM 已符合完整 C ABI。沒有將長度 operands、100／20 或其他常數轉為實體時間單位。

## 已有 caller 與未閉合邊界

依已封存 R60 證據，`8386`、`10BDC`、`10CFE`、`10D2E`、`17DFA` 共被直接呼叫11次。**`94E6` 是 `121C6/121CA` 生成的 address operand，再交給9102；它不是 R60 的直接JAL，也不因此證明被呼叫過。** 本輪新增兩個 transitive body 只涵蓋明確批准的 `10AF6`、`17D52`。

`12EF6`、`17A22` 仍僅作 target，ROM、外部 callback、state pointer contents 與 referenced payload 都沒有往下讀。原 `C790` 與既有 config-record numeric identity 相同可作符號共用線索，但 allocation／ownership／同步未證；原 `C91C` cluster 與 GP+92 也只保留已見存取與數值身分。下一步可將這些完整本體移植並逐位元組核對 native relocation；仍需真正 provider、linker／layout、IRQ／stack 及硬體證據才能討論可燒錄 BIN。這輪沒有產生此種 BIN。

最終 host checker 第一次因文字期待將 shift immediate 寫成 `8`、而 fresh／canonical 都實際渲染成 `0x8`，在寫 receipt 前中止；已校正這兩項字串期待。原 raw 解碼、靜態 producer 與機器證據完全未改，也未重跑 r2。

本包只讀見 R60 live 337 files／234 inputs，manifest SHA256 `2c5a3a9ff68fbe174e5d7d6186cc76bb6a303db4ddf6ad8d0d9aaaf5655e1d31`；本包不冒稱父方後續交付已完成。[final-audit.json](final-audit.json) 封存本包5個先決檔案與輸入 guard，之後停止改寫。
