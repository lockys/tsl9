# v4.1.60 主迴圈 `0x8180..0x81AA`：可讀 C 與離線指令核對

接續[主入口](../v4160-main-entry-readable/README.md)與[啟動序列](../v4160-init-sequence-readable/README.md)。主入口在啟動序列返回後呼叫 `0x8180`；這段 42 bytes／15 條指令是一個無限迴圈。原始架構版本仍見 `src/native/startup/main_family.c`；這份模型用來閱讀與離線核對，尚未接入正式韌體建置。

| 原始 PC | 邏輯 |
|---|---|
| `8180`–`8192` | SP 減16；保存 S0／S1／S2／RA；S2＝`0x20000000`，S1＝`0x40003000`，S0＝`0xb000−1366＝0xaaaa` |
| `8198` | A5 ＝ `*S2`（從 `0x20000000` 讀一個 word） |
| `819c` | `c.jalr a5`：呼叫該 word 所指位址（目的 bit0 清除），返回點 `819e` |
| `819e` | 呼叫 `0x17002`，返回點 `81a2` |
| `81a2` | 呼叫 `0x12c58`，返回點 `81a6` |
| `81a6` | 把 S0（`0xaaaa`）寫到 `*S1`（`0x40003000`） |
| `81a8` | `c.j 8198`，回到 A5 讀取，不再經過 prologue |

迴圈本身沒有出口；`0x9012` 的 epilogue 只有在 `0x8180` 返回時才會到達，而本段沒有任何 RET，因此在模型範圍內不會返回。常數寫入 `0x40003000` 的用途（可能是週期性寫入的硬體暫存器）僅屬推測，沒有從 BIN 證實；`0x20000000` 的 word 內容由 RAM 在執行期決定，BIN 中沒有靜態值。

`main_loop.c` 把序列拆成 5 個獨立邊界（prologue、間接呼叫、兩個直接呼叫、tail）。callee 不在模型中執行；只有取得實際返回到對應返回點的暫存器與記憶體狀態才可呼叫下一段。不假設任何 callee 保留 SP、S 暫存器或記憶體。

原始 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。映像基址 `8000`，本段 file offsets `[0180,01aa)`，42 bytes，SHA-256 `c440bafcc9fdbe370d24fbcd3bd0c67e8162ceaa776a64ea6f34f1d509b6f72f`。

驗證器直接解碼原始 42 bytes（只接受本段用到的 16-bit／32-bit 指令），核對指令形態、返回點銜接與 `c.j` 迴圈目標，並以獨立指令模型比對全部暫存器、PC 與有序記憶體存取。5 個邊界、每種語言各 2000 組，共 20,000 次比較，含任意 callee 返回快照、`S2`／`S1` 取值與 32-bit 位址回繞。336 組單 bit 變異與 42 種截斷全部拒絕。所有檢查在 Python `-O` 下仍有效。

記憶體 callback 同步正常返回，只能操作記憶體。未模擬存取陷阱、MMIO、中斷、權限或 callee 副作用；未映射讀取預設為 0 僅屬測試模型定義。

```powershell
python experiments/v4160-main-loop-readable/test.py
python -O experiments/v4160-main-loop-readable/test.py
```

兩種模式各以 `/W4 /WX /O2` 編譯 C11／C++17 DLL，產物僅置於系統暫存目錄；沒有執行原 BIN、連接裝置或修改原始韌體。本輪不增加 95.75% 封存 C 證據或 100% 位元組重現比例，也不是整份反組譯完成的宣告。
