# v4.1.60 `0xF860..0xFB1E`：frame 位元觀察／套用與 setter（GP+276..GP+286）

`frame_fields.c`（僅離線結構化描述）：

- `0xF860` `frame_a_update`：觀察 `frame[3]` bit5（變化時 `0x13D48(0)`、`0x13C4E()`），套用想要的 bit5、`frame[5]` bits0..4（ROM `0x1AB50`，依 `cfg[0]>>5`）、`frame[6]` bit1／bit0 請求與 bits6..7 選擇（`GP+280` 或 `cfg[1]` bits5..6）；有變更時把 `frame[9]` 加 16、以 `0xED00(frame,7)` 重算最後一個 payload 位元組後送出。
- `0xF97C`／`0xF992`／`0xFA3C`：想要的 bit5 的 setter／getter／同步；`0xF9EC` 依量測值與 ROM `0x1AB58` 門檻（`cfg[0]&7`）自動決定。
- `0xF998`：選擇值 0..3。`0xF9A4`（`0xFA24`／`0xFA30` 為包裝）：只在 `0xD052()==1` 時設定互斥的兩個 `frame[6]` 請求，否則 `0x9508(0)`。
- `0xFA62`：追蹤 `frame[4]` bits1..3（`GP+281`），變化時 `0xFD6A(0)`。
- `0xFA7C` `frame_b_update`：`frame[4]` bits1..3 請求與 bit0 的觀察／套用，有變更才送出；`0xFAE6`、`0xFAF2`、`0xFAF8`、`0xFAFE`、`0xFB0C` 為其 setter／getter／清除。

`test.py`：以 `rv.py` 執行原始指令（載入真實 ROM 表，callee 為邊界 stub），與獨立 Python 模型比對 200,000 組、20 個入口全部覆蓋：事件序列與引數、送出的 frame 內容、回傳值、`GP+276..286` 與 frame 最終值皆一致；並確認 C 檔兩張表與 ROM 位元組相同（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；`GP+280` 只測 0..3（setter 的允許範圍）；欄位依位元位置命名。僅離線靜態分析。

```sh
python -I experiments/v4160-f860-frame-fields-readable/test.py
```
