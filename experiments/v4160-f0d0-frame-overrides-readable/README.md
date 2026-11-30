# v4.1.60 `0xF0D0..0xF414`：frame 觀察與待套用欄位請求

`frame_overrides.c`（僅離線結構化描述）。RAM `0x2000BF90` 的 24 位元組區塊保存各種「待套用到 12 位元組 frame」的請求：

- `0xF0D0` `observe_nibble`：依 `frame[4]` 高半位元組分類（1,3,4,6,7,9,11,13,14 為 on；2,5,8,10,12,15 為 off；0 忽略），結果變化時發事件 93／92，並呼叫 `0xB254(0)`、`0xDE82(100)` 或 `0xB520()`。
- `0xF14A` `observe_bits`：追蹤 `frame[3]` bit0（事件 82／83，轉為 0 時排程 `0xE20C`）與 `frame[9]` bit5。
- `0xF1C2` `apply_overrides(frame, force)`：依優先序設定 `frame[3]` bit3 與 `frame[5]` bit7，套用一次性請求（`frame[3]` bit5、`frame[6]` bit7／bits0..1／bits3..5、`frame[5]` bits1..3、`frame[10]` bits3..4、`frame[9]` bit5），必要時清除三個位元；有任何變更或 `force` 時以 `0x12A08` 送出。

`test.py`：以 `rv.py` 執行原始指令（callee 為邊界 stub），與獨立 Python 模型比對 200,000 組：呼叫序列與引數、送出的 frame 內容、24 位元組區塊與 frame 最終值皆一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位名稱僅依位元位置命名，實際意義未定。僅離線靜態分析。

```sh
python -I experiments/v4160-f0d0-frame-overrides-readable/test.py
```
