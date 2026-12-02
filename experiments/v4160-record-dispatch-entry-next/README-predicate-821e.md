# 0x821e predicate：離線受限投影

`predicate_821e.c` 是 host C11/C++17 callback 投影，不是韌體或 ABI 實作。輸入 PC 假定為 0x821e；保留 gp、ra，更新 a0/a4/a5，PC 為 `ra & ~1`。所有位址算術均模 2³²。同步 callback 必須成功返回、不得修改 state 或非局部跳出；byte 返回低 8 bit，word 返回 32 bit。

實際順序是先 word 讀 `[gp+84]`，再 byte 讀 `[pointer+4]`，即使完整 unsigned 32-bit index 大於 2 也是如此。bit 3 清除且 index ≤ 2 才讀 `[gp+193+index]`，結果為 byte < 3。早退的 a4/a5 殘值亦受測。讀取交易使用共享稀疏 byte map、little-endian，缺省 byte 為 0；pointer、flag、index 資料和跨 0xffffffff 的讀取可以互相重疊。這些成功、可未對齊讀取的假設**不代表硬體支援**；不模擬 fault、MMIO、中斷、並行修改、實機 timing 或 ABI。

`test_predicate_821e.py` 直接 pin 原 BIN 全檔 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，並 pin `[0x821e,0x8248)` SHA-256 `4af30f18b196e304a5b6d30bb167ee2a02c567c4ffcf4e36bb4f72e6204bcdcd`。有限解碼器解出 15 個原始指令的操作數和分支目標，逐條比對；指令逐一 mutation、截斷和不支援編碼受檢。解碼列直譯器獨立於 C 投影，比較暫存器及逐次讀取的地址、寬度、值、順序。3000 個固定種子案例包含 unsigned 邊界、隨機 32-bit index、alias、wrap 和所有三種讀取／結果路徑；這不是窮舉所有 2³² 個 index 或形式證明。

另 pin 並解碼前段 0x12a14，將其 C 投影的兩種可呼叫分支串接到本投影，確認 a0=0、ra=0x12a26 與共享記憶體交易順序；拒絕分支不呼叫 predicate。前段其他特性見 `README-next-12a14.md`。

Windows 已安裝 MSVC 環境，編譯產物只在系統暫存目錄：

```text
python experiments/v4160-record-dispatch-entry-next/test_predicate_821e.py
python -O experiments/v4160-record-dispatch-entry-next/test_predicate_821e.py
```

檢查不使用 Python assert；本實驗不接設備、不修改原 BIN 或正式 source。
