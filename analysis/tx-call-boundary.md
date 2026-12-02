# TX 至第一個間接呼叫的離線執行

`scripts/verify-tx-call-boundary.py` 固定兩個既有 280-byte 視窗雜湊及差異集合，依 address-witness listing 的實際編碼從 `0x8a56` 執行到 `0x8a8e` 或 `0x8ab4`，在 `jalr` 執行前停止。兩條可到達路徑分別讀取 `gp+0x96`、或再讀 `gp+0x9a`，並從 `0x4013c` 讀取呼叫目標；不呼叫目標、不推測其 ABI 或效果。未建模的指令或路徑明確拒絕；兩個 handle 均不匹配時則沿已建模的 return 路徑停止。

記憶體為呼叫者提供的最多 4096 個位元組的 address-to-byte 映射，所有讀寫必須完整映射；stack store 真正更新副本，未映射存取、未知編碼、未知路徑及預算耗盡均拒絕。逐指令比較 PC、全部暫存器及累計寫入，並比較邊界記憶體。六個見證覆蓋長度 0、1、1039 與兩個 call site；這只是有限的假設性狀態，地址及內容均為測試資料，不代表實際 RAM 配置、resident binding、ABI 或硬體行為，也不證明完整等價。

執行器保留 PC/bytes 固定 allowlist，部分語義由位元欄位解碼，native layout 仍映射到共同邏輯 PC。C.J、C.BEQZ/BNEZ、C.JR/JALR 的 target／來源暫存器由編碼計算；實際 pinned 路徑使用 C.J 與間接跳躍，並不因此允許其他 PC 或編碼。間接呼叫仍是明確的 opaque 邊界；tail jump 和 return 不執行目標。

仍以邏輯 PC 指派手寫語義的指令（含 native 對應位置）為：`8a56, 8a5e, 8a60–8a68, 8a6e–8a74, 8a7a, 8a7c, 8a82, 8a8a, 8a90, 8a9e, 8aa0, 8aa6, 8aae, 8ab2, 8ab6, 8ab8, 8ac8, 8ad6, 8ade, 8ae0, 8ae4, 8ae8, 8aea, 8af4, 8af8, 8afe, 8b04, 8b08, 8b0a, 8b0e, 8b14, 8b1a–8b24, 8b2e, 8b30, 8b3a, 8b3e, 8b42, 8b4e, 8b5e, 8b60, 8b66`。範圍僅指 allowlist 內的指令位置；call/return 和 native 佈局控制亦仍由 PC 分派。兩版可能共享語義錯誤，trace 相符不證明完整等價。

`execute(..., stub={'target': ..., 'return': ..., 'writes': [...]})` 可選擇在首個間接呼叫套用明確的 opaque 模型：目標必須匹配，writes 為已映射 RAM 的 `(address, size, value)` 清單，並設定 a0。沒有推定 malloc 或真實 ABI；其餘暫存器保持不變是模型假設。返回非 1 時可繼續至下一 indirect call 或 return。返回 1 時，第一 call site 經 `0x8acc` 設 lane 0，第二 call site 設 lane 1，繼續執行封包寫入和複製迴圈，停在 tail indirect jump 前：reference `0x8b50`、native `0x8b6a`。兩版迴圈排列及暫存器中間值不同；測試比較寫入序列、記憶體、call、tail target 及邊界暫存器 x1、x2、x8–x13、x18、x19（不比較其餘邊界暫存器），並獨立檢查封包內容，不聲稱完整 trace 等價。長度 0、1、1039 和兩條 lane 均使用顯式測試 RAM 映射，含 payload、packet、stack 及 slot；缺少映射會拒絕。未知指令仍拒絕，tail 目標並未執行。手編 fixed-byte unit cases 另檢查成功路徑 RV32 MUL 兩種固定編碼的負數及 32-bit wrap 結果，並拒絕各自的單位元 mutation；這只涵蓋該運算的有限案例，非全覆蓋。另有 fixed-byte unit cases 檢查 C.LI 的正負立即數與拒絕非 C.LI／rd=x0 hint，PC allowlist 仍只接受 `0x8acc` 的固定編碼。測試僅比較這些相同指令路徑的完整 trace，不可用 PC trace 比較不同程序的語義等價。這不是實機驗證。

```sh
python scripts/verify-tx-call-boundary.py --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --native artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin
python -m unittest discover -s tests -p test_tx_call_boundary.py
```
