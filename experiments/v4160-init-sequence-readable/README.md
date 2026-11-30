# v4.1.60 啟動序列 `0x9250..0x9290`：可讀 C 與離線指令核對

接續 [主入口](../v4160-main-entry-readable/README.md)。主入口 `0x9008` 的第一個呼叫目標 `0x9250` 是一段 64 bytes／19 條指令的啟動序列：配置 16-byte frame、保存 RA，依序呼叫 14 個子程式，最後還原 RA、釋放 frame，並以不保存返回位址的 `jal zero` 尾跳到 `0x17bf6`。原始架構版本仍見 `src/native/startup/main_family.c`；這份模型用來閱讀與離線核對，尚未接入正式韌體建置。

| 區段 | 原始 PC | 邏輯 |
|---|---|---|
| prologue | `9250`–`9253` | SP 減16；RA 寫入 SP+12 |
| call 0..13 | `9254`…`9284` | 每次 `RA = 下一條指令`，跳到目標；目標依序為 `18834 9a42 1973c 9f4c 131c2 8e88 9b4e 9958 9f12 12d92 14c8a 154a6 17040 173a2` |
| epilogue | `9288`–`9290` | 由當下 SP+12 重新讀取 RA；SP 加16；尾跳 `17bf6`（RA 不更新） |

其中 `9268`、`926e` 為 16-bit `c.jal`，其餘為 32-bit `jal ra`。14 次呼叫的返回點彼此銜接（每次返回點恰為下一個呼叫點，最後一次為 `9288`）。

`init_sequence.c` 把序列拆成 16 個獨立邊界（prologue、14 個呼叫、epilogue）。callee 不在模型中執行；只有取得實際返回到對應返回點的暫存器與記憶體狀態，才可呼叫下一段。模型不假設任何 callee 保留 SP、保存槽或暫存器；epilogue 使用返回時的 SP 與記憶體。各段只投影本段指令，不證明 callee 的返回性、ABI、完整啟動順序的實機行為或副作用。

原始 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。映像基址按既有證據採 `8000`，本段 file offsets `[1250,1290)`，64 bytes，SHA-256 `9c9a241ad1ffb34eab4267c3368c9b5cbd459e1d9f111621eb4716087f8cf60b`。

驗證器直接解碼原始 64 bytes（只接受本段用到的 `c.addi`、`c.swsp`、`c.lwsp`、`c.jal`、`jal`），核對指令形態、frame 大小、返回點銜接與尾跳不寫連結暫存器，並以獨立指令模型比對全部暫存器、PC 與有序記憶體存取。16 個邊界、每種語言各 2000 組，共 64,000 次比較，含任意 callee 返回快照、保存槽內容與 32-bit 位址回繞。512 組單 bit 變異與 64 種截斷全部拒絕。所有檢查在 Python `-O` 下仍有效。

邊界之間是獨立驗證，沒有連續執行 callee。測試記憶體對未映射讀取預設為 0；受測的返回槽四個 bytes 都已映射，案例不依賴該預設值。記憶體 callback 同步正常返回，只能操作記憶體。little-endian、32-bit modular arithmetic 為模型定義；未模擬存取陷阱、MMIO、中斷、權限或 callee 副作用。

```powershell
python experiments/v4160-init-sequence-readable/test.py
python -O experiments/v4160-init-sequence-readable/test.py
```

兩種模式各以 `/W4 /WX /O2` 編譯 C11／C++17 DLL，產物僅置於系統暫存目錄；沒有執行原 BIN、連接裝置或修改原始韌體。本輪覆蓋的是既有精確重現區段的可讀語意，不增加 95.75% 封存 C 證據或 100% 位元組重現比例；不是整份反組譯完成的宣告。
