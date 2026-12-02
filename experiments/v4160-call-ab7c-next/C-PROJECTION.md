# 0xab7c–0x8202–續段 C 投影

`projection.c` 是有限離線投影，不是重建出的正式韌體 source。介面以 32 個 `uint32_t` 表示暫存器，呼叫者提供 context 與逐 byte 讀、寫 callback；另提供指令層級記憶體事件 callback（讀寫、起址、寬度及值）。呼叫者須提供 x0=0、完整的有效輸入與每次讀取所需的合成 byte；callback 不應自行改動暫存器。C 使用 unsigned 運算及 byte 位址遞增，均模 2^32。stack word 小端逐 byte 存取；每條指令之間不快取 memory，故保留別名及順序。

依序投影 0xab7c 起的保存、全域讀取與比較；不等時 0xab92 JAL 寫 ra=0xab96，實際由 callback 在 0x8206 讀取 0x2000bee1，並按 0x820a ret 的 ra & ~1 返回；續段停在 0xaba8 的 JAL 前（target 0x167a6），或 0xabbe 的 ret 前（target 為 ra & ~1）。因此不執行第二個 JAL、ret 或其目的地。相等的初始比較直接走還原路徑。stop 陣列包含 PC、target、種類；另保留 getter 非預期返回的診斷 stop。

`test_projection.py` 使用既有 `test_getter_composition.compose` 作 reference；它先檢查全 BIN 長度和 SHA-256 及各區指令 bytes，並按實際 BIN 局部指令組合。比較全部 32 registers、完整合成 byte map、stop PC/target/種類與順序 read/write 事件；reference 中的 JAL 和 getter 指令 trace 不列入記憶體事件比較，其影響仍由 registers 與 stop 檢查。getter 的讀取是真正執行 C callback，而非測試直接注入 getter 結果。

測試涵蓋 256 個低 byte choice 的相等及不等、getter 0/1/255、所有 getter byte、超過 255 的 a0、兩比較方向、奇偶 ra、stack 位址 wrap，以及兩固定 RAM bytes 與三個保存槽的每個 byte 別名。續段 r8==r9 的分支在這個完整組合中因前段相等時跳過 getter 而不可達，不宣稱已在組合中覆蓋。三個真編譯 mutant 分別改 JAL link、getter 位址、比較方向，每個都經同一完整比較拒絕，C11/C++17 及 /Od、/O2 四種組合均檢查。

```text
cd experiments/v4160-call-ab7c-next
python -B test_projection.py
python -B -O test_projection.py
```

兩種 Python 模式均通過（各 1 test，含四種編譯設定及三個 mutants）；本機 MSVC 環境初始化印出找不到 `vswhere.exe` 的警告，但所有編譯及執行成功。測試使用暫存目錄編譯 DLL。此為有限樣本和共享 RV32/byte-map 假設下的比較，不證明通用正確性、實機記憶體、對齊例外、MMIO、副作用、中斷、並行、ABI、上游可達性或後續呼叫行為；沒有連接設備、修改 BIN 或既有 source。
