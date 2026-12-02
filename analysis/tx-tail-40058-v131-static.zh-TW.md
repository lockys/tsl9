# TX retry 尾轉移 `[0x40058]`：V1.31 候選靜態比較

**僅候選，不代表實機 ABI、已安裝 ROM 或執行時 slot 值。** 沒有連接設備、執行目標或修改韌體。既有 `experiments/tsl9-original-RF-tx-path/indirect-targets.zh-TW.md` 已辨識此 opaque tail，但未針對該 TX retry 的參數與候選本體作此有界交叉比較；不是把它改為已解析呼叫。

## 固定來源

- 原 APP `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，base `0x8000`、76800 bytes、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。
- 不同來源的公開 SDK V1.31 候選 `analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin`，base `0x40000`、191078 bytes、SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`。其來源及版本標記見同目錄 `README.md`：固定官方 commit `ec059e0b18046b111ee850e44f105fcd095e775c` 的 HEX，非裝置讀取。
- 同來源標頭 `analysis/wch-resident-candidate-2026-10-21/original-dec2023/wchble_rom.h`，243435 bytes、SHA-256 `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`，宣告 `tmos_start_task(taskID, event, time)` 為 `BLE_LIB_JT(9)`。名稱和型別是候選 SDK 聲明，不是 APP ABI 證據。

## 比較

APP retry callback `0x17442..0x17476` 讀取 `0x2000c7a8`，減一並寫回低 8 bits；結果為零時以 `a0=1` 直接跳 completion `0x173ee`。非零時 `0x17460` 載入 `0x40000`，`0x17464` 從 `[0x40058]` 讀 `t1`，`0x17468/6a` 設 `a2=2, a1=1`，`0x1746c/70` 讀取 byte `[0x2000c7a0]` 至 `a0`，`0x17474` 為 `jr t1`。這是尾轉移，不是帶新 link 的 callback 呼叫；其目的為當時 `t1 & ~1`。不保證此分支會到達或被呼叫方返回。

候選 slot `0x40058` 原 bytes `28 37 04 00`，小端為 `0x43728`。候選本體 `0x43728..0x437aa` 的已保存逐指令分析見 `experiments/tsl9-resident-state8-service/resident_state8_service.c`：前綴以 `a0` 與 byte `[0x2000319d]` 比較；後續條件路徑保存 `a1`、`a0`、`a2`，並以 `a2` 和讀取的 halfword 相乘。這與候選標頭的 taskID/event/time 三輸入及 APP 的 `(byte[0x2000c7a0], 1, 2)` 在暫存器位置上相容；**相容不是身份、語意或時間單位證明**。本體有條件分支和外部呼叫；此比較不聲稱調度成功、事件發生、時間為毫秒、返回值或完整副作用。

## 離線驗證

```sh
python scripts/verify-tx-tail-40058.py
python -m unittest discover -s tests -p test_tx_tail_40058.py -v
```

檢查完整檔案大小及 SHA-256、APP 整個 retry 視窗、候選 slot 和本體前綴原始 opcode bytes、標頭聲明。測試逐 byte 翻轉所選三個視窗的一個 bit，直接測 window 檢查；另測聲明變異、整檔變異及截短。檢查器固定 bytes，並非獨立反組譯器，也不證明上述人工語意或候選與設備的對應。
