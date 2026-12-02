# V4.1.60 BED5 原始直接 store 候選掃描

參照固定 Git main `d6e2391030eee86cc73426c206c47c7750e00c57`；本工作樹 HEAD 不須等於該 commit，且程式不讀 Git 或 source。輸入僅為既有 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，完整長度 76800 (`0x12c00`)、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，線性映射 `[0x8000,0x1ac00)`；輸入不符直接拒絕。

## 精確範圍

掃整個 BIN 的偶數 offset 起點（地址 `0x8000` 至 `0x1abfe`，包含資料，步長 2）；不足欄位所需 bytes 的尾端候選不解碼。這些是**原始半字起點候選**，不是指令邊界、反組譯、ISA simulation 或可達性。識別以下限定形式：

* 32-bit AUIPC 或 LUI，rd 非零，**緊接** 32-bit SB/SH/SW 或 16-bit C.SW，store base 必須等於 rd；AUIPC 用自身 PC，LUI 用零，計算 RV32 模 2^32 地址。
* 獨立 32-bit SB/SH/SW、base x0，符號擴展立即數（可表達的地址不包含 BED5）。
* byte/halfword/word 任一覆蓋 `0x2000bed5` 即報告，包括未對齊的候選；不判定硬體是否允許未對齊 store。C.SW 使用其無符號偏移。C.SWSP、其他壓縮／擴展 store、非相鄰構址、寄存器傳遞、間接指標、其他 load/store 或 bulk copy 均不覆蓋。

掃描不驗證兩段是否真為指令，無任何控制流、寄存器存活、異步、物件或別名證明；亦不排除任何間接寫入、其他前驅、部分 CFG、target 或 resident。reset 初始化／bulk copy **不屬於本模式，故排除在比較之外**，不是沒有 reset 寫入的結論。

## 結果（僅此版本和 hash）

候選正好四筆，均 AUIPC + SB，落點皆 BED5：`A870→A874` (rs2=x0)、`A8B8→A8BC` (x15)、`A8DC→A8E0` (x15)、`A90C→A910` (x15)。四個既知 store 位置均命中；這是 raw 模式對照，不證明執行或全局 writer 完整。JSON 的 `local_scan_complete=true` 只指上列明確語法與位址範圍窮舉完畢；`global_writer_complete=false`。

## 執行和依賴審查

```
python -I -S -B experiments/v4160-main-bed5-raw-store-scan/scan.py
python -I -S -B experiments/v4160-main-bed5-raw-store-scan/test_scan.py
python -I -S -B -O experiments/v4160-main-bed5-raw-store-scan/test_scan.py
```

自包含 Python 標準庫（hashlib/json/pathlib；測試 importlib/unittest），不 import 其他 experiment，不調用 subprocess、外部工具、target、模擬器、C、compiler、硬體或網路，不安裝或改設定。測試檢查整檔身分、實際四筆完整欄位、opcode/rd/rs1/rs2/immediate/funct3 的對抗變異、寬度重疊邊界、壓縮正負例和截斷；這不是對所有可能編碼或運行結果的證明。
