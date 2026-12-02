# 0x19124 caller observation — 限定離線軌跡

## 重播

```sh
python -B experiments/v4160-19124-caller-observation/probe.py
python -O -B experiments/v4160-19124-caller-observation/probe.py
python -B experiments/v4160-19124-caller-observation/trace.py
python -O -B experiments/v4160-19124-caller-observation/trace.py
```

以上四次均通過。`probe.py` 固定驗證 76800-byte BIN 的 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，核對四個原始窗口，獨立解出 0x9a6a JAL 的 rd=x1、target=0x19124、return=0x9a6e；記憶體副本上的 BIN 與各窗口單 byte 變造均被拒絕。

`trace.py` 用 prior 試驗的 source 快照，以同一 spec flags 真正分別編譯 C11、C++17 ET_REL；clang hash 由 spec 檢查，source hash 固定為 `bbdbd82acd2c6c9c4b39c500934b0c893826d07ce2f793eb391b06a8b081b5c4`。沿用 prior `check_candidate` 與其 ELF reader，核對 section、symbols、relocations、精確 22 bytes `37160240144e99c1558d21a01345f5ff758d08ce8280`；編譯產物僅存在 TemporaryDirectory。這些 Python 模組和 spec 是本地信任依賴，實驗並非完全獨立於既存檔。

## 解碼與合成狀態

這不是通用模擬器：實作一個 fail-closed RV32I/RVC 子集，對選定的壓縮指令採 exact-encoding 語意表，JAL 和 ADDI 從實際選取的指令 bytes 解碼。只有明確指定的 stop PC 可正常停止；未知指令直接報錯，不以 ABI 假設補完。逐條列印原 helper `[0x19124,0x19142)` 和兩 leaf `[0x19160,0x1917e)`、`[0x1917e,0x1919c)` 的兩分支所有指令；其目的暫存器均非 a2/a3。另以兩種 a1 輸入在各 leaf 真實 bytes 上走到各自 ret，檢查 word MMIO 讀寫、結果與 a2/a3。人工對照本機 radare2 rasm2 6.2.4 的三個窗口反組譯；這不是對解碼器的形式驗證。

合成初始狀態：caller PC=0x9a6a，a0=0x40、a1=0 或 1、a2=0x12121212、a3=0x13131313、s0=0x10、s1=0x20；三個 word MMIO 值分別在 0x4002100c=0x12345678、0x40021010=0xabcdef01、0x40021018=0x13579bdf。取原 caller 指令執行 JAL，第一個 callee 分別選用原 BIN helper 或實編 ELF 22 bytes，之後完全使用原 BIN caller、0x1917e 和 0x19160 指令。假設成功 MMIO、無異步干擾，不假設私有 ABI 保存任何暫存器。輸出每條已執行指令、下一 PC、a0–a3 及逐筆記憶體事件。兩種 a1、C/C++ 都逐條執行到 **0x9a96**，即實際第一個尚未處理的指令 `b7e700e0`（lui a5,0xe000e），尚未執行該指令；不是初始化函式返回邊界。

此限定合成軌跡中，原路徑在 0x9a96 保持 a2/a3=0x12121212/0x13131313；candidate 路徑為 0x40021000/0x13579bdf。兩者 10 個記憶體讀寫的種類、地址和值相同（執行 PC 不同），最終合成 MMIO 狀態相同。各路徑的 10 筆事件均逐筆比對手寫 oracle，包括實際 PC、種類、地址與值；原版和 candidate 同時交換同兩筆事件的共通次序變造，即使兩者仍彼此相等，也分別被 oracle 拒絕。另在原 caller 實際會到達的 helper 指令注入 `0000` 並經 `run()` 驗證報錯；將 candidate 入口替換成 `jal ra,+4` 時，驗證解碼目標為 overlay 的 0x19128，並經 caller 真路徑以非預期呼叫拒絕。caller 後續兩次 0x1917e 和兩次 0x19160 呼叫均真正執行，而非假設保存。這只證明到 0x9a96 的所列合成案例，不證明後續指令、初始化返回、實機可達、上層讀取或 ABI 等價；未連接設備、修改原 source/BIN 或提交。
