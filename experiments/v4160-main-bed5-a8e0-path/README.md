# A8E0 的有界前驅：靜態模型

參考 main 固定 commit `d6e2391030eee86cc73426c206c47c7750e00c57`，其 `src/native/receive/record_field_transitions.c` blob `2e974f2e4fd6ad6c7c60aee940a92828dc1d7fa3` 僅供人工對照，不依賴工作樹版本。BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，映射基址 0x8000。程式只依賴 Python 標準庫及該 BIN，不 import 其他實驗。

## 選定的局部路徑

假設由 A7D2 進入，記入口 s1、s0 為 32-bit 值；正常讀取、無非同步干擾，且按下列邊行進：

* A7D2/A7D6 分別計算 `(s1-1)&255`、`(s0-1)&255`，記為 m3、m4；A7DA/A7DE 從 `0x2000BED4` 讀 unsigned byte b，A7E2 設 a5=1。A7EC 不跳且 A7F0 跳 A84C 等價 b=0。
* A84C 不跳要求 m3>1；A850/A854 讀 `0x2000BED5` 為 unsigned byte v；A858 跳 A8D4 要求 m4<=1。
* A8D4 設 a5=2；A8D6 不跳要求 v!=2；A8DA 設 a0=2，A8DC/A8E0 把 a5 低 byte 存至 `0x2000BED5`，故 store=2。

合併條件：`b==0 and m3>1 and m4<=1 and v!=2`；等價於 s1 低 byte 不為 1、2，s0 低 byte 為 1 或 2。v 是指定讀取時的值，不保證之後維持。只對上述固定入口及邊成立；不排除其他入口、前驅、writer、alias 或干擾，不聲稱全局 writer 完整或任何狀態可達。

## 證據與測試邊界

`proof.py` 驗 SHA 和三個完整 byte 視窗 `[A7D2,A7F2)`、`[A84C,A85C)`、`[A8D4,A8E4)`；解碼四個標準 branch 的 opcode、funct3、兩個寄存器及位移，並驗兩個讀取和 store 有效地址與 store 欄位。其他指令（包括壓縮分支、常數及遮罩）的解讀依賴固定 bytes 和人工解讀，不是 ISA 模擬。`selected_path` 是上述代數條件，非韌體執行器。測試對固定視窗所有 bit（因此覆蓋所有指令欄位）逐一突變，要求拒絕；另測完整 SHA、所有低 byte 組合及讀取值邊界。突變拒絕證明固定視窗完整性，不是獨立語義證明。

```
python -I -B experiments/v4160-main-bed5-a8e0-path/test_proof.py
python -I -OB experiments/v4160-main-bed5-a8e0-path/test_proof.py
```

不執行 target、C、ISA simulation、hardware、compiler、config 或 network；不更改既有檔案。
