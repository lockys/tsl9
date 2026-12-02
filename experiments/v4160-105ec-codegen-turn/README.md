# V4.1.60 0x105ec：控制流程 codegen 離線探索

沿用前次的線性 image base 0x8000、48-byte reference 與 ISO C 候選；不使用舊的編譯輸出。reference BIN 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。原指令先讀 offset 4 一次；值大於 14 時返回 0，否則讀 offset 5 一次，對 10/30/20/f4（十六進位）返回 1。八個變體分別採原式、巢狀 if、goto、switch、累積結果、三元運算、布林位元 OR、XOR；均僅有這兩個條件式 volatile 讀取。第 8 號是獨立負控制而非候選：把 f4 改為 f5，故輸入 p[4]=0、p[5]=f4 時結果不同。

前提：p 指向存活且可讀的至少 6 個 unsigned char 元素之陣列（或可由 unsigned char 合法讀取的物件表示），p[4]、條件成立時 p[5] 之 volatile 存取必須有效；unsigned char 對齊為 1，沒有半字對齊要求。字元型別的物件表示存取允許別名；無 restrict、無更寬型別指標轉換。假設 CHAR_BIT=8（本目標成立），無未同步的資料競爭；volatile 本身不提供原子性、執行緒同步或 MMIO 語意的保證。函數體是 ISO C11/C++17；外層 section/used/noinline 是必要的編譯器放置擴充，extern C 確保 C++ 符號名，非宣稱整個翻譯單元沒有擴充。未使用 asm、builtin 或 witness。

## 重播

```
python -B experiments/v4160-105ec-codegen-turn/verify.py
python -OB experiments/v4160-105ec-codegen-turn/verify.py
```

NDK clang/LLD 18.0.2，`-pedantic-errors -Oz`、rv32imac_zicsr / ilp32、`--no-relax`；每個語言各自編譯八個變體及 semantic mutant。獨立暫存目錄、明確子程序最小環境、30 秒 timeout；列出工具版本與 SHA-256，工具、reference、來源前後檢查，程式不執行 target。比較的是 ELF 原位 0x105ec RX section **整段**，並檢查 symbol、map、relocation、ELF bounds/載入映射。ET_REL 的內部分支重定位不直接拿來比 bytes。mutation 對真實重新編譯的不同語意 ELF 及真實 ELF section 的複本改一 byte，均呼叫實際 comparator，必須精確拒絕 `complete bytes differ`；原始 ELF 對自身比較必須成功。此驗證器改編自已檢視的 `v4160-105d0-c-variants-turn/verify.py`，非通用對抗性 ELF parser；本機雜湊僅識別材料，不保證工具可信或防並行竄改。

兩種 Python 模式皆完成，exit 1、`passed:false`（全域完成並未建立）。兩種語言結果一致，所有 first_difference 均為 offset 0，均不匹配 48-byte reference：

| variant | linked size | first mismatch |
|---|---:|---:|
| 0 | 48 | 0 |
| 1 | 48 | 0 |
| 2 | 46 | 0 |
| 3 | 46 | 0 |
| 4 | 48 | 0 |
| 5 | 50 | 0 |
| 6 | 50 | 0 |
| 7 | 48 | 0 |

實驗是有限的編譯器與條件空間；不證明無其他 ISO C 寫法可匹配、不證明 caller、硬體、完整 image 或動態行為。Windows timeout 不保證終止所有子孫程序。
