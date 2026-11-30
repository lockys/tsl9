# v4.1.60 `0x8E88..0x9008`：BLE 協定堆疊初始化

`ble_init.c` 還原約 380 bytes 的初始化函式（接在 `0x9008` 主入口之前）。全部動作都是依原順序呼叫 provider 表（`0x40000` 起）或 BIN 內直接呼叫；順序為：清零 `0x2000B18C` 起 2124 bytes → `0x199E2`、`0x19B16`、`0x907A` → provider `r416`／`r428`／`r448` → 註冊 callback `0x8614`（id 存 `GP+157`）→ 送出 13-byte 掃描回應 `02 01 06 03 02 F0 FF 05 09 "TSL9"`、參數 785＝6、786＝1000、`set_param(3/4,160)`、回報狀態 1 → 依 `cfg[7]&3`（3＝略過）從 BIN `0x1AB34` 表取有號 byte 設參數 25 → 設定 1024 → 再兩次註冊 `0x8614`（id 存 `GP+148`／`GP+152`，連線 handle `GP+150/154` 設為 `0xFFFE`＝空）→ `r312(0xFFFF, GP+128)`、`r304(GP,4,16,0x19DFC)`、`state(id157, 8)` → `0x12506`、`0x175e8` → 清零 `GP+144` 起 3 bytes → 註冊 callback `0x8C82`（廣播狀態分派，id 存 `GP+144`）。

確認的 callback 位址：`0x8614` 為連線／GATT 事件處理（待還原的大函式），`0x8C82` 即上一批的廣播分派。

`test.py`（`rv.py` 增補 `lb`）在 17 種 provider／ROM 邊界停下，1,500 組隨機設定與 callback id：全部事件序列與引數（含 notify／設定資料的記憶體內容、ROM 表有號擴展）、`GP+144/148/152/157` 與 `GP+150/154` 的最終值均與預期一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；各 provider 的實際用途為推測。`0x8614` 事件函式與 `0x9008` 之後的函式留待下批。僅離線靜態分析。

```sh
python -I experiments/v4160-8e88-init-readable/test.py
```
