# 0x18cec 匯合後：至下一組來源讀取前

## 原始指令與邊界

唯讀反組譯原檔 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，全檔 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；RV32 映射基址 `0x8000`，檔案偏移為位址減 `0x8000`。命令：

```powershell
& 'C:\Users\locky\Tools\radare2\bin\r2.exe' -q -a riscv -b 32 -m 0x8000 -c 'e scr.color=0; pd 16 @ 0x18cec' firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
```

```text
18cec 23a0e718  sw   a4,384(a5)
18cf0 03c7a500  lbu  a4,10(a1)
18cf4 3d8b      andi a4,a4,15
18cf6 2385e500  sb   a4,10(a1)
18cfa 03a64718  lw   a2,388(a5)
18cfe 419a      andi a2,a2,-16
18d00 23a2c718  sw   a2,388(a5)
18d04 03a64718  lw   a2,388(a5)
18d08 518f      or   a4,a4,a2
18d0a 23a2e718  sw   a4,388(a5)
18d0e 03c6c500  lbu  a2,12(a1)   # 不執行
```

入口包含兩條先前分支匯合的 store；出口 `0x18d0e` 不包含，這裡完成 byte 正規化及下一 word 的兩次讀寫，之後開始另一組來源 bytes 的組裝。這是操作分組的自然切點，不是函式結束或控制流分支。入口 `a1,a5,a4` 直接給定，不宣稱任意值皆從上游可達。`a5+384` 先寫入，再讀寫 `a1+10`；之後 `a5+388` 的 read/clear/write 和再次 read/or/write 不能合併成一次 callback：別名或有副作用的讀取可能使順序重要。這裡只有合成普通記憶體，沒有聲稱真實硬體寄存器語意。

## 驗證

`tail_model.c` 是獨立 callback C11/C++17 模型；`tail_test.py` 在驗證完整 BIN SHA 後從實際 bytes 有限解碼指令長度、opcode、暫存器和有號立即數，逐條對照上述合約並解譯。它比較出口 `a2,a4`、完整有序讀寫（地址、寬度、值）與合成記憶體；每次 420 組，覆蓋輸入 byte 與兩個 word 的重疊、數值上重疊程式位址、位址及 word bytes 32-bit wrap、各種入口值。明確見證 `a1+10 == a5+384`：入口 store 的 `ab` 被後續 byte load 看到，並寫回 `0b`。每條指令各翻轉一次低位後均拒絕，另拒絕空、截斷與不支援編碼；不是所有變異的窮舉。

語意負對照 `TAIL_MUTANT` 省略第二次 word read，重用第一次遮罩後的值；在 `/Od` 和 `/O2` 下以 trace 比較各被拒絕。此記憶體模型中該 mutant 的最終值可能相同，因此必須比較 trace；不是證明能偵測所有錯誤或所有 MMIO 行為。

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B experiments/v4160-peripheral-bank-next/tail_test.py
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B -O experiments/v4160-peripheral-bank-next/tail_test.py
```

兩次通過；每次 MSVC `/W4 /WX` 分別建置 C11 和 C++17 `/Od`、`/O2`，以及兩個 C mutant，產物均在 `tail_build/`。`vcvars64.bat` 提示找不到 `vswhere.exe`，但編譯連結與執行成功。Python 使用明確例外，不依賴 `assert`。

## 限制

僅合成小端可讀寫 byte 記憶體，地址加法及跨 byte 以 32 位模數繞回；允許未對齊存取，不模擬異常、匯流排、保護、讀取副作用、非同步競態或裝置。指令 bytes 來自獨立唯讀原檔，數值重疊不會影響解碼。未比對其他未改變暫存器、上游整合或 `0x18d0e` 以後的執行；模型相符不等於韌體或實機驗證。未執行韌體、連接設備或修改原 BIN。
