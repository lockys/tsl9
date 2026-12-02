# v4.1.60：選定路徑的連續零分支

這是離線、合成 RAM 的有限 RV32IC 路徑模型，不是實機執行，也不是完整模擬器。原始映像長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；每次執行檢查整體 hash，並直接從映像檢查 outer、prefix、caller、leaf、epilogue 與 0x1095a 窗口 bytes。outer table edge 由既有模型驗證。RAM 不得與 ROM 重疊，四個輸入 byte 不得與兩個 stack frame（合計 `[sp-32, sp)`）重疊；mode byte `0x2000bfb5` 亦不得與任一 frame 或輸入重疊（例如拒絕 `sp=0x2000bfbc`）。這是有限模型假設，非對任意別名的支援；失敗時 RAM 不回滾。

沿用 `outer_input_probe.run` 從 0x14d2e 執行到 0x10944（該邊界是兩個 executor 間唯一接續），其後同一 register list、RAM 和 PC 逐指令走到 0x10846 C.JALR、原 BIN 的 0x105c4 四條 leaf 指令，經 ra 的 C.JR 到 0x10848。沒有獨立 leaf register 檔、複製 leaf 結果或在 leaf 兩側手設 PC。byte != 4 時有兩層返回：leaf 的 C.JR 返回 caller 的 0x10848；caller 從 0x10866 讀回 stack 中 ra/s0，經 C.JR 返回 outer 的 0x1095a。執行零分支後在 0x109bc **取指前**停止，並未執行 outer 的 return。byte == 4 時在 0x1084c 取指前停止，不執行未知 callee。

測試覆蓋 256 個 byte：255 個零分支和一個非零停止，檢查 callback 及返回 PC 序列、ra/sp/s0 和 prefix/caller/leaf/epilogue RAM 事件；成功時 outer_trace 只記錄 outer PC 與解碼指令，不記錄 outer memory 事件；events 亦不包含 outer 的讀寫。失敗時不提供 partial trace，只保留已修改的 RAM；測試以完整 RAM 比較驗證寫入後的錯誤模式、錯誤輸入與缺映射。另對所有明列的指令窗口獨立逐 byte mutation 測試 window guard，而非只依靠整體 hash；outer 的 table edge 是單獨檢查的資料項而非指令窗口，並未逐 byte 驗證整個 table。此測試使用固定合成寄存器及記憶體，不證明真實裝置的路徑可達性或其他路徑；復用既有 outer/caller decoder 和其假設，及以已驗證固定 bytes 手寫少數指令語意（不是獨立 ISA 實作），因而存在共模解碼與預期錯誤風險。不是獨立硬體或另一 ISA 模擬器的交叉驗證。

在本目錄執行（避免產生額外檔案）：

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest test_continuous_zero
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest test_continuous_zero
```
