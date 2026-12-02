# TX 迴圈與尾段：固定指令資料流檢查

本機標示的 decoded 參考與既存 TX 候選各 76800 bytes；固定 `[0x8b0a,0x8b6e)`，基底 `0x8000`，SHA-256 分別為 `e7ce7ec25e09617c75cedd34e4372e5cd743b81b20e3ab96489e457d6ec27cdc`、`e4c1ddceefb7d91b74b10910a55a484a2e488e79d5660303889d35527186c7f1`。這是局部視窗而非整檔雜湊或來源認證；它涵蓋 87 個差異 byte 所在迴圈和尾段，以及 `0x8b6c` 的獨立 return。下表位置為參考／候選。

| 作用 | 指令位置及資料流 |
|---|---|
| 條件及配置 | `0x8b10`：參考 `bltu a0,s0,0x8b52` 進本體，候選 `bgeu a0,s0,0x8b2e` 進尾段；兩者分支方向與本體位置不同。回邊 `0x8b6a/0x8b2c` 到 `0x8b0a`。 |
| 複製與累加 | `0x8b56/0x8b18` 從 `s1+a1` 讀 unsigned byte；`0x8b62/0x8b24` 寫至 `a5+a1+5`，累加器 `a4` 截至低 8 位。地址 ADD `0x8b5a/0x8b1c` 來源交換。|
| checksum 與描述符 | `0x8b16/0x8b30` 寫 byte 至 `a5+s0+5`；`0x8b32/0x8b4c` 寫半字 `s0+6` 至 `a3+0x426*a2+2`，緊接著 `0x8b36/0x8b50` 寫零半字至 `+4`。運算按 RV32 截斷；半字只寫低 16 位。 |
| 參數及間接轉移 | 參考 `0x8b3a/0x8b3e` 算 `a2=4*a2+(gp+0x94)`；候選 `0x8b54/0x8b56` 算 `(4*a2+gp)+0x94`。模 2³² 結果相同，但中間暫存器值不同。`0x8b46/0x8b60` 從 `0x40050` 讀 word 至 `t1`，`0x8b4a/0x8b64` 從該 `a2` 讀 unsigned byte 至 `a0`；恢復 stack 後 `0x8b50/0x8b6a` 為 `jr t1`。`0x8b6c` 是另一條 `ret`，不是該 tail jump 的 fall-through。 |

尾段順序仍有意義：先 checksum store、再恢復 `ra/s1/s2/s3`、再兩個 descriptor 半字 store、再恢復 `s0`、讀 `0x40050`、讀參數 byte、調整 `sp`、間接跳轉。重定位不是可忽略的相同位址 bytes；亦不代表可對任意內部入口或非同步觀察者等價。

## 靜態前提與界限

以上對應要求正常從 `0x8b0a` 進入，兩側相關寄存器、記憶體初值和 RV32IMC 指令語義對應；`a1` 截低 16 位只用於比較，複製地址使用完整 `a1`。未證明迴圈終止、地址有效、半字對齊、來源與目的不重疊、stack 或 descriptor 所有權、`0x40050` 為普通記憶體、間接目標有效，亦未排除中斷、MMIO、副作用、別名或並行修改。特別是恢復暫存器與 store 的順序需保留；算術交換律不能排除例外或外部觀測。此檢查是固定 bytes 與部分 load/store 的欄位解碼，不是獨立模擬器或全路徑形式證明；完整 compressed 指令的解釋仍依賴靜態人工分析。先前局部模型與其限制見 `experiments/tsl9-tx-loop-behavior/`。

## 重現

```sh
python scripts/verify-tx-tail-dataflow.py --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --candidate artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin
python -m unittest discover -s tests -p test_tx_tail_dataflow.py -v
```

腳本固定完整視窗指令 bytes，並解碼兩側 7 個 32-bit load/store 的操作、寬度欄位、基址、來源／目的及 signed offset；逐指令次序由固定序列保障。測試對兩側分支、複製、checksum、描述符、指標載入、間接跳轉、地址計算、stack 恢復各做一個 bit 突變，及截短、影像長度、視窗雜湊變造；更新雜湊後仍拒絕改動指令。不是所有突變或所有狀態的窮舉。

未執行目標、OTA 或燒錄；不主張整體硬體等價、可開機或可刷寫。
