# v4.1.60 `0x8C82..0x8E18`：廣播／連線狀態旗標分派

`adv_state.c`：`flags`（a1）是待處理請求位元，最低的已設位元（bit0..bit5）被處理並清除，回傳新的 flags（無已處理位元則回傳 0）；`peer`（a0）是傳給 provider `*(0x40058)` 的槽 byte。

| bit | 動作 |
|---|---|
| 0 | 回報狀態 0；`state(peer,2,2)` |
| 1 | 組 26-byte 廣播資料並 `notify(774,26,…)`；`set_param(3,40)`、`set_param(4,40)`；`state(peer,4,2)` |
| 2 | 回報 1；`state(peer,8,interval)`，interval＝800，或 `GP+146≠0` 時 3200 |
| 3 | 回報 0；`state(peer,16,2)` |
| 4 | 掃描回應 13 bytes（`02 01 06 03 02 F0 FF 05 09 "TSL9"`，取自 BIN `0x19DEC`）；`set_param(3,160)`、`(4,160)`；`state(peer,32,2)` |
| 5 | 任一連線槽為 `0xFFFE`（空）時回報 1 |

廣播資料 26 bytes：`02 01 06`（flags）、`10 FF 54 45 <計數> <GP+145> BF AA FF FF…FF`（製造商資料，計數取自 `GP+140` 並後置遞增）、`05 09 "TSL9"`（裝置名）。裝置名字串 `TSL9` 由 BIN 位元組直接確認。

`test.py`（`rv.py` 直譯器）在三個 provider 邊界停下：5,000 組隨機 `flags`（含單一位元、32 位元隨機值、僅高位元）與槽狀態，核對全部事件序列、引數、廣播／掃描回應 bytes、回傳值與計數遞增（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；欄位與 provider 語意（LED／廣播間隔等）為推測。`0x8E18` 起的函式與 `0x8614` 事件函式留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-8c82-adv-readable/test.py
```
