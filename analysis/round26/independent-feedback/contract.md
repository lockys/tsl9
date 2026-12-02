# R26 獨立核對：提示樣式建構契約

範圍：固定 server Runtime V4.1.00 的 0x9432、0x93EE、0x9388、0x93CC，另記錄鄰接 0x94CC 的 callback 狀態。僅本機靜態分析；未執行或 emulate 原 BIN，未連網、連接硬體或產生可燒錄結論。

## 證據身份

[feedback-evidence.json](feedback-evidence.json) 保留 118 條指令的 VA、檔案 offset、原 bytes、opcode 與五個獨立區段 SHA-256。Runtime 76800 bytes，base 0x8000，SHA-256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc。Canonical SHA-256 82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8。fresh r2 6.2.4 的 pDj 350 @ 0x9388 與 canonical 的 address/bytes/opcode 一致；所有指令 bytes 另直接核對原檔。

| Entry | 原檔 offset | 範圍 bytes | SHA-256 |
|---|---:|---:|---|
| 0x9388 | 5000 | 68 | 6be01d2a5bf099e10fb04331cf6bf7fdd1eba83cfa83ee96650264cb5b47b006 |
| 0x93CC | 5068 | 34 | d084a89cb56a7be25a29665b18ef114ed46b2aa859f0d27190e2fa259c2cf802 |
| 0x93EE | 5102 | 68 | 9661998c5712dc67a0267b7344b505e16387e22181da8045dbc305113f797669 |
| 0x9432 | 5170 | 154 | 1775db1ac779b1a1519b72bb2a6d48187b0f45917e81a962517781182a26797d |
| 0x94CC | 5324 | 26 | 375661a62a210ad1250d97292ba749088141798fd6a2293b85c7137af6ecc98d |

## 0x9432：先比較 raw32，再決定樣式

1. 保存 raw32 a0；0x943E 用 unsigned 19 < a0 決定 large 分支，絕非先截成 byte 再比較。
2. raw32 <= 19：0x9442 low8(a0)，0x9446/0x944A 計算 low8(count + 1)，交 0x93EE；在這條路徑 count 已限制 0..19，所以 allocation 長度等於 (raw32 + 1) * 6。
3. 先將 ROM112 回傳 a0 以 word 寫到 0x2000BECC @0x9454，再於 0x9458 判斷零。零直接返回；不讀 config、不啟動 MMIO。
4. 非零時，i 從 0 遞增並於 0x9494 截 low8，每項依序寫 halfword [3000, 40, 80]，sites 0x9488、0x948C、0x9490，間距 6 bytes。
5. 迴圈結束，以原 raw32 * 6 計算終止位置，僅在 ptr + 6 * raw32 @0x9478 寫 zero halfword；該項剩餘 4 bytes 不被寫入。raw32=0 的 allocation 為 6 bytes，只寫首 2 bytes。
6. raw32 >19：0x949C/0x949E 交 2 給 allocator，ROM112 請求 12 bytes。先 word-store 回傳 pointer @0x94A4，再於 0x94A8 判零。非零時只依序寫 4 個 halfword [3000, low16(raw32), 0, 0] @0x94B0/94B4/94B8/94BC，最後 4 bytes 未寫。
7. 兩條非零路徑最後 tail-call 0x9388；其不修改 a0。**所有正常返回路徑的結果 a0 都是 ROM112 回傳 pointer，包含 0。** 這只是暫存器觀察，不宣稱原始 C 函式一定以有意義的型別宣告該返回值。

raw32 範例：20、255、256、0xFFFFFFFF 都進 large；0xFFFFFFFF 的第 2 halfword 是 0xFFFF。不得把 256 先截成 0，或補齊 allocation 尾端未寫 bytes。

## 0x93EE：釋放舊樣式再配置

- 0x93FC word-load 0x2000BECC。若零，直接配置；不清 0x2000BEC8、不 stop。
- 非零：以原 pointer 呼叫 ROM table offset 104 @0x9408；返回後依序 word-store 0 到 0x2000BECC @0x940E、0x2000BEC8 @0x9416，然後呼叫 0x93CC @0x941A。ROM104 的回傳資料未被消費。
- count 保存於 s0；0x941E 使用 MUL 計算 count * 6，維持 32-bit wrap。若直接呼叫 allocator，count 不限 byte。
- 0x9430 tail-call ROM table offset 112，a0 是上述長度，回傳值是 allocation pointer。
- ROM104 與 ROM112 的程式實作、allocator 可用範圍、allocation 清零與 failure 條件未由這段 caller 證明。不得自動補零或承諾配置成功。

## 0x9388 與 0x93CC：完整順序與寬度

0x9388：
- word-load GP+84 (=0x20004054) @0x938C，byte-load cfg+2 @0x938E，再 byte-load 0x2000BEC0 @0x9396；OR @0x939A 後判零 @0x939C。
- 兩者 OR 為零即返回，保持傳入 a0。
- 非零：byte-clear 0x2000BEC2 @0x93A2、byte-clear 0x2000BEC1 @0x93AA、word-clear 0x2000BEBC @0x93B2，順序不可重排。
- halfword-write 0 到 0x40000424 @0x93BA，halfword-read 0x40000400 @0x93BE，halfword-write (old | 1) 到該位址 @0x93C6。
- read 的 bit0 未被消費，bits1..15 必須保持；高16位不被消費。不修改 a0。

0x93CC：
- halfword-write 0xFFFF 到 0x4000042C @0x93D2；
- halfword-write 0 到 0x4000043C @0x93D6；
- halfword-read 0x40000400 @0x93DA；
- halfword-write (old & 0xFFFE) 到該位址 @0x93E8，只有 bits1..15 被消費；
- 不修改 a0。

這些位置證明記憶體存取與位元操作，無法單獨確認 MCU 型號、timer instance、引腳、音效/燈光/蜂鳴器等實體用途。名稱「提示/脈衝」為沿用工作模型的推論名稱。

## 不完整資料與 prefix 邊界

- backend HALT/TRANSFER 應立即停止，先前 stores/calls 保留，不做交易式 rollback。
- allocator 的 partial-known pointer 必須先按原 sw 寫入 BECC（保留 known metadata），才做零判斷；不能因 pointer 尚未 fully-known 而省去這項已發生的 store。
- pointer 的已知某個 bit=1 足以證明非零；仍需在真正解參考（0x9478、0x9488 或 0x94B0）取得確定地址。全0但含 unknown bits 不足以證明零。
- start 必須先讀 cfg+2 與 registered byte，才 OR；其中一方有已知非零位時，可證明 OR 非零，即使另一方未完全已知。這不允許跳過後一個 load 本身。
- oldptr 非零可由已知1位證明，但呼叫 ROM104 如要保留 partial argument，call contract 必須攜帶 argument-known mask。現有 DA call 只有 uint32 值；若不擴充，必須在該 external call 之前保守停止，而不能把未知 bits 宣稱成已知。
- target 實機讀寫本來有實值；known-mask/HALT 是離線分析模型的證據邊界，不能當作原韌體分支。

## 0x94CC：相關 registration 狀態

0x94D8 byte-store 1 到 0x2000BEC0；0x94DC halfword-store a2 到 0x2000BEC4；0x94E0 word-store a1 到 0x2000BEC8；0x94E2 設 a0=0；0x94E4 tail-call 原 a0 指定的 callback。未包含 callback 的實作與 target 位址繫結證明。

## 現有模型差異與待查項目

- can_receive.c 的 build_pulse/allocate_pulse/stop_pulse/start_pulse 在所核對的 fully-known 路徑、store order、raw32 branch、low16 large 值、alloc-null、MMIO width 上一致。
- can_receive.c 的 CR_PULSE_BUILD/START/STOP 沒有 result_defined；相對原暫存器行為，缺少上述 a0 結果。這是現有模型的省略，不據此推稱外部 ABI 一定需要回傳。
- general_helpers.c 的 pattern_allocate 在 ROM112 之後立刻要求 FULL，會先於呼叫方 sw 停止；不能保留 partial allocation pointer 的 store prefix。pattern_submit 對兩個 byte eager 要求全 known，比 OR 的最小消費條件保守。
- general_helpers.c 的 MMIO read 使用需知 mask 65534，符合強制覆寫 bit0 的原指令。所有 MMIO width 應維持 2 bytes /16 bits；不同 backend 現有單位需明確轉換。
- 需要以獨立測試驗證新 freestanding 實作：0/1/19/20/255/256/raw32最大值、MUL wrap、alloc-null、free/clear/stop/alloc 全 prefix、各寫入失敗、MMIO bit0 unknown、partial pointer 先 store 後 halt、live cfg pointer 與 OR 消費邊界。
- 未驗證 BSP、ROM provider、原地址 callback→linked wrapper、linker layout、IRQ、實機 timing、BLE OTA 封裝或可燒錄 BIN。

