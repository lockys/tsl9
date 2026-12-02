# 0x167a6 返回後的續段

離線讀取 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，offset 0 映射 0x8000；預設驗證長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`decode(..., pinned=False)` 僅跳過全檔身分驗證，仍逐指令驗證位元組白名單；不代表接受其他版本。

| PC | bytes | 解碼效果 |
|---|---|---|
| aba8 | efb0f03f | jal ra, 0x167a6；link abac |
| abac | 97170020 | auipc a5,0x20001 |
| abb0 | 238e8732 | sb s0,828(a5)，寫 0x2000bee8 |
| abb4 | 0545 | li a0,1 |
| abb6/abb8/abba | b240/2244/9244 | lw ra,12(sp); lw s0,8(sp); lw s1,4(sp) |
| abbc/abbe | 4101/8280 | addi sp,16；ret 前停止，目標 ra & ~1 |

這是有限解碼器：從位元欄位解析 JAL、AUIPC、SB 及所需壓縮指令形式，再執行解碼結果；僅允許上述精確編碼，並非完整 RV32/RVC 解碼器。從呼叫前完整暫存器及 byte map 開始，先執行 JAL；callback 在目標入口接收可修改的副本，返回 PC 並可改變所有可寫暫存器與共享 RAM。x0 必須維持零；不假設 ABI、原 sp 或保存槽不變。不模擬 callee；只有 callback 回傳 PC=abac 才執行續段，否則原地回報 nonreturn，沒有執行續段。返回後使用新的 s0 和 sp；store 先於載入，因而可覆寫任一保存槽中的 byte。地址和算術以 32 位回繞，缺少 stack byte 報錯。事件包含呼叫、返回及依序記憶體存取，另返回完整暫存器、記憶體、PC 序列和邊界；callback 內部副作用以其結果狀態表達，不逐項追蹤。假設普通成功記憶體訪問，不模擬未對齊陷阱、MMIO、中斷或並行；不聲稱實機可達或 callee 必定返回。

入口及 callback 後（包括非正常返回）驗證整個 RAM map：key 必須是 0..0xffffffff 的 int，value 必須是 0..255 的 int，兩者均不接受 bool；無效即拒絕，不限於被讀取的地址。

獨立公式 oracle 比對全部輸出；測試返回後任意寄存器/RAM 修改、保存槽每個 byte 與目標地址別名、回繞、非正常返回，以及各指令每一 bit 變造、截斷和全檔身分。另以保存 ra 最低 byte 與 store 地址重疊的奇偶 s0，明確檢查 store、三次 load 的順序、值及最終 target。直接呼叫 parser 測試各支援形式的變動暫存器欄位及立即數邊界，不經 decode 白名單；這只測試有限形式的欄位解析，不驗證所有合法性限制或宣稱為通用解碼器。有限測試並非形式證明。

```text
cd experiments/v4160-call-ab7c-next
python -B test_after_167a6.py
python -B -O test_after_167a6.py
```
