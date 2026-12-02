# byte 4：非零後續的離線有限解碼

原 BIN 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；ROM 位址減 `0x8000` 為檔案偏移。`nonzero_decode.py` 獨立解析所需 RV32IC 編碼，執行前驗證完整雜湊及兩個精確窗口，未知指令、未映射 RAM 或不符入口狀態均拒絕。`decode` 是低階解碼函數，直接呼叫者應先 `verify`；`run` 自行驗證。

在 `continuous_zero.run` 的合成入口條件下，input[3] = 4，leaf 回傳 1，`0x1084a` 不跳，從 `0x1084c` 繼續：

| 範圍 | 語意 |
|---|---|
| 1084c–1084e | a0=0，直接呼叫 820c，ra=10852 |
| 820c–821c | a5=2，unsigned 2 < a0 不成立；a5=gp+192+a0，對 RAM[a5+1] 寫入 0，返回 ra |
| 10852–10862 | a3=0、a2=2000、a1=0、a0=107c0；直接呼叫 9124，ra=10866 |

實際沿途 PC 與解碼操作數逐項列於 `test_nonzero_decode.py`。停在 **9124 首指令之前**：這是下一個較大例程的入口，非未知間接呼叫或返回；本次未推論其行為、返回、或後續排程。`nonzero_model.c` 是此有限片段的明確 C 語意轉寫，不是還原原始碼。加法使用 uint32_t 環繞，`write8` 使用同一個共享 RAM；gp 可以讓該寫入與既有 stack frame alias，測試有覆蓋此情況。模型不事先假定寫入和堆疊不重疊，亦不讀取未到達的儲存 ra。測試另覆蓋 gp 算術環繞。寫入 ROM 或未映射位址不在模型支援範圍。

此路徑以前段模型的合成狀態、可寫 RAM 和有效 gp 為條件；不證明真機可達、任何 provider 語意或呼叫之後會返回。沒有連接設備或執行原韌體。另以 host 真編譯 C11/C++17、O0/O2 對照原 BIN 的 Python CPU trace：比較成功停止狀態、全部共享 RAM、寫入事件，以及模型讀寫的暫存器（x0、x1、x3、x8、x10–x13、x15）；不聲稱比較其他暫存器。事件 PC 由模型唯一的 write8 呼叫位置標記，並非 host 執行的 RV32 PC。覆蓋 gp 32 位環繞、stack alias、未映射與 ROM 拒絕及入口拒絕；真編譯的 C 位址突變會被同一比較器檢出。拒絕時不比較部分執行暫存器，因 Python 介面只回報例外。這些是有限離線模型測試，不是對真機的證明。

在此目錄：

```text
python -B -m unittest -v test_nonzero_decode
python -B -O -m unittest -v test_nonzero_decode
python -B -m unittest -v test_nonzero_model
python -B -O -m unittest -v test_nonzero_model
```

正測涵蓋原影像解碼、前段銜接、狀態及共享 RAM；負測遍歷窗口所有非指令起始位址及結尾、截斷指令、變長編碼、不符非零入口及未映射寫入。原雜湊突變另以記憶體內副本重算測試用 SHA 和窗口：operand 突變實際執行後寫入位址與基準 trace 不同；store opcode 突變執行至該指令時被拒絕。這些 Python 負測本身不是 C 差分或真機驗證，測試亦不修改 BIN。C 語法檢查：

```text
"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe" -std=c11 -Wall -Wextra -Werror -fsyntax-only nonzero_model.c
```
