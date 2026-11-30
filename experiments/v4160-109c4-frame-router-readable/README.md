# v4.1.60 `0x109C4..0x10C34`：欄位調整、id 解碼與 frame 類型路由

`frame_router.c`（僅離線結構化描述）：

- `0x109C4` `adjust_105d0`：判別式 `0x105D0` 成立且計時旗標（RAM `0x2000BFB8`）為真時，`frame[3]=2` 後重送。
- `0x10A00` `adjust_a00`：計時旗標為真時 `frame[6]=8` 後重送（無判別式）。
- `0x10A16` `adjust_105ec`：判別式 `0x105EC` 成立且旗標為真時，`frame[4]=(舊值+1)%15`、`frame[5]=48`，再依 `0x2000BFC4` 與舊 `frame[6..7]` 從 ROM `0x1A518`／`0x1A528`／`0x1A538` 三張表之一填入 `frame[3]`（部分情況一併改寫 `frame[6..10]`）後重送。
- `0x10AC6`／`0x10B0A`：兩種 frame 位元排列解出 id 82..87，送入 `id_feed`（`0x106C0`）；後者另把 `0x2000BFC4` 設為 1。
- `0x10B60` `frame_router`：依前兩個位元組組成的 16 位元類型值（820／1001→mode 1、1176→6、393→4、929→5、540→2+3）呼叫 `mode_vote`（`0x107C6`），各類型使用自己的計數器（`GP+322..327`），540 投票兩次。
- `0x10C1E`：清除 RAM `0x2000BFB4` 起 20 位元組的 mode 狀態區塊。

`test.py`：以 `rv.py` 執行原始指令（載入真實 ROM 表；`0x1083C`、`0x12A08`、`0x106C0`、`0x107C6`、fill 為邊界 stub），與獨立 Python 模型比對 200,000 組、7 個入口全部覆蓋：事件序列與引數（含 `mode_vote` 的 count 位址／limit／mode／判別式位址）、送出的 frame、各狀態位元組與 frame 最終值皆一致；並確認 C 檔三張表與 ROM 位元組相同（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；各 mode／frame 類型意義未命名。僅離線靜態分析。

```sh
python -I experiments/v4160-109c4-frame-router-readable/test.py
```
