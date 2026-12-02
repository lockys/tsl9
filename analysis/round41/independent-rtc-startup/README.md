# R41 RTC 啟動獨立靜態審查

固定 Runtime V4.1.00 的 raw bytes、固定 canonical 與 fresh r2 三者逐指令相符。這是離線靜態證據，不代表執行或實體校正成功。

| 函式角色（僅方便閱讀） | 起點–終點（不含） | 位元組 | 指令 | 範圍 |
|---|---|---:|---:|---|
| startup | 0x1986a–0x198aa | 64 | 22 | 新移植範圍 |
| hardware_init | 0x198aa–0x19928 | 126 | 43 | 新移植範圍 |
| pwr_access | 0x18dca–0x18de0 | 22 | 8 | 新移植範圍 |
| clock_source | 0x18df2–0x18e1a | 40 | 13 | 新移植範圍 |
| backup_access | 0x18e1a–0x18e2e | 20 | 8 | 新移植範圍 |
| clock_or | 0x18e2e–0x18e3a | 12 | 5 | 新移植範圍 |
| clock_gate | 0x18e3a–0x18e5a | 32 | 14 | 新移植範圍 |
| write_counter | 0x18f74–0x18f9c | 40 | 14 | 新移植範圍 |
| write_prescaler | 0x18f9c–0x18fc6 | 42 | 15 | 新移植範圍 |
| calibrate_entry | 0x1950c–0x19512 | 6 | 2 | 新移植範圍 |
| read_counter | 0x18f1a–0x18f74 | 90 | 28 | 新移植範圍 |
| write_enter | 0x18ef0–0x18f02 | 18 | 5 | 新移植範圍 |
| write_leave | 0x18f02–0x18f1a | 24 | 9 | 新移植範圍 |
| calibrate | 0x18fee–0x19418 | 1066 | 329 | 新移植範圍 |
| existing_rcc_apb1 | 0x18e96–0x18eb4 | 30 | 12 | 既有本體，共享 alias |
| existing_rtc_wait | 0x18fc6–0x18fd6 | 16 | 5 | 既有本體，共享 alias |

新範圍共 14 個完整函式、515 條指令、1,602 位元組；25 個直接呼叫或 tail jump 都落在本輪範圍或兩個既有共享 helper。原始一個 C.JAL 位於 0x1988C，三個 tail JALx0 位於 0x18F98、0x18FC2、0x1950E；其餘是 32-bit JAL ra。兩個 AUIPC/ADDI pair 分別建立 0x196B0 未分析 callback 與 0x18F1A 本輪完整 callback 的地址，重新放置時必須保留符號 relocation。

證據：[static-evidence.json](static-evidence.json)、[可重現查核程式](audit_static.py)、[329 指令校正細約](calibration-contract.json)。原 Runtime SHA256 為 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；canonical SHA256 為 `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

## 已確認

0x1986A 先從 ROM 指標槽 0x40080 取得 provider，將未分析的 0x196B0 callback 地址放入 a0 呼叫，將返回 a0 的低 8 位寫入 GP+388，再執行 0x198AA。之後重新 LBU GP+388 作為 a0，重新讀 ROM 槽 0x40058，還原 frame 與保存暫存器，帶 a1=0x2000、a2=0x2EE00 直接 JR t1。這是 tail exit；原始 a0 不是初次註冊的完整返回值。

0x198AA 使用 32B frame，先清零 SP+0/4/8/12。依原順序呼叫既有 0x18E96、短 MMIO helper、四次既有 0x18FC6 wait，以及 0x1950C→完整 0x18FEE。最後構造 SP+0=實際 0x18F1A 地址、+4=0xFFFFFFFF、+8=0x03E83E80、+12=原先清零，向 ROM 槽 0x40074 傳 SP。+16..24 未由本體初始化；不能猜這是 ROM 所需結構的完整 extent。ROM 是否複製或保存指標仍未知，此 stack 指標不能被擅自延長生命週期。

0x18F1A 以 LHU 讀 0x40002818 與 0x4000281C，每組要求連續兩讀相同，高半字前後不一致時重讀低半字，返回 (high<<16)|low。它無額外依賴、無 timeout。0x18F74 和 0x18F9C 保存原 a0，呼叫 0x18EF0 進入寫入狀態，以 SH 寫入兩個半字，再 tail jump 0x18F02 清 mask0x10；兩者保留 32B frame 與 RA/輸入保存順序。

0x18FEE 不是簡單 delay。它一次 LW GP+112 作 clock，保留 signed DIV、RV32 wrapping MUL/shift、fresh LBU/LHU/SB/SH、80B frame，以及六次 0x18F1A 呼叫。第一階段最多四次完成的校正嘗試，但內層 bit15 等待與 counter 值變更等待都無界。後面仍有兩階段校正。0x1940E RET 後的 0x19410/0x19414 兩條 decrement/backedge 路徑屬於同函式，完整終點為 0x19418。細部運算、每階段記憶體存取順序及分支列在 calibration-contract。

兩個既有本體 0x18E96（30B）與 0x18FC6（16B）應透過 hidden alias 共用。新增 alias 會改變兩個物件容器 hash；不能因此聲稱原物件不變。後續須分別證明舊本體 bytes 保存、alias 同 section/value/size、C ABI/global visibility 與新 relocation 實際綁定。

## 推論與未知

「校正」、「counter」及 helper 角色只描述指令結構，不證明 MCU 型號、實際 RTC/clock register 身分、clock 單位或校正精度。ROM 0x40080/0x40058/0x40074 prototype、callback 參數與保留方式皆未知；0x196B0 僅保留 relocation，沒有進入本體。也未證明新版 GP/RAM/IRQ/stack/placement 或 OTA 相容。

## 原生驗證結果

獨立 RED/GREEN、shared alias 及十二物件平台已通過預期檢查，完整結果與限制在 [verification.md](verification.md)。C 平台 36,604B、C++ 平台 36,724B；24 個 public 定義、2 個 hidden alias、37 個明示未定義項、257 個 relocation。舊 114 函式逐位元組保存，9 個舊 raw object SHA 不變；board/events 兩個容器因真實 alias 有意變更，原本體保持相同。這些是可重定位 ELF 物件，不是最終可燒錄 BIN。

全程未執行原 BIN、重建 target、模擬器或實體操作，也沒有以 dummy callee／RAM 或 linker 地址強行生成最終 BIN。未進入身分鏈、service callback、受保護 dispatch 或 secret 常數。最終封存另以獨立 live audit 檢查來源、物件、文件連結及 product phase。

