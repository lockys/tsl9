# 0x8202 返回後至下一控制轉移邊界

離線檢視原 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`：76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；offset 0 映射 0x8000。以既有 r2 的 RV32 反組譯交叉檢視，`after_8202.py` 是精確指令編碼白名單，不是通用 decoder；預設驗證完整 BIN，`pinned=False` 僅供變造測試。

| PC | bytes | 指令效果 |
|---|---|---|
| ab92 | efd00fe7 | jal ra,0x8202，返回地址 ab96（僅核對，不執行） |
| ab96 | 19c9 | beqz a0,abac |
| ab98 | 13056009 | li a0,150 |
| ab9c | 63669400 | bltu s0,s1,aba8 |
| aba0 | 63f68400 | bgeu s1,s0,abac |
| aba4 | 13057009 | li a0,151 |
| aba8 | efb0f03f | jal ra,0x167a6，呼叫前停止 |
| abac | 97170020 | auipc a5,0x20001 |
| abb0 | 238e8732 | sb s0,828(a5)，地址 0x2000bee8 |
| abb4 | 0545 | li a0,1 |
| abb6/abb8/abba | b240/2244/9244 | lw ra,12(sp); lw s0,8(sp); lw s1,4(sp) |
| abbc/abbe | 4101/8280 | sp += 16；ret 前停止，目標 ra & ~1 |

入口是 **已注入返回至 ab96 後**的完整暫存器與共享 byte map；可任意提供 a0、s0、s1、sp、ra 和 RAM，包括被呼叫者的所有副作用。呼叫者自行建構 JAL link、修改記憶體與寄存器；不假設 ABI 保存、不執行 0x8202、不假設 provider 或此返回實際可達。非零返回且 s0 無號小於／大於 s1，分別以 a0=150／151 停在 aba8 呼叫之前，不更新 ra；相等或返回零則按順序寫 byte、讀取三個 stack word 並在 ret 前停止。a0=150 的相等路徑稍後被覆寫為 1。所有地址按 32 位回繞，store 可與任何保存槽別名；缺少讀取 byte 報錯。輸入不變，trace 和 pcs 按執行順序回報。假設存取成功且無 MMIO、並行或中斷；不推斷下一個呼叫返回後的行為。

`test_after_8202.py` 使用獨立公式 oracle，比對完整狀態、訪問與控制流；涵蓋零／非零返回、無號大小及相等、堆疊槽各 byte 別名、地址回繞、任意返回副作用、上游邊界銜接，以及每個白名單指令每 bit 變造與截斷、全檔身分檢查。有限測試不構成形式證明，也不排除 oracle 與模型共同的人工解讀錯誤。

```text
cd experiments/v4160-call-ab7c-next
python -B test_after_8202.py
python -B -O test_after_8202.py
```
兩次均 4 tests OK；未連接設備、未執行原固件。
