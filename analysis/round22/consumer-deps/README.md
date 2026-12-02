# 混合 consumer 的剩餘依賴

此範圍從 B5BA／BC1A 的十四個剩餘直接 helper 出發，補上其直接子孫及實際 schedule／cancel 相關的四個 callback。共 35 個稠密直接 CFG 區間、742 列 fresh 指令；這是 source-bound 靜態證據數量，不是功能數量或實機證明。

完整指令見 [ASM](DISASSEMBLY.asm.txt)，逐區間索引見 [coverage-index.json](coverage-index.json)。每個區間從入口走直接控制流，直接呼叫保留 fallthrough，跳往另一個可被獨立呼叫的入口則記成尾端依賴。沒有宣稱這些是原始 symbol 名稱。全部原 bytes、size、opcode 與固定 canonical 及 fresh r2 核對。

## 與免打擾鏈相接的結果

- B4EE 讀 `2000C22F`，回傳 `(byte & 0x60)==0x40`；B532 讀 `2000C230`，回傳 `(byte & 0x30)==0x20`。B504／B546 各更新 `2000BF00`／`2000BF01`，條件成立時以 `(self,mode0,raw_delay100,opaque0)` 交給 9102。這是共用輸入狀態，沒有由命名推斷實際方向或物理按鍵。
- D3E4 依 BB7E 的回傳與 gp240，更新 gp241 並尾呼 E0AA 的事件 76／77、count1、phase0。EB32 在輸入與其中兩個比較值相等時，透過 8282 admission、比較舊 byte，決定是否更新並呼 1651A。未通過 admission 亦可能更新舊 byte；不是所有欄位改變都會派送動作。
- C684 的共享 counter／回傳欄位、F932／F9AE 與 C646 的子路徑均在本證據中。原 record、live config 與原狀態讀寫保留；不以 helper 名稱將其默認為無副作用。
- EED0 會安排 ED9A；EF12 非零分支以 mode1 安排 ECAC，零分支取消同位址並直接呼 ECAC(0)。這些 callback 本體均補上；mode1 保留排程槽與不同 ROM 路徑，仍不足以證明週期性。
- FD20 依 cfg9 的位元、8282、A8FC、gp288／291／292／296 及 81B0 時值處理共享狀態，並取消 F9D4／FA14。兩個被取消的本地 callback 本體已包含，但「比較／取消該位址」並不證明本次呼叫已執行 callback。
- 17F72→17DFA 與 17D52→17A22 的本地指令鏈已補上。17A22 建構的傳輸 record 有部分尾端欄位在本體內未初始化；沒有把這個靜態發送請求稱為硬體接收、ACK 或實際效果。

829E 依完整 a0 決定十二 bytes 的 cache 讀／寫方向，cache base=`2000C1B4 + 12*a1`，沒有本地 index admission。82C0 的尾呼來自 ROM word `4004C`，不是另一個漏解的本地函式。對實際呼叫參數的證據與完整 CFG 同時保留，沒有新增任意 index 的安全保證。

可由原工作區執行 `audit.py --verify` 重查。此處只分析、解碼檔案；沒有原韌體執行／模擬、網路、BLE／CAN、硬體操作或可執行控制實作。已存在的跨範圍完整區間仍需在主報告做依賴整合，不能單靠其 bytes 已存在就宣稱功能閉合。
