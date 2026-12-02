# 90e0 零 payload 後的有限局部模型

原始 BIN 長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`code_from_bin` 固定整檔身份並逐條核對 bytes；執行時再次檢查每個到達指令，包含停止邊界。下表是原 bytes 的 RV32 解碼（離線 r2 對照）；未執行 910e 的間接跳轉。

| PC | bytes | 操作 |
|---|---|---|
| 90e0 | b147 | a5=12 |
| 90e2 | b307f402 | a5=s0*a5 低 32 位 |
| 90e6 | 8545 | a1=1 |
| 90e8 | b3958500 | a1 <<= s0 的低 5 位 |
| 90ec | 2244 | s0=word[sp+8] |
| 90ee | b240 | ra=word[sp+12] |
| 90f0 | c205 | a1 <<=16，截為 32 位 |
| 90f2 | 03c5610a | a0=unsigned byte[gp+166] |
| 90f6 | c181 | a1 無號右移 16 |
| 90f8 | be94 | s1+=a5 |
| 90fa | b7070400 | a5=0x40000 |
| 90fe | 23a20400 | word[s1+4]=0 |
| 9102 | 23a40400 | word[s1+8]=0 |
| 9106 | 03a3c705 | t1=word[0x4005c] |
| 910a | 9244 | s1=word[sp+4] |
| 910c | 4101 | sp+=16 |
| 910e | 0283 | jr t1；在執行前停止 |

`handoff` 接受前綴零分支的寄存器與 RAM，複製二者；測試由掃描模型、前綴手動依次接合，保留其 live registers 與共享 RAM，並非連續 CPU 模擬。掃描沒有提供的寄存器由測試合成。尤其 gp 是合成值；不能推斷設備實際內容或控制流可達性。返回值為邊界 PC、32 寄存器、RAM、局部事件、局部 trace；不執行或驗證 t1 的目標。

RAM 是可映射的 byte 字典，小端且地址模 2^32；每次讀寫先記事件並檢查所有 bytes，寫入整筆原子成功或失敗。缺 byte 或 deny 分別造成 read/write fault，包含當前 PC、寄存器、RAM、事件、含失敗指令的 trace；指令不符在執行前 fault。這是合成 fault 規約，不聲稱硬體對齊、總線部分寫入、權限、中斷或 MMIO 的行為。前一階段事件不傳遞。

測試從初始 fixture 獨立計算前置寫入、首個匹配及零 payload，於 scan 和 prefix 的交接處比較完整 32 registers 與完整 RAM；15 個 slot 均測試。scan 未提供完整寄存器的部分仍是明確注入的合成值，不是觀測。交接函式的 register/RAM 破壞 mutants 以同一完整狀態比較抓出。

尾段獨立順序 oracle 涵蓋成功、真實的合成 stack/slot alias（第一筆 store 覆寫稍後載入的 saved s1）、雙 store 拒絕與第二 store fault，對 fault 比較原因、PC、完整 registers、RAM、事件與 trace。針對原順序注入 store 目的位址交換、fault 後才記事件、第二筆失敗錯誤回滾第一筆等 mutants；另測移位截斷、每 byte 缺失/拒絕、指令逐條變造及 stride、讀取/寫入寬度 mutants。store 交換 mutant 交換兩筆 store 的目的位址，不是修改 BIN 指令的實際執行順序。這些結果不能證明完整韌體或設備執行。

```text
cd experiments/v4160-c35a-offline
python -m unittest -v test_scan_match_zero_tail
python -O -m unittest -v test_scan_match_zero_tail
```
