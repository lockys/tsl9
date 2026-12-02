# 0x4004C：相鄰 LUI/store 有界排查

在 repo 根目錄離線執行：

```sh
python -B experiments/tsl9-slot-4004c-adjacent-store/scan.py
python -B experiments/tsl9-slot-4004c-adjacent-store/test_scan.py
```

固定雜湊檢查原廠 decoded BOOT ID2580（`650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`，`[0x1000,0x4000)`）和 APP ID2966 V4.1.60（`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，`[0x8000,0x1ac00)`）。逐半字對齊位置檢查非零目的暫存器的標準 32-bit LUI，**緊接** RV32 SB/SH/SW 或 C.SW，且 store base 相同；按立即數算 32-bit 數值位址，檢查寫入的任一 byte 與 `[0x4004c,0x40050)` 重疊。兩檔結果均為 **0 個 raw 候選**。因此可排除的是這兩個固定檔案內、完整落在檔案範圍的上述相鄰編碼模式，不是所有 writer。搜尋包含資料及指令中間的半字位置，並不需要假設可達性或正確反組譯邊界；若有候選也不能直接當成執行過的寫入。

此前啟動證據 `analysis/boot2580-reset-resident-2026-10-22/README.md` 指出 BOOT `0x2c5e` 及 APP `0x18730` 跳向 nominal `0x40000`；該分析的局部 reset copy/zero 數值寫入範圍不含 slot。這些不是 resident 執行證據，亦無法確認 slot 值或初始化者。這次相鄰模式掃描是不同且較窄的語法排除，不是其控制流證明的替代。

限制：不涵蓋中間有任何指令、先前形成或傳入的 base、其他指令集編碼、間接／批次寫入、DMA、別名、MMIO 副作用、例外／中斷或其他映像。即使零候選仍可能存在 slot writer；影像也不包含原機 resident `0x40000`。公開 SDK 候選不證明原機 provider 身分、ABI 或啟動結果。測試包括重疊和不重疊的不同寬度、C.SW、不同 base、插入指令、截斷與雜湊拒絕；合成測試不證明硬體行為。本工具不執行目標、不讀取裝置、不產生或刷寫韌體。
