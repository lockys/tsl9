# 145a0 → 82a8 continuation：未完成的靜態 survey

**沒有 model；整體 `passed: false`、exit 1。** 此處只核對 reference 身分與兩個證據窗口，尚未獨立確證完整 handoff 語義邊界，不能將 byte pin 或其他實驗的敘述當作 model 證明。沒有執行或模擬 target ISA，沒有執行外部 target，也沒有修改 src、舊 run、BIN 或硬體。

在 repository root 執行：

```
python -B experiments/v4160-145a0-82a8-continuation-model/survey.py
python -B -O experiments/v4160-145a0-82a8-continuation-model/survey.py
```

腳本唯讀固定 reference BIN：長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，VA = file offset + 0x8000。比對 [0x145a0,0x145ea) 與 [0x82a8,0x82d2) bytes；每個窗口 byte 分別翻轉最低 bit 的測試僅測證據 guard，不是語義或 compiled mutant 測試。`evidence_checks_passed` 不代表 model 正確。

既有 `experiments/v4160-opaque-145a0-dataflow/README.md` 描述 pack 至 call 前；`experiments/v4160-145e2-callee-contract/README.md` 描述 82a8 的靜態 shuffle 和間接尾跳。這些是調查線索而非本實驗獨立證明。待核對的條件式命題：frame[39..46] 依序寫入 frame[52..59]；pinned caller 的 callee entry 為 a0=sp+36（32-bit wrap）、a1=0x2000c1f4、a2=12，dynamic PC 為 slot value 清除最低 bit、ra=0x145e6。slot value 只能當資料，不能 dereference；不推定其 target 的操作或返回。

停止原因：尚未在本實驗中完成 call 編碼和 82a8 全窗口的逐欄位核對、完整暫存器輸出及保留契約、普通 byte memory/no alias/fault/MMIO 假設的組合證明；亦沒有獨立公式 oracle、C11/C++17 host model、實際編譯 mutants、執行檔架構前後 guard、helper/source snapshots 的驗證。舊實驗也明確不保證完整 caller/slot 行為；不能用另一份自寫公式冒充獨立證據。需先完成上述靜態邊界，再建受限於 pinned caller path 的純資料流模型；外部 target 效果仍須保持未解析。
