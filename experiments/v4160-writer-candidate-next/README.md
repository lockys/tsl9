# 0x18ca4 writer：單一 C 受限候選

`candidate.c` 將既有五段指令投影合為單一可讀 C 函式，使用讀寫 callback 表示合成記憶體。這是另一種表示法，不是原 ABI、正式 source 替換、硬體模擬或可刷映像。沒有增加已選原圖覆蓋量。

`test_candidate.py` 校驗原 BIN SHA-256，解碼既有五段固定指令，對原有 11 組 bank、分支、位址環繞和合成 alias 案例，將 C11/C++17、`/Od` 和 `/O2` 實際編譯候選的輸出、完整有序讀寫與合成 RAM 比對五段解譯投影，並檢查未選中 bank 的輸出保留。callback 的單位元組讀取必須回傳零擴展的 byte。狀態讀取序列由測試注入，其他未映射位元組視為零；測試先根據案例選定要注入的狀態讀取次數，因此並非獨立的外設模型。此候選不能證明異常、真實周邊、可達性或全部寄存器行為。測試依賴既有 `experiments/v4160-peripheral-bank-next/`、原 BIN 和本機 MSVC 工具鏈；並非乾淨 checkout 發布證據。

`test_mutants.py` 另實際編譯三種 C/C++ 負控制：錯誤快取 bank 狀態、顛倒零分支讀取順序、忽略 `port+388` 的第二次讀取，並檢查預期的差異；後兩種在靜態記憶體案例中最終輸出可相同，只能透過操作順序區分。`test_changing_read.py` 額外注入合成的第二次讀取值 `0x20`：正常候選寫入 `0x2d`、省略 reread 的錯誤候選寫入 `0x0d`。正常候選另對照原 BIN 固定指令的分段解譯，並比較完整軌跡、輸出與 RAM；兩者採用同一腳本化讀取值。這是測試 callback 的行為，不表示硬體會如此變動。

```text
python -B experiments/v4160-writer-candidate-next/test_candidate.py
python -B -O experiments/v4160-writer-candidate-next/test_candidate.py
python -B experiments/v4160-writer-candidate-next/test_mutants.py
python -B -O experiments/v4160-writer-candidate-next/test_mutants.py
python -B experiments/v4160-writer-candidate-next/test_changing_read.py
python -B -O experiments/v4160-writer-candidate-next/test_changing_read.py
```
