# TX loop 相鄰前段：原位可讀指令重建

`prefix.c` 重建 `[0x8a82,0x8b0a)` 共 136 bytes，直接接在既有 `experiments/tsl9-tx-loop-inline/` 的 98-byte 區塊之前；兩者是獨立編譯驗證，並未連成完整函式。這段包含兩次間接呼叫、返回路徑、兩個 lane 選擇及 loop 前的 descriptor 準備。`0x8a96` 亦是先前 gate 片段的分支目標。裸函式依賴外部暫存器、堆疊與控制流程，不能呼叫或執行。程式使用可讀指令和 `.insn` 的 ISA 欄位，沒有原始 bytes、填充或 incbin；AUIPC 固定 PC 才有此數值意義。

以本機標示 decoded V4.1.60 映像為參考，固定長度 76800 bytes 與 `[0x8a56,0x8b6e)` SHA-256 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`；這不是整檔或原廠來源／簽章認證。NDK 27.1.12297006 LLVM，RV32IMAC、關閉 relax、鏈結原址 `0x8a82`：C11 和 C++17 各 136/136 bytes 相同，物件無 relocation。驗證器獨立解碼四個直接分支的欄位和目標：`0x8a92 → 0x8acc`、`0x8a9a → 0x8abe`、`0x8aa2 → 0x8abe`、`0x8aba → 0x8ace`；間接呼叫及返回目標由執行時狀態決定，未驗證。

兩種語言分別測 stride 立即數、分支條件及分支目標 mutation；皆令 bytes 不符，目標 mutation 另解碼為 `0x8ace`。截短及視窗單 byte 變造參考均拒絕。編譯結果只存於自動清除的系統暫存目錄，不替換候選或生成完整映像。

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
$ref = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
python experiments/tsl9-tx-prefix-inline/verify.py --tool-dir $llvm --reference $ref
```

局部 byte 相同不證明完整 TX、所有入口、外部連結、ABI 或執行行為；未執行目標、OTA 或刷寫，不是可刷寫證據。
