# 延遲採樣候選：有限離線實驗

`late_candidate.c` 是普通 C 函式，提供 flag 位址及 finish 函數指標儲存位置；非零 payload 時呼叫 provider，正常返回後讀 flag，依序清 key、payload，之後讀 finish 並呼叫。這修正 `candidate.c` 將兩者以值提前傳入的限制。flag 指向 key 的 byte 時，先讀 flag 再清 key 的次序會影響結果。provider 必須遵循 host ABI、正常返回；本實驗假設單執行緒、普通 RAM、有效物件及函數指標、無 fault。沒有 volatile/MMIO、並發、非返回或故障語意。

## 重現

```text
python -B experiments/v4160-callback-match-codegen/test_late_candidate.py
python -B -O experiments/v4160-callback-match-codegen/test_late_candidate.py
```

實際 host 編譯 C11、C++17 各不最佳化及最佳化（既有 helper：Windows MSVC `/Od`、`/O2`，其他平台 `-O0`、`-O2`），再呼叫編譯出的函式。相同合成 provider 分別用於固定 BIN 指令 decoder、既有 `match_projection.c` 和 host 候選；前兩者完整比較邊界 registers、RAM、事件、PC trace、provider 觀測。候選比較 provider 看到的清除前內容、清除結果和 finish 目標/參數。模型停於 0x910e，沒有呼叫 finish；將 r6/r10/r11 映射為目標/flag/mask 是明確 adapter，不是 ABI 證明。

覆蓋 payload 零與非零、兩個目標、provider 不改值或改 flag 和目標；零 payload 不呼叫 provider，故沒有 side effects。另測 flag 指向 key 的最低有效 byte：host 依 `sys.byteorder` 選擇該 byte，RV32 模型使用小端最低位址；C/C++ unsigned char 可存取物件表示，不以不相容型別指標假造 finish alias。檢查模型 flag 讀取發生於兩個依序清除之前；host 沒有攔截全部記憶體事件，順序來自候選源碼和可觀察 alias 結果。各 host 組合實際編譯 early-flag 與 early-finish 負控制，使用同一模型和 host 比較流程，具體核對模型 `(0x2222, 9, 4)` 與前者 `(0x2222, 3, 4)`、後者 `(0x1111, 9, 4)`；不將其他 assertion 失敗當成拒絕證據。

## RV32 object 對照

測試另用原 `probe.py` 的正式 manifest standard C/C++ profiles、clang 和 ELF 檢查，在暫存目錄編譯候選，先核對原 BIN 身分及 68 bytes 原段 `[0x90cc,0x9110)`，再分別斷言 C/C++ object 函式長度為 80、bytes 等於以下固定預期且兩者相等，並印出相等性與 relocation-aware 結果。此固定預期適用於本次既有工具與 profile；工具變更導致不匹配時測試會失敗，而非自動接受新結果。若原 clang 不存在則明確 skip。本機 C 和 C++ 均為 80 bytes，兩者 bytes 相同但與原段不相同（非 relocation-free byte identical）：

```text
011106ce22cc26ca4ac84ec652c42e84b145b304b402aa9488443a89328a9389840011c1829603450a0023a20400832709008545b3958500c205c18123a00900f2406244d2444249b249224a05618287
```

這只是特定編譯器/profile 的可重現 object 比較，不能推論所有編譯器；非寄存器、frame、尾跳、原位替換或完整韌體等價證據。沒有連接設備、執行原 BIN 或修改原 BIN/正式 source。
