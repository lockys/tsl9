# BED5 的 A874 寫入：有界靜態路徑

證據限定於 GitHub main 指定 commit `d6e2391030eee86cc73426c206c47c7750e00c57` 的 raw source `src/native/receive/record_field_transitions.c`（blob `2e974f2e4fd6ad6c7c60aee940a92828dc1d7fa3`，特別是 lines 339–358、483–544、592–605）及本地 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`：76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，映射基址 `0x8000`。這不是當前工作樹或全域完整 source 的證明。source 與 BIN 分別是證據；未編譯或證明二者整體等價。

選定的條件式路徑：

* `a7d2` 起令 `a3=(s1-1)&255`、`a4=(s0-1)&255`、`a5=1`，從 `0x2000bed4` 讀 byte 至 `a2`。若 `a2=0`，`a7ec` 的 beq 不取，`a7f0` 的 c.beqz 取至 `a84c`。
* `a84c` 的 `bgeu a5,a3` 不取需 `a3>1`；`a850/a854` 從 `0x2000bed5` 讀 unsigned byte 至 `a3`；`a858` 的 `bgeu a5,a4` 不取需 `a4>1`。
* 若該讀值為 3，`a85c` 和 `a85e` 兩個 c.beqz 均不取；`a860` 設 a5=2，`a862` 的 `bgeu a5,a3` 不取；`a866` 設 a5=3、a0=95，`a86c` 的 beq 取至 `a8a0`。`a8a0` 的 JAL 寫 ra、目標 `0x167a6`，**假設呼叫正常返回 `a8a4`**，那裡的 c.j 取至 `a870`。callee 行為未分析，不能保證其返回、無副作用或不改記憶體。
* `a870` 的 AUIPC a5 和 `a874` 的 SB zero,imm(a5) 計算 `0xa870 + 0x20001000 + 0x665 = 0x2000bed5`，若成功執行該 store，寫入值是 0，不依賴呼叫前 a5 或讀值仍為 3。此處假設指令流及記憶體存取正常，且無非同步控制流干擾。

注意 `a85c`、`a85e` 都是檢查同一 a3 的 c.beqz：沿這兩個順序執行、沒有中間干擾時，前者不取後，後者不能取；所以不能把 `a85e -> a870` 當作從 `a850` 順序走到的可行捷徑。其他入口及 `a862 -> a882` 等路徑未展開；這不是所有前驅、最後寫入者或可達性證明。地址為數值計算，不證明物件、實體別名、運行時狀態或上游輸入可實現。

`proof.py` 固定完整連續視窗 `[0xa7d2,0xa882)` 及 `[0xa8a0,0xa8a6)`；對選定 B/CB/JAL/CJ 的 opcode、寄存器與目標、三個 AUIPC/load/store 的字段及地址進行解碼檢查。其他運算的解讀由固定 bytes 支持，並非通用反彙編或 ISA 模擬。視窗外、其他入口、全局指令邊界皆無主張；區間內列出的指令位置是所選解析，並未證明動態執行邊界。測試對每個視窗 bit 做 mutant、對外部 hash 和重要字段做負向測試；關閉 identity 僅供記憶體 mutant 測試。

從 repo root 執行：

```
python -I -S -B experiments/v4160-main-bed5-a874-path/proof.py
python -I -S -B experiments/v4160-main-bed5-a874-path/test_proof.py
python -I -S -B -O experiments/v4160-main-bed5-a874-path/test_proof.py
```

不執行 target、C、ISA simulator、hardware 或 compiler；不使用網路或修改設定。
