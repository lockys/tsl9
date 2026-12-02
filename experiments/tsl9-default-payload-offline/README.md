# 原 APP 四 bytes 直接 payload：離線追查

## 證據與 mapping

本機原始輸入 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76,800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，依既有 APP mapping base `0x8000`，`[0x1a69c,0x1a6a0)` 對應檔案 offset `[0x1269c,0x126a0)`，實際 bytes **31 32 33 34**（ASCII `1234`，不代表已知其產品含義）。此四 bytes 亦直接等於 `src/native/tx_candidate/full-image-payload.json` 對應 range；JSON 檔 hash 固定為 `78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a`。這是比對兩份本地資料，不是獨立歷史來源認證。

原始 `[0x131a0,0x131b6)` 22 bytes 核對：`0x131a0` 計算 GP+84，`0x131a4` 讀 word 到 a0，`0x131a6` 從 s1+76 讀函式指標，`0x131a8` 設 a2=4；`0x131aa` 的 AUIPC a1,7 與 `0x131ae` 的 ADDI a1,a1,1266 計算 `0x1a69c`；`0x131b2` 將 a0 加 12；`0x131b4` JALR a5。此為傳遞來源指標的實際指令，不是直接 CPU load 四個 bytes。先前入口 `0x1316a` 設 s1=`0x40000`；若 s1 保持，間接呼叫透過 `0x4004c` 槽。候選 copy provider 和正常返回／GP／RAM 條件見 [既有分析](../tsl9-original-prebinding-settings/README.md)；實際已安裝槽、動態執行、別名及全域其他讀者均未證明。

## 可重播範圍

`python experiments/tsl9-default-payload-offline/scan.py` 固定完整原始 BIN 與 payload hash，逐 byte 比較四 bytes，檢查上述讀者窗口。對整個 APP 每個 2-byte 對齊位置掃描**相鄰** AUIPC + ADDI（相同來源 register）形成的數值 `0x1a69c`：唯一 raw 候選為 `0x131aa`，a1→a1。掃描不判別指令邊界、可達性或資料，亦不涵蓋非相鄰指令、LUI、間接位址、其他 offset、其他映像或 runtime，因此不是所有 reference 的窮盡證明。

`python -m unittest discover -s experiments/tsl9-default-payload-offline -v` 測試原始結果、原 BIN／payload 漂移與截斷拒絕，以及 AUIPC／ADDI 位元突變和短輸入；只操作記憶體複本。沒有編譯或產生映像，沒有 target 或硬體操作。四 bytes 的真實語意及可由更高層規則推導的證據尚缺；故不將字串硬編碼冒稱符號式重建，也未聲稱 isolated C/C++ 原 VA 驗證。REA 工具未連接，以上為本地 Python 靜態證據，非 REA Evidence。
