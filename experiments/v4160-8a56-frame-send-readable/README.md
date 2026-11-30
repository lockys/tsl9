# v4.1.60 `0x8A56..0x8B6C`：frame 組裝與排入送出槽

`frame_send.c`：`0x888C` 解析器的對應發送端。`id`（需等於 `GP+150` 或 `GP+154` 的 u16 且不是 `0xFFFE`）先經 `*(0x4013C)(id, GP+128)` 確認回傳 1 才選定槽位 0／1（槽位 0 查詢失敗會繼續檢查槽位 1）；`len > 1039` 直接返回。槽位記錄 1062 bytes（基址 `0x20002000+0x8AD6+1718`），在 `record+6` 寫入 `55 7F cmd len_hi len_lo payload checksum`（checksum＝cmd＋長度兩 byte＋payload 的 8-bit 和），`record+2` 寫 frame 長度 `len+6`、`record+4` 清零，最後尾呼叫 `*(0x40050)(byte@GP+148+4*slot, 1)`。

`test.py`（`rv.py` 直譯器）在兩個 provider 邊界停下：4,000 組隨機 id／槽位 id／cmd（含高位雜訊）／長度（0、1、1039、1040…）／查詢結果；核對查詢次數與順序、frame 每個 byte、checksum、長度欄位、已送出計數清零、尾呼叫引數，且未選到槽位時完全不寫記憶體（949 個 frame 實際組成）。結果見 `verification.json`。

限制：C 通過 clang riscv32 C11／C++17 編譯，但未與原始位元碼比對；`0x8B6C` 之後的函式（`0x8B6E`、`0x8B90`…）留待下批；欄位語意為推測。僅離線靜態分析。

```sh
python -I experiments/v4160-8a56-frame-send-readable/test.py
```
