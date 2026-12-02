# 0x18d0e 至 ret：payload 打包

## 原始證據與邊界

唯讀原檔 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`；全檔 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。沿用 RV32 映射基址 `0x8000`，檔案偏移為位址減 `0x8000`。唯讀命令：

```powershell
& 'C:\Users\locky\Tools\radare2\bin\r2.exe' -q -a riscv -b 32 -m 0x8000 -c 'e scr.color=0; pd 30 @ 0x18d0e' firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
```

```text
18d0e 03c6c500 lbu a2,12(a1)   18d12 03c7b500 lbu a4,11(a1)
18d16 2206     slli a2,a2,8    18d18 598e     or a2,a2,a4
18d1a 03c7d500 lbu a4,13(a1)   18d1e 4207     slli a4,a4,16
18d20 598e     or a2,a2,a4     18d22 03c7e500 lbu a4,14(a1)
18d26 6207     slli a4,a4,24   18d28 518f     or a4,a4,a2
18d2a 23a4e718 sw a4,392(a5)
18d2e 03c60501 lbu a2,16(a1)   18d32 03c7f500 lbu a4,15(a1)
18d36 2206     slli a2,a2,8    18d38 598e     or a2,a2,a4
18d3a 03c71501 lbu a4,17(a1)   18d3e 4207     slli a4,a4,16
18d40 598e     or a2,a2,a4     18d42 03c72501 lbu a4,18(a1)
18d46 6207     slli a4,a4,24   18d48 518f     or a4,a4,a2
18d4a 23a6e718 sw a4,396(a5)
18d4e 03a70718 lw a4,384(a5)   18d52 13671700 ori a4,a4,1
18d56 23a0e718 sw a4,384(a5)   18d5a 3685     mv a0,a3
18d5c 8280     ret
```

範圍 `[0x18d0e,0x18d5e)` 共 27 條；`ret` 已包含，後面的分支目的碼不包含。依序讀 offset 12、11、13、14，寫 word 392；接著讀 16、15、17、18，寫 word 396；最後讀取 word 384、設 bit 0、寫回，返回值來自入口 a3。第一個 word store 可因 record 別名而改變第二組 payload 讀取，故不能預先快取所有 bytes；在此普通記憶體模型中兩個 payload store 均不與最後的 word 384 重疊。

## 測試與限制

`pack_model.c` 是明確順序的 callback 模型，`pack_test.py` 重用既存 `tail_test.py` 的小端合成記憶體、基礎有限解碼及 BIN 路徑設定，另對本段擴充所需指令欄位解碼；逐條對照合約後解譯原 BIN 指令。固定全檔 SHA、每條指令各翻轉首 byte bit 0 測拒絕，並測空、截斷、不支援輸入；並非所有編碼或變異的窮舉。比較 a0/a2/a4、完整有序 callback 位址／寬度／值和共享記憶體。792 組覆蓋 payload 與 stores 的別名、可改變後續讀取的重疊、程式數值地址重疊、32-bit 地址繞回及 word 跨 `0xffffffff`，不是所有輸入的證明。

三種明確、定義良好的 C 語意 mutant：清除而非設定 bit 0、第二組首讀偏移 15 而非 16、第一個 word store 位址加一。每種均以 C11 `/Od`、`/O2` 實編並被差分拒絕。正常模型 C11/C++17 各以 `/W4 /WX` 和 `/Od`、`/O2` 實編。編譯輸出使用系統暫存目錄，測試完成後清理。`vcvars64.bat` 報缺少 `vswhere.exe`，但編譯、連結和執行成功。

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B experiments/v4160-peripheral-bank-next/pack_test.py
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B -O experiments/v4160-peripheral-bank-next/pack_test.py
```

兩次均通過；測試不依賴 Python `assert`。byte 讀取 callback 必須返回零擴展的 8-bit 值；比較僅涵蓋出口的三個暫存器而非逐指令狀態。測試另以固定值檢查共享記憶體 helper 的跨界小端 byte 和讀回，但沒有專門的跨界錯誤 mutant。僅模擬普通小端 byte 記憶體；地址和逐 byte 繞回、未對齊存取均屬測試模型，不代表真實硬體可用。未模擬 MMIO 副作用、併發、匯流排、權限或例外；ret 只投影為終止與 a0，不驗證實際返回位址或其他暫存器。入口值不宣稱皆由上游可達；程式 bytes 與合成資料記憶體分離，因此數值重疊不模擬自修改程式。未執行韌體、連接設備或修改原 BIN。
