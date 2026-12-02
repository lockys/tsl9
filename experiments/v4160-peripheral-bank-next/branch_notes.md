# 0x18cde 至 0x18cec 離線分支模型

原始輸入為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，RV32 映射基址 0x8000。唯讀 r2 直接核對（位址／bytes／指令）：

```text
18cde 41e6       bnez a2,18d66
18ce0 9841       lw a4,0(a1)
18ce2 03a60718   lw a2,384(a5)
18ce6 5607       slli a4,a4,21
18ce8 498f       or a4,a4,a0
18cea 518f       or a4,a4,a2
18d66 d841       lw a4,4(a1)
18d68 03a80718   lw a6,384(a5)
18d6c 0e07       slli a4,a4,3
18d6e 498f       or a4,a4,a0
18d70 518f       or a4,a4,a2
18d72 33670701   or a4,a4,a6
18d76 9dbf       j 18cec
```

入口包含 branch；出口不執行 0x18cec 的 store。兩路各先讀 a1+0 或 a1+4，再讀 a5+384；前者改寫 a2、保留入口 a6，後者保留入口 a2、改寫 a6。未限制輸入 a2 或其他入口值；隨機、極值和不對齊地址只是模型測試，不宣稱真實可達。

`branch_model.c` 是以 callback 讀取共享合成小端 byte 記憶體的 C11/C++17 模型。`test_branch_model.py` 對 SHA-pinned 實際 BIN 分別按指令格式解碼 opcode、寄存器、立即數及長度，檢查兩區間與控制流目標，再由有限逐指令解譯器對照 C 模型的全部六個建模寄存器、有序讀取 trace 與最終記憶體。測試 140 組，涵蓋 32 位位址和 word byte 的 wrap、相同或部分重疊的來源地址及與程式地址數值相同的合成記憶體。每條指令各測一次低位元變造並要求合約拒絕；亦測空、截斷及未知編碼。這不是所有變造的窮舉。C negative mutant 在普通路徑保留兩次讀取但交換順序，普通及最佳化建置都被測試偵測；未測所有可能重排序。

重現（只使用本機，產物在 `build/branch_new/`）：

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B experiments/v4160-peripheral-bank-next/test_branch_model.py
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B -O experiments/v4160-peripheral-bank-next/test_branch_model.py
```

兩次通過，各編譯 MSVC C11/C++17 `/Od` 與 `/O2`，另編譯兩個 C mutant。`vcvars64.bat` 印出找不到 `vswhere.exe` 警告，但編譯、連結與執行成功。Python 檢查不依賴 assert。

模型不是完整 CPU：只追蹤 a0、a1、a2、a4、a5、a6，不比較其他寄存器。合成記憶體允許所有位址及未對齊讀取，讀取不改變記憶體；因此不假設也不證明實際 MMIO 副作用、對齊陷阱、保護、匯流排行為或外部併發。保留兩次獨立 callback 和順序，但此測試不模擬有副作用的讀取。沒有執行韌體或連接設備，亦未證明完整前後流程或實機行為。
