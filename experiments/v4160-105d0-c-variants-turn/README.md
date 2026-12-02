# 0x105d0 C 結構實驗（僅局部、未批准 formal）

以 `v4160-105d0-pure-c-turn` 的 reviewed reference 與 source proposal 為起點；使用同一 pinned 76800-byte BIN（SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，base 0x8000）。完整參考範圍 [0x105d0,0x105ec)，28 bytes：`8347750091eb0357850009e78347a50093b717003e8582808147edbf`。這是靜態局部範圍及 ABI 推斷，不證明全映像所有入口或實際物件性質。

## 語意前提和變體

假設 `p` 的指標運算有效，所經路徑上的 volatile byte 可讀；若讀取 halfword，`p+8` 正確對齊且是能依 C effective type / C++ lifetime 和 aliasing 規則讀取的 unsigned short 物件。byte array 本身不足以證明此條件。假設不存在資料競爭、無 UB、讀取可正常完成；volatile 不保證原子性或同步，也不是硬體 MMIO 的證明。以同一次各次讀取值比較，所有版本恰讀 p[7]；只有其為零才讀 halfword；兩者皆零才讀 p[10]；返回三者均零的 0/1。禁止以無條件讀取或 bitwise 結合 volatile loads 取代短路：那會引入未控制的記憶體讀取。此限制由固定的七個來源結構人工審核，不是通用 C 靜態分析器。

| VARIANT | 結構及等價理由 |
|---|---|
| 0 | early return：前兩項非零直接返回零。 |
| 1 | nested ternary：各條件只在前項為零時求值。 |
| 2 | local result 預設零；兩個反向巢狀條件均通過才賦最末比較。 |
| 3 | condition inversion，`&&` 短路確保第二讀取受控；成功時才讀末 byte。 |
| 4 | 巢狀 switch：只在前項結果為零的 case 繼續。 |
| 5 | 前兩個 early return 不變；最後布林值只可能 0/1，`1u ^ (p[10] != 0)` 等於 `p[10] == 0`。 |
| 6 | `__builtin_expect` 只提示分支機率，不改值或讀取條件；它是 clang 擴展而非 ISO C。 |

只有 0–5 的變體邏輯是 ISO-C source candidates；id 6 使用 clang 的非可攜擴展 `__builtin_expect`，不是純 ISO C。共七個觀察到的變體（每種各以 C11 和 C++17 建置），並非七個純 ISO-C 候選；共同的 `__attribute__` 亦是編譯器擴展，故這些完整實驗翻譯單元都不是嚴格 ISO C。無 inline asm、opaque bytes、target execution 或模擬。

## 實測及重播

```
python -B experiments/v4160-105d0-c-variants-turn/verify.py
python -OB experiments/v4160-105d0-c-variants-turn/verify.py
```

以下保留歷史觀察：正常和 Python `-O` 均實測執行全部 14 次編譯與原位連結，均 exit 1、`passed:false`。目前 verifier 的每筆結果另以 `compiler_extension` 標示變體邏輯：id 0–5 為 `false`、id 6 為 `true`；此欄不涵蓋共同的 `__attribute__`。NDK clang/LLD 18.0.2，C11/C++17，RV32IMAC_Zicsr ILP32，`-Oz`，LLD `--no-relax`。每一種在兩語言均為 26 bytes，對完整 28-byte reference 首次差異為 offset 1（VA 0x105d1）；無 match：

- 0–5：`8345750081e58355850099c1014582800345a500133515008280`
- 6：`8345750089e98355850091e50345a50013351500828001458280`

builtin 導致的不同配置只是本次編譯實驗結果，不代表語義更接近或正式可用。即使日後 match，也只證明此工具鏈條件下局部原位 bytes 相等，不能批准 formal 或完整韌體整合。

`verify.py` 本地複製前例 ELF parser，不執行或載入舊 helper；檢查 ELF 身分、完整 section、符號、RX 映射、重疊、map ownership、linked relocation 禁止及 object local branch relocation 篩選。不是通用對抗性 ELF 驗證器，也不證明全部依賴閉合。錯誤帶語言/variant 上下文並回報 `passed:false`。每次使用本地隨機獨立暫存目錄及子目錄、不覆寫舊 runs，子程序 whitelist 環境、30 秒 timeout，工具使用前後 SHA-256；hash 是身份紀錄而非來源認證。假設可信本機 Python、檔案系統和工具且無並行修改；Windows timeout 未必清除子孫程序。未改正式 src、舊 runs、硬體。
