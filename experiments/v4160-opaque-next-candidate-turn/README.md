# 下一個 opaque 候選：局部靜態調查，未完成模型

**passed: false；沒有 C 模型、oracle、mutant 或 host 編譯測試。** 這次只能交付分析，不代表不存在可建模片段。沒有執行或模擬目標 ISA、韌體或硬體；沒有修改 `src`。

## 固定輸入及重播

`survey.py`只讀 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`：76800 bytes、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，以 base 0x8000 映射。它呼叫本地 `C:/Users/locky/Tools/radare2/bin/r2.exe` 作靜態線性解碼，逐行核對地址、長度與原 BIN bytes，並在結束時比較 BIN 快照。工具及環境按要求信任本地；沒有固定工具或其依賴 hash，這不是供應鏈驗證。

```
python -B experiments/v4160-opaque-next-candidate-turn/survey.py
python -O -B experiments/v4160-opaque-next-candidate-turn/survey.py
```

兩次實測均輸出相同十行解碼及 `survey_completed: true, model_checks_passed: false, passed: false`，刻意 exit 1。錯誤也 exit 1，但輸出 stderr 的 `survey_completed: false`。沒有編譯或執行 host 測試程式，因此沒有對 host executable 套用 guard，也沒有宣稱 guard 測試通過。

## 觀察和推論

先前 `experiments/v4160-opaque-sixth-c-model/` 指出 0x140ba 附近可調查；`experiments/v4160-opaque-control-flow-survey/` 是不完整線性掃描，並非 CFG 證明。這次固定 BIN 的 `[0x140ba,0x140dc)`（檔案 `[0xc0ba,0xc0dc)`）解碼如下：

```
140ba 9787ff1f auipc a5, 0x1fff8
140be 9387a76d addi a5, a5, 1754
140c2 9786ff1f auipc a3, 0x1fff8
140c6 83d6466d lhu a3, 1748(a3)
140ca 3e87     mv a4, a5
140cc 6380d40e beq s1, a3, 0x141ac
140d0 83d76700 lhu a5, 6(a5)
140d4 e395f43a bne s1, a5, 0x14c7e
140d8 8547     li a5, 1
140da d1a8     j 0x141ae
```

按照上述 RV32 解碼推算，a5 初值為 `0x2000c794`，第一個半字從 `0x2000c796` 讀取；第一個比較相等即止於 0x141ac，否則第二個半字從 `0x2000c79a` 讀取，第二個比較不等止於 0x14c7e，相等則令 a5=1 後轉至 0x141ae。每次 lhu 零擴展，與完整 32-bit s1 比較。這是解碼條件下的靜態推論，不是 runtime trace；其他輸入 register、讀取及 fault 狀態尚未形成正式合約。

調查並未證明此段在整個 repo 中不存在純 C 模型；亦未完成所有既有範圍比對。未知這些地址是否一般記憶體或 MMIO、是否具有讀取副作用及是否可讀；在沒有明確排除這些效應、競態和異常的條件之前，不能將固定值或兩次讀取視作無副作用純輸入。沒有完成對壓縮指令、branch displacement 的獨立逐欄驗證，也沒有證實所有入口、caller 或完整 CFG。不能把該線性解碼當作唯一入口或可直接替換的函式。

## 剩餘工作

建立明確假設：讀取為兩個一般記憶體 little-endian 半字、成功且無非同步更動或外部副作用，限定輸入暫存器和 frame／memory alias；先核對既有 C 模型實際覆蓋範圍及逐條 opcode/出口，再設計只到三個 edge 的 register projection。其後才可實作獨立公式 oracle、alias/endian 邊界和實際編譯 mutants；host 程式必須在唯一暫存目錄內、經已 pinned reviewed guard 檢查架構和前後 hash，normal 和 `-O` 均檢驗。此處尚未執行以上步驟，故不主張模型正確、完整 CFG 或整體通過。
