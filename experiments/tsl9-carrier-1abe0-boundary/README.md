# 1ABE0 carrier：reset 複製邊界與有界引用掃描

選定仍為 opaque 的 `[0x1abe0,0x1ac00)`，不是 FFF1 或五項跳表。輸入為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800、offset 0 對應 PC `0x8000`、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。此 carrier 32 bytes 均為 `ff`；不能由此斷言 padding、空白 flash 或功能。

## 指令與位址資料流

原廠固定 bytes 的 reset witness `[0x186aa,0x186de)` 與 `experiments/tsl9-original-startup/src/boot_original.v1.c` 的指令解讀相符：`0x186aa` AUIPC/ADDI 設 GP=`0x20004000`；`0x186ba` AUIPC/ADDI 設 a0=`0x1ab60`；`0x186c2` 設 a1=GP、a2=GP+128，`0x186ca` unsigned 邊界判斷；`0x186ce` LW 從 a0 讀 word，`0x186d2` SW 到 a1，`0x186d6/0x186d8` 分別加 4，`0x186da` unsigned branch 回讀取。正常執行、有效記憶體且不受干擾時，共 32 次讀取，最後來源 word 為 `[0x1abdc,0x1abe0)`；下一個 a0 為 `0x1abe0`，但目的已達上界，不再執行 LW。因此**此特定 reset 複製不讀本 carrier**。這是具體指令路徑與範圍分析，不是執行觀察；該路徑不是對此 carrier 的正向呼叫或使用證據。

## 掃描與限制

重用 `scripts/scan-carrier-1a6a0.py` 的解碼器，在整個固定 APP 每個半字對齊位置掃相鄰 32-bit AUIPC/LUI + ADDI 或整數 load，和每 byte 的 32-bit little-endian 絕對位址；目標範圍設為本 carrier。兩者均無候選。掃描包含資料、並非指令邊界證明；不涵蓋非相鄰指令、壓縮指令、基址加索引、間接指標、其他映像或動態流。特別是 `experiments/tsl9-APP-residual-access-audit/verify-v1.py` 的 `0xcf4e/0xcf5a` 基址加索引讀取，其保守範圍 `[0x1a078,0x1b078)` 包含本 carrier，實際索引是否可達未知。因此無法聲稱無讀者、確認功能或命名重建；保留原 carrier 不變。

## 重播

```sh
python experiments/tsl9-carrier-1abe0-boundary/verify.py
python -m unittest discover -s experiments/tsl9-carrier-1abe0-boundary -p 'test*.py'
```

測試固定整體 hash；另停用 hash 後分別破壞 reset 位址、邊界、load/store、迴圈或 carrier 端點，應由局部 witness 拒絕。合成 absolute literal 與 LUI/ADDI 正向命中也各須被掃描找到並拒絕；另測整體 hash 變異。這是固定 bytes 證據及有限掃描，不是 ISA 模擬。未建立映像、執行韌體、連接硬體或刷寫。REA 工具未連接且本機未找到 `rea`，此處為本地 bytes 與既有反組譯交叉檢查，非 REA 證據。
