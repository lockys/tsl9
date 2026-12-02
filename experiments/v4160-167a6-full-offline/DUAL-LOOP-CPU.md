# 0x167a6 後續雙表迴圈：離線指令比對

`dual_loop_cpu.py` 從 `[0x167de,0x16846)` 解碼 RV32 指令；最後 `0x16842` 的 `bne` 回到 `0x167ee`，不成立時到達邊界 `0x16846`，之後是函式 epilogue，不執行。進入時合成設定 `gp` 和 `s1`（完整 event），不宣稱覆蓋前一迴圈或完整函式 ABI。BIN 長度及 SHA-256 由 `first_loop_cpu` 的固定值驗證。

每個 index 1..35 按第一表、第二表順序讀 slot（4 bytes）、low（1 byte）、high（1 byte），共 70 次 slot、140 次 byte 讀取。key 為 `low | ((high & 1) << 8)`，再測已讀 high bit 1。`0x16810` 和 `0x16836` **實際是直接 JAL** 到 `0x1798a`，並非間接 call；各傳 `(a0,a1)=(0,index)` 和 `(1,index)`。目標函式以合成 hook 代替，不執行其內容。

測試將既有 `dual-table-candidate/verify.py` 的 model 事件與 CPU 實際讀取位址、值、位寬、順序和 call 交錯比較；同時檢查 CPU 記錄的 call PC、目標、參數。包含 9-bit key、完整 event 的高位、high 的無關旗標、多次命中、32-bit 位址加法 wrap；read hook 換 slot、修改已讀 high，第一個 call hook 換第二 slot，並合法破壞 t0–t6/a0–a7（保留 return link 和 callee-saved）。未映射讀取、越界 fetch、未知指令、未知 call 和超出 budget 均拒絕。測試包括指令語意 mutation 和無效指令；mutation 若使執行拒絕或 trace 與模型不同即被偵測。

C/C++ bytes 透過既有 `existing_link.probe` 將正式 source 在原位 linked ELF 的 sections 讀出，先驗證 relocation 與完整 178 bytes 等於 BIN，再取此視窗執行。這是非 PT_LOAD 證據 ELF，不是整個原始韌體 ELF、完整程式或硬體執行；`0x1798a` 被 hook，不證明其行為。測試依賴該 helper 所列本機 NDK clang、ld.lld 和 manifest，並非可攜的純 Python 測試。模型與解碼器仍是有限測例的離線證據，不能推論真實中斷、設備或未測環境。

執行（不使用 `-I`，因現有同目錄模組需匯入）：

```text
python -B experiments/v4160-167a6-full-offline/test_dual_loop_cpu.py
python -B -O experiments/v4160-167a6-full-offline/test_dual_loop_cpu.py
```
