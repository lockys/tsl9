# 0x167a6 連續執行：離線受限驗證

`test_full_execution.py` 的有限 RV32I/C 解譯器從 `0x167a6` 連續取指，經過兩個迴圈和 `0x16846` epilogue，在執行 `0x16856` 的 ret 時記錄目標並停止，不跳到目標執行。不是完整 CPU 模擬器、實機測試，也不證明硬體 ABI 或未知 callee 的行為。

## 來源和對照

- 原 BIN 全長及 SHA-256 由 `first.original()` 檢查；測試取 `[0x167a6,0x16858)` 的 178 bytes。
- `existing_link.probe` 依正式 manifest 分別編譯 C/C++、section-link 到原位，檢查來源雜湊、relocation、目標和全部 178 bytes 與 BIN 相同；測試實際取出兩份 linked bytes 執行。連結結果不是可載入韌體。
- 另一條預期路徑依序呼叫既有 first-loop、dual-table 的獨立 `model`，兩者共用同一份合成 RAM；另手寫 frame 保存及還原預期。比較有序全部讀寫與呼叫記錄、最終完整 RAM；兩個模型本身不是獨立硬體 oracle。預期與受測路徑共用 `World` 的 fixture、`read`、`write`、`call` 實作，因此其中錯誤可能同時影響兩邊，是共同失效來源；手寫斷言只補強部分案例。解譯器分支解碼亦使用既有 `decode_control`。

## 邊界及假設

呼叫 `0x155d0` / `0x1798a` 時不執行被呼叫者指令：合成 hook 記錄參數，正常返回 JAL 寫入的連結，保留 sp、gp、s0–s11，並以固定值破壞 t0–t6、a0–a7。這是本測試假設，不宣稱裝置慣例或真實 callee 合約。hook 可寫同一 RAM，並將此寫入納入 trace。第一個迴圈呼叫參數 42 時把 `gp+100` 由 B 改為 C，第二個迴圈確實從 C 讀；第二迴圈的 `(0,1)` call 改 `gp+104`；B 與 C 的資料不同，手寫 trace 斷言緊接著讀取 C 並觸發 `(1,1)` dispatch，而 B 的對應資料不匹配。RAM 是合成 byte 字典，地址運算為 32 位回繞；缺少的讀取報錯，寫入可建立位置。

初始 sp 為 `0x20010000`，每個保存暫存器有不同 sentinel；trace 檢查七次保存與七次還原的地址、寬度及值，並檢查 sp、ra、s0、s1、s2–s5 還原。正常 ret 目標是 `0x12340000`；另一例輸入 ra=`0x12340003`，檢查 ra 原值還原、ret target 清除低位為 `0x12340002`。其餘暫存器不宣稱返回值保證。

key 例子涵蓋 event 5、261、517、`0xffffffff` 與 high 0、1、2、3、`0xfe`、`0xff`，另直接檢查第九位及更高 bit 的代表案例；key 0 的獨立大量命中案例檢查 70 次 dispatch、140 次資料讀取及首尾索引邊界。第一表、兩個 dual slots 與 stack 的位址互不重疊；兩個 dual slots 起始同指 B（table alias），callback 更新 slot 後指 C。所有 word 存取位址在此 fixture 中對齊；未對齊 word、table 與 stack/slot 重疊、自修改程式碼等未驗證，不能推廣至這些情況。解譯器的 byte 組合不代表未對齊硬體行為。

負控制包含缺少 slot byte、instruction budget，以及改 loop limit、第一迴圈參數 offset、第二迴圈指令及 epilogue load 的可解碼編碼；要求 trace 有差異或明確缺記憶體錯誤。這些案例不是所有 opcode 或所有 mutant 的完備證明。

## 重跑

在本目錄執行：

```text
python -m unittest test_full_execution
python -O -m unittest test_full_execution
```

需要 `existing_link.py` 指定的本機 NDK Clang/LLD；使用暫存目錄、不接設備、不寫原 BIN 或正式 source。兩種模式各 4 個測試通過；C/C++ 每次都重新編譯及 section-link。
