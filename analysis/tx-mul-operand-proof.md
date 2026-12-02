# TX MUL 指令的有限比較（離線）

## 可重現輸入及觀察

以映像基底 `0x8000` 換算，指令起點名目位址 `0x8ad2`、檔案偏移 `0xad2`；採 little-endian，兩側均讀取 4 bytes。腳本先檢查兩個檔案各為 76,800 bytes，並固定 `[0x8a56,0x8b6e)` 的 280-byte SHA-256：參考 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`，候選 `8b129d84cbd65062315ec8197f7cbabb0eae7a4dfec4dca5bf39861851a525b9`。此只固定視窗，不認證整檔或來源；參考檔僅為本機標示的原廠解碼映像。

本次實測：

```powershell
python scripts/verify-tx-mul.py --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --candidate artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin
python -m unittest discover -s tests -p test_tx_mul_decode.py
```

亦可用 `analysis/fresh-candidate-isolated-verification.md` 的重建候選替代，前提是其視窗雜湊一致。參考檔可能不隨 checkout 提供。測試 6 項通過；涵蓋兩側 opcode、funct3、funct7、rd、rs1、rs2 位元突變，截短指令及視窗內指令突變（雜湊拒絕）。測試中的數值例子只是佐證，不是全域窮舉。

| 映像 | 原始 bytes | little-endian word | 解碼 |
|---|---|---|---|
| 參考 | `b3 07 f6 02` | `0x02f607b3` | `mul x15,x12,x15`（`mul a5,a2,a5`） |
| 候選 | `b3 87 c7 02` | `0x02c787b3` | `mul x15,x15,x12`（`mul a5,a5,a2`） |

解碼採 R 格式：opcode bits 6:0 必須 `0x33`、funct3 bits 14:12 必須 0、funct7 bits 31:25 必須 1；rd 為 bits 11:7、rs1 為 19:15、rs2 為 24:20。腳本同時核對兩側指定暫存器與固定 bytes，非只相信反組譯文字。

## 數學結論及前提

在這兩條指令執行前，假設兩邊對應的 `x12`、`x15` 含有相同的 32-bit 值，且處理器按 RV32 M 擴充的 `MUL` 語義執行，讀取來源後把乘積低 32 位寫至 `x15`。對任意整數代表值 `a,b`，`(a*b) mod 2^32 = (b*a) mod 2^32`；因此局部結果相同，包括目的暫存器同時是來源的情況。有號與無號代表值相差 2 的 32 次方的倍數，低 32 位不受影響。這是乘法交換律的推論，不依賴有限測試用例。

此結論不證明先前資料流提供相同暫存器值、指令必定可達、時序或其他硬體行為相同；不證明整個函式或映像等價。無目標執行、OTA 或刷寫；候選不可因此視為可開機或安全刷寫。更廣的差異與限制見 `analysis/tx-window-93-byte-attribution.md`。
