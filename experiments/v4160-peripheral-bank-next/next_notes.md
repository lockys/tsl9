# 0x18cc6 下一片段：離線、有限模型

## 靜態證據與邊界

以唯讀 r2 6.2.4、RV32、BIN 映射基址 0x8000，從 0x18cc6 反組譯。原 BIN 為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，全檔 SHA-256 固定為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；位址對應檔案偏移為位址減 0x8000。

| 位址 | 原始 bytes | 指令 |
|---|---|---|
| 18cc6 | 93974600 | slli a5,a3,4 |
| 18cca | aa97 | add a5,a5,a0 |
| 18ccc | 03a70718 | lw a4,384(a5) |
| 18cd0 | 058b | andi a4,a4,1 |
| 18cd2 | 23a0e718 | sw a4,384(a5) |
| 18cd6 | 03c68500 | lbu a2,8(a1) |
| 18cda | 03c59500 | lbu a0,9(a1) |

選取入口 0x18cc6 至出口 0x18cde（不包含出口的 `bnez a2,0x18d66`）。因此本片段先計算 `(a0 + (a3 << 4)) mod 2^32`，讀取偏移 384 的 word，保留 bit 0 並寫回，再依次讀取 a1+8、a1+9 的 byte。假設小端共享合成記憶體，兩個 byte 讀取可以看到前面的 word 寫入。a3 測試也包括非上游實際選值，只是模型壓力測試，不表示其可達。

## 重現

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B experiments/v4160-peripheral-bank-next/test_next_fragment.py
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B -O experiments/v4160-peripheral-bank-next/test_next_fragment.py
```

兩者通過；各自以 MSVC `/W4 /WX /O2` 編譯 C11 和 C++17 host DLL，對每個版本比較 512 組。`vcvars64.bat` 出現 `vswhere.exe` 找不到的警告，但編譯及連結成功。建置產物只在此目錄的 `build/next_fragment_*`。兩個模型均為測試程式，不執行固件。Python 使用明確例外而非 assert，以便 `-O` 仍檢查。

測試從已驗證 SHA 的原始機碼有限解碼 opcode、暫存器、立即數和長度，檢查七條指令及精確邊界；逐條各做一個低位元變異拒絕測試，另拒絕空、截斷和未知指令。這不等於測試所有變異。獨立 C callback 模型對照解碼後的逐指令模型：比較輸出 a5/a4/a2/a0、完整有序讀寫 trace、共享 byte 記憶體最終狀態。涵蓋位址環繞、數值上與程式位址重疊、a1 byte 與 word 不同偏移重疊、四種 word 及不同 bank；明確見證 word 原為 FFFFFFFF 時重疊 byte 在 store 後讀到 01、00。此處讀寫 code 位址只是合成記憶體，不修改或讀取指令來源。

## 未證實事項

不模擬完整 CPU、異常、未對齊存取、實際匯流排/MMIO side effect、記憶體保護或外部併發；所有地址都是可讀寫的合成 bytes，32 位元位址繞回是模型假設。未比較其他未修改暫存器、旗標或後續 branch，亦未整合上游 bank 選取或證明入口真實可達、裝置狀態或硬體行為。兩個軟體模型一致不等於實機驗證。
