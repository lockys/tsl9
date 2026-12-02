# TX 迴圈／尾段有界行為比較

執行（專案根目錄，Python 3 標準函式庫）：

```sh
python experiments/tsl9-tx-loop-behavior/compare.py
python -m unittest discover -s experiments/tsl9-tx-loop-behavior -p 'test_*.py' -v
```

只讀兩個映像的 `[0x8b0a,0x8b6c)`，長度與 SHA-256 固定於 `compare.py`；參考為本機標示的 V4.1.60 decoded BIN，候選為既存 `NOT-FLASH-VALIDATED-tx-integrated.bin`，並非對任意新建候選的聲明。視窗雜湊驗證模型適用的 bytes，不認證來源；不讀其他映像區段，不燒錄。可另用 `../tsl9-tx-guard-compare/check-loop.py` 和 `check-tail.py` 驗證相對應編碼／分支。原廠逐指令文字見 `../../analysis/v4160-ota-tx-2026-10-22/inspection/tx-llvm-disassembly.txt`，候選編碼差異見前述兩檢查器。

## 指令資料流與控制流

* 共同 `0x8b0a..0x8b10`：`a0 = a1 & 0xffff`；原廠 `bltu a0,s0` 到 `0x8b52`，否則到尾段 `0x8b14`；候選 `bgeu a0,s0` 到尾段 `0x8b2e`，否則進 `0x8b14`。各自回跳 `0x8b0a`（原 `0x8b6a`、候選 `0x8b2c`）。
* 本體原 `0x8b52..0x8b6a`、候選 `0x8b14..0x8b2c`：以**完整** `a1` 加 `s1` 讀 byte，`a5+a1` 為目的基底；遞增 `a1`、加到 `a4`，寫至目的基底+5，再遮罩 checksum 為低 8 bit。兩版地址加法的運算元次序交換。注意比較是低 16 bit，地址卻使用完整索引；不可推論任意索引都會終止。
* 尾段原 `0x8b14..0x8b50`、候選 `0x8b2e..0x8b6a`：在 `a5+s0+5` 寫 checksum；`a5=0x426*a2`，`s0+=6`，`a2<<=2`；依序讀取堆疊 ra/s1/s2/s3，設 `a1=1`，於 `a3+0x426*lane+2/+4` 寫 16-bit 長度及零。原先算 `a5=gp+0x94; a2+=a5`，候選先 `a2+=gp; a2+=0x94`，結果同為模 2³² 的 `gp+0x94+4*lane`；中間 `a5` 不同。恢復 s0，從 `0x40050` 讀取 `t1`，從該 `a2` 地址讀取任務 byte 到 `a0`，sp 加 32，尾跳 `t1`。模型停在跳轉前，不執行該目標。

## code-as-payload 行為反例及替換決策

`python experiments/tsl9-tx-loop-behavior/code_alias.py` 以固定雜湊檢查兩側真實指令視窗，再將各自視窗映射到模型的資料記憶體。正常進入迴圈標頭、`s1=0x8b14`、`s0=1`、`a1=0`、初始 checksum 0：模型讀取原廠 `0xa2`、候選 `0x33`，複製結果和 checksum 分別為 `a2/a2` 與 `33/33`。測試也確認兩側指令視窗遭修改時拒絕。這是**以程式碼可作資料讀取為條件**的反例；未證明完整 TX 呼叫可帶入此地址、實機 Flash 映射可讀或此情況曾發生。模型不是獨立指令模擬器。

候選刻意以 C 主體及 frame postpass 保持指定保存／還原次序（`src/native/tx_candidate/postpass/policy.json`），不等於刻意更改每個差異 byte；原 ROM 保存規則、間接入口與完整 ABI 仍未封閉（`analysis/v4160-tx-register-abi-2026-10-22/README.md`）。因此不能僅將原廠 bytes 貼入候選或只調整分支而宣稱安全 byte-exact 替代；未改寫來源、候選或既有版本。若未來建立替代來源，需同時驗證入口／跨界分支、frame 和 tail ABI、例外與別名假設及完整映像連結，並保留原版本。

## 模型及結果的界線

這是人工依固定指令轉寫的 Python **模型，不是 RISC-V 模擬器**；兩版共用大部分模型，並非兩個獨立實作，因而共同轉寫錯誤可能逃過比較。兩邊用相同初始暫存器、byte-addressed 記憶體，記錄有序的讀／寫地址、寬度、值，並比較結束暫存器、完整模型記憶體、事件及迭代數。所有存取必須預先映射，算術以 RV32 模 2³² 計；假設一般小端記憶體、正常對齊／不觸發例外、無 MMIO 讀寫副作用、無中斷／DMA／其他並行變更。比較不含 PC 及中途暫存器、時序、真實匯流排或 tail callee 效果。

正向測試索引初值 0、長度 0、1、2、255、256、1039、lane 0/1，檢查 checksum、複製、描述符、讀取槽與 stack 等；另外測來源和目的重疊的逐次讀寫（不假設 memcpy）。測試的 packet 與 lane 可任意提供，未證明每組均可由完整前段抵達。負向測試包含修改視窗、截短、缺頁、迴圈預算耗盡以及候選模型 checksum 寫入故障注入（比較必須偵測）；故障注入不是修改實際候選指令。測試並非窮舉，且模型預算只避免非終止，不代表目標硬體限制。

未驗證其他初始狀態、直接中途入口、例外、非同步行為、真實 RAM 所有權、resident ABI、tail 目標、完整 TX 或硬體等價；不可據此宣稱可燒錄或啟動。
