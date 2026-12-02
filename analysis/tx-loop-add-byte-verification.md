# TX 迴圈位址 ADD：實際 bytes 局部驗證

對 87 bytes 區域中的一組**移位對應指令**進行靜態檢查；這不是對全部 87 bytes 或整個迴圈的機器執行比較。此組先前已在 `experiments/tsl9-tx-guard-compare/check-loop.py` 固定 bytes；本次新增獨立 R 格式欄位檢查及兩側突變測試，並非獨立模擬器。

| 本機映像 | 指令 PC | bytes（小端） | 解碼 |
|---|---:|---|---|
| 標示原廠 decoded | `0x8b5a` | `33 88 b7 00` | `add x16,x15,x11` |
| 既存 TX 候選 | `0x8b1c` | `33 88 f5 00` | `add x16,x11,x15` |

固定各 76800-byte 檔案的 `[0x8b0a,0x8b6c)` 視窗 SHA-256，不認證整個檔案或原廠來源。opcode、funct3、funct7、rd、rs1、rs2 以及完整指令 bytes 均核對。假設兩側執行前 x15 和 x11 對應值相同，依 RV32 ADD 模 2³² 的交換律，x16 結果相同；此推論不證明可達性、前序資料流、後續記憶體、完整迴圈或 ABI。

重現：

```sh
python scripts/verify-tx-loop-add.py --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --candidate artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin
python -m unittest discover -s tests -p 'test_tx_loop_add.py' -v
```

兩項測試通過：兩側各對 opcode、funct3、funct7、rd、rs1、rs2 各翻轉一個 bit，以及截短指令；另外用合成影像測試兩側視窗變造與檔案截短拒絕。這些是靜態負向測試，不是修改後指令的執行測試；非所有位元突變或所有狀態的窮舉。

## 獨立執行環境

本次只讀檢查 Windows Hermes venv Python 3.11.15（`C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`）、`C:\Users\locky\AppData\Local\Python\pythoncore-3.14-64\python.exe`、uv 的 3.11.15 與 3.12.13；`unicorn`、`capstone`、`angr`、`riscemu` 均無可 import 模組；目前 PATH 無 `qemu-riscv32`、`qemu-system-riscv32`。這不足以斷言整台機器沒有其他環境；先前更廣的 Windows/WSL 檢查及現有人工模型限制見 `experiments/tsl9-tx-loop-behavior/INDEPENDENT-ENGINE-AVAILABILITY.zh-TW.md`。未安裝或下載工具。未獲得安全可靠的獨立實際機器碼執行比較，因此不把人工模型視為該比較。

未執行目標、OTA 或刷寫；沒有硬體、完整 TX 等價或可刷寫的證據。
