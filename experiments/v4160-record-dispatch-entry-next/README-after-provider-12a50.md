# v4.1.60 從 provider 返回到下一次呼叫

獨立模型 `after_provider_12a50.c`、測試 `test_after_provider_12a50.py`；不依賴同目錄其他實驗。輸入是間接 provider **已返回**、PC 為 `0x12a50` 的完整 RV32 整數暫存器，以及共用位址空間的記憶體 callback；不推測 provider ABI 或它曾做什麼。x0 固定為零。結束於下一個函式入口，並不執行該函式。

原始 decoded BIN 全檔 SHA-256 固定為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，長度 76800 bytes，映射基址 `0x8000`。測試從原 BIN 讀取並以位元欄位解碼：

- `0x12a50` LUI a0, 0x40006
- `0x12a54` C.ADDI4SPN a1, sp, 12
- `0x12a56` ADDI a0, a0, 0x400
- `0x12a5a` JAL ra, `0x18ca4`；連結位址 `0x12a5e`

區間為半開 `[0x12a50, 0x12a5e)`；`0x12a5e` 指令不在模型內。此片段沒有資料記憶體存取，預期 callback 序列為空，記憶體保持不變。測試使用同一 sparse byte map 表示所有地址，涵蓋 sp 加法 wrap、stack 與常數地址 alias；比較所有整數暫存器、PC、callback 事件順序和整份記憶體。有限解碼器不支援其他 ISA 指令；以有效編碼變更及不支援／截斷輸入檢驗解碼，並以真實編譯 C 結果對照語意變更的 decoder 作負向控制。

在 Windows、已安裝 MSVC Build Tools 的環境執行：

```
python experiments/v4160-record-dispatch-entry-next/test_after_provider_12a50.py
python -O experiments/v4160-record-dispatch-entry-next/test_after_provider_12a50.py
```

兩種模式各執行 2000 組 C11 與 C++17 差分；編譯輸出僅在暫存目錄。這是成功記憶體與離線指令語意模型，不涵蓋 fault、非同步事件、硬體、provider 內部或下一函式的行為，也不證明完整 dispatcher 的正確性。
