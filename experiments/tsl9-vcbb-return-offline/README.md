# VC-BB 後續：從 0x1240c 到返回指令的靜態有界追蹤

## 身分及範圍

承接 [`NONZERO-TRACE.md`](../tsl9-vcbb-successor-partial/NONZERO-TRACE.md) 的 `0x11cc6 → 0x1240c`，不主張已證實 VC-BB 的實際綁定。固定輸入為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，大小 76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。映像基址採既有 `0x8000`：位址 `0x1240c` 對應檔案 offset `0xa40c`。以下均是靜態推導，不是執行觀察。

## 連續原始 bytes 及指令

完整區間 `[0x1240c, 0x1244a)`，62 bytes：

```text
b707040083a7c71283454400130584008297b7070400bc5722858297a167a58fb250225492540259f249624ad24a424bb24b224c924c024d3e8545618280
```

下列逐指令文字對照既有 [`evidence.json`](../../analysis/registered-callbacks-2026-10-24/evidence.json)，兩個間接呼叫及返回另由本目錄測試獨立按 CR 位元欄位解碼；並非所有資料指令皆獨立解碼。

```text
1240c b7070400 lui a5,0x40        12410 83a7c712 lw a5,300(a5)
12414 83454400 lbu a1,4(s0)       12418 13058400 addi a0,s0,8
1241c 8297     jalr a5            1241e b7070400 lui a5,0x40
12422 bc57     lw a5,104(a5)      12424 2285     mv a0,s0
12426 8297     jalr a5            12428 a167     lui a5,0x8
1242a a58f     xor a5,a5,s1       1242c b250     lw ra,44(sp)
1242e 2254     lw s0,40(sp)       12430 9254     lw s1,36(sp)
12432 0259     lw s2,32(sp)       12434 f249     lw s3,28(sp)
12436 624a     lw s4,24(sp)       12438 d24a     lw s5,20(sp)
1243a 424b     lw s6,16(sp)       1243c b24b     lw s7,12(sp)
1243e 224c     lw s8,8(sp)        12440 924c     lw s9,4(sp)
12442 024d     lw s10,0(sp)       12444 3e85     mv a0,a5
12446 4561     addi sp,sp,48      12448 8280     ret
```

## 有界控制與資料流

* `0x11cc6` bytes `99a7` 獨立解碼為 C.J，目標 `0x1240c`；此入口之前的條件與未知呼叫見前報告。
* `0x1240c..0x1241c` 載入 word `[0x4012c]` 作間接呼叫目標，呼叫時 `a0=s0+8`、`a1=zero_extend(byte[s0+4])`，返回位址 `0x1241e`。slot 的內容、呼叫行為、是否返回均未知。
* **僅若第一個呼叫正常返回且所需狀態有效**，`0x1241e..0x12426` 從 `[0x40068]` 重新載入目標，`a0=s0`，在 `0x12426` 間接呼叫，返回位址 `0x12428`；此處未重新設定 a1。它不保證返回，也可能修改記憶體；不將 slot 命名為確定的 API。
* **僅若第二個呼叫也正常返回、遵守所需呼叫約定且 stack frame 未被破壞**，`0x12428..0x12448` 算出 `a0 = s1 XOR 0x8000`（使用第二呼叫返回後的 s1），自 stack 載入 ra、s0–s10，sp 加 48，最後以 `c.jr ra` 返回至從 `[原 sp+44]` 載入的位址（JALR 清除 bit 0）。ABI 保留假設成立時，計算所用 s1 為進入這段時的 s1；不能由此斷定其具體值或語意。
* 本段沒有本地條件分支；兩個間接呼叫是重要控制轉移與未解析邊界。若呼叫不返回、異常、破壞暫存器或 stack，不能推論到達 `0x12448`。也不能保證記憶體讀取有效、slot 目標有效、無中斷或全函式必定終止。

## 重現與負向測試

從 repo 根目錄執行 `python -B -m unittest discover -s experiments/tsl9-vcbb-return-offline -v`：2 tests 通過。測試驗證整體 SHA-256、固定完整視窗及上游 C.J，獨立解碼兩個 `c.jalr x15` 和 `c.jr x1`。負向案例包含不同位置的影像 byte 突變、截斷、錯誤及不完整 CR 編碼，以及錯誤 C.J opcode 和改變目標的位元。hash 失敗時先拒絕影像；這些測試不是硬體、ISA 模擬或 unknown 呼叫的行為測試，也未對其功能作斷言。沒有執行固件或接觸硬體。
