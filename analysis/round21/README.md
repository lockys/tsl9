# 第二十一輪：免打擾下游反組譯

本輪補上免打擾的模式分流、待處理狀態消費、回呼派送、回報與共用狀態。新增證據已逐列對照原 BIN；完整功能的依賴審查仍有未閉合項目，目標維持進行中。這次沒有增加可執行的車輛控制程式，C/C++ 重建維持 R19。

固定目標為原 Runtime BIN：76,800 bytes，base `0x8000`，SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。全程本機靜態解碼，沒有執行／模擬原韌體、使用後端 API、操作 BLE／CAN、燒錄或傳送私有材料。

## 已接上的功能鏈

|層次|目前可確認的靜態結果|證據|
|---|---|---|
|App 入口及核心|R20 已將 A1 與 `17048`、enable byte、`16F4A/170E2/17176` 接上。本輪沿用固定 R20 證據，沒有重新計算成新成果|[來源凍結清單](source-freeze.json)|
|模式與生產者|`A212` 分流至 mode1 的 `A128`，或非 mode1 的 `10692`；`B574/B57E` 與原狀態讀寫、欄位寬度及回呼引數已保留|[Producer 報告](producers/README.md)、[ASM](producers/DISASSEMBLY.asm.txt)|
|模式 1 消費者|完整補齊 `B5BA..BB72` 與 `BC1A..C1F6`；可連結 BF0C 的處理、清除，以及 `C154→A128(0)` 的後續，清一個待處理 byte 並非整條狀態已結束|[Consumer 報告](consumers/README.md)、[呼叫帳](consumers/call-ledger.json)|
|其他模式|模式 2～5 的 BFB4 消費路徑與模式 5 額外 latch 均有 fresh bytes；模式 6 的 RX liveness 與 `104AE` 回呼分開記錄|[模式證據](consumers/evidence-modes.json)、[Producer 覆蓋](producers/coverage-index.json)|
|共用排程器|`9058` 註冊 `8FF8`；`8FF8` 依事件位選 RAM slot，mode=0 先清 callback／argument 再呼叫。保留 slot 與 ROM+556 路徑本身不足以證明週期性|[排程器報告](scheduler/README.md)、[ASM](scheduler/DISASSEMBLY.asm.txt)|
|狀態與設定|精確 gp operand census、有限直線位址 store locator、BSS 初始化、設定保存／預設與自動 enable／disable 都有各自範圍；不是完整 alias 或實際 RAM 證明|[狀態報告](state-audit/README.md)、[證據](state-audit/evidence.json)|
|App 回報與回饋|`13B5C→13160→8CFA` 的回報可追到註冊的 `87C4` task；回饋配置與 IRQ／已知 completion callback 亦補上。最終 ROM、radio、硬體輸出與 App 收到資料仍未觀察|[狀態與回呼 ASM](state-audit/DISASSEMBLY.asm.txt)|
|傳輸|queue／filter reset、native CAN 與 SPI 的本地指令鏈重新核對；送出請求或寫入 MMIO 不證明車端接受、CAN ACK 或物理效果|[傳輸證據](consumers/evidence-transport.json)、[補齊的 wrapper](consumers/evidence-transport_closure.json)|

## 修正舊分析

- 舊 R6 的 BC1A span 在 `C1B2` 截斷，漏了 `C1B4/C1C6/C1D4/C1E4` 等表分支。本輪依三張 relative32 表補到 `C1F6 exclusive`。原歷史檔案保留不變。
- R6 AP 摘要漏列 mode5 對 BFB4 的讀取；R7 已有正確描述。本輪以 `108AA` 的位址式與完整 body 再確認。
- `0xBFB2` 是程式位址；此處真正的 pending RAM 是 `0x2000BF0C`，兩者不能混用。
- `1291C` 是 mode/filter reset；清 queue slot ID 的實際指令在 `12A68`，不能把 reset 名稱當作 queue 已清空。
- 線性 canonical 在 `8516` 的 illegal record 跨過合法 entry `8518`。本輪明列唯一例外 `8518:3d43`，以 fresh r2、舊 R15 獨立 fresh bytes 及 RV32C C.LI 編碼交叉核對，沒有修改 canonical。

## 完成狀態與驗證限制

[逐項目標審查](goal-audit.json) 保留原先六項要求與剩餘工作。[呼叫前沿清單](call-frontier.json) 由實際指令、函式包絡和原始跳躍表生成；它也包含混合 dispatcher 的其他功能。指令範圍已存在不代表語意依賴已閉合，動態回呼更不能只靠覆蓋率判定。

剩餘重點是共享事件／觀察副作用對免打擾狀態的影響、混合函式內真正相關的分支，以及有限 alias 搜尋之外的狀態寫入。ROM 實作、現場 RAM、實際時序與實體效果則明列為目前材料無法確認的部分。尚未宣稱完整還原原始碼、硬體 BOM 或免打擾 C/C++ 實作。

[獨立整合驗證](verification.json) 核對原始 bytes、canonical、重疊指令與從機器碼獨立解出的立即跳躍目標，再執行四個唯讀子審查。[交付凍結清單](delivery-audit.json) 保存本輪檔案身份。R20 的 34 個檔案、重建程式 87 個來源輸入與既有 109 個程式交付項目保持原身份。C/C++ 無變動，本輪未重跑 host 行為測試；靜態審查不能替代實機測試。

本目錄是分析證據副本。重新查核需要原工作區的 canonical、原 BIN 與既有輪次證據；沒有將 APK、私有 API 回覆或裝置識別資料再複製進來。在原分析工作區執行：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B 'apk-analysis/tsl9-function-hardware/twenty-first-round/verify.py' --children --manifest
```

`verification.json` 的通過表示所列靜態證據一致；目標是否完成仍以 `goal-audit.json` 逐項判斷。
