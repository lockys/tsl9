# 0x145a0 pack：未完成的 bounded survey

**尚無 continuation model，整體結果是 false，退出 1。** 本實驗只確認前兩條指令的原始欄位，不能宣稱找出最大 no-call straight-line 範圍、完整解碼、或證明任何入口／CFG。舊的 `v4160-opaque-145a0-c-model` 亦只是長度 survey；其反組譯提示不是獨立欄位確證。

執行 `python -B experiments/v4160-opaque-145a0-pack-model/survey.py` 或 `python -B -O experiments/v4160-opaque-145a0-pack-model/survey.py`。兩者均故意以 1 結束，不用 assert；只讀固定 BIN，不讀或修改 src、舊 run，不執行或模擬目標 ISA／硬體。固定 BIN 全長 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，地址基址假設 0x8000；腳本另固定 [0x145a0,0x145e6) 的 70 bytes，包含請求邊界外的四個 bytes。固定 bytes 只確保身份，不證明指令語義。

已核對的半開子範圍 [0x145a0,0x145a8)：

| 地址 | bytes | opcode | rd | funct3 | rs1 | imm[11:0] | 解讀 |
|---|---|---:|---:|---:|---:|---:|---|
| 145a0 | 83 47 81 02 | 03 | 15 | 4 | 2 | 40 | lbu a5,40(sp) |
| 145a4 | 03 47 91 02 | 03 | 14 | 4 | 2 | 41 | lbu a4,41(sp) |

條件式入口狀態：x2 為 frame 基址；假設位址加法為 RV32 模 2^32、兩處是可讀普通記憶體，且不觸發 fault 或 MMIO 副作用。若順序到達 0x145a8，x15/x14 分別為 frame+40/+41 的零擴展 byte，其他整數寄存器不變，無 stores；不保證入口實際可達或記憶體不與外部狀態 alias。此描述僅限兩條指令，不是 C 模型或完整實驗結果。

未完成：其餘壓縮指令及 stores 的逐欄位確認、最大範圍、完整 frame/alias/fault 契約、C11/C++17 continuation、獨立 dataflow oracle、bounded tests、編譯 mutants、編譯前後 host executable architecture guard，以及 source/test/header/helper snapshot 一致性。不能將此 survey 當作上述驗證。
