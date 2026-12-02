# TX loop 原位可讀指令重建（離線）

`loop.c` 依已解析 listing 重建 `[0x8b0a,0x8b6c)`，涵蓋原廠 loop 條件、fallthrough tail、copy 本體及後向跳躍，共 98 bytes；這是既有 93-byte 差異中最大 loop/tail 區段，不是完整 TX 函式。區內沒有 byte、word、incbin 或填充；`.insn` 數值為 ISA opcode/funct 欄位。裸函式有外部寄存器及堆疊相依，並含間接跳躍，不可呼叫或執行。

以本機標示的 decoded V4.1.60 映像為參考（長度 76800，固定 `[0x8a56,0x8b6e)` SHA-256 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`；非來源或簽章認證）。Android NDK 27.1.12297006 LLVM，以 `rv32imac_zicsr`、不 relax、固定 PC `0x8b0a` 在 C11 與 C++17 均 98/98 byte 相同。驗證器獨立解碼條件分支 `0x8b10 -> 0x8b52` 及 C.J `0x8b6a -> 0x8b0a`，並確認物件無 relocation；這不證明外部連結或其他入口。

兩語言各自測試立即數、分支條件、前向及後向目標 mutation，均令比對不同；目標 mutation 另獨立解碼為 `0x8b54`、`0x8b0c`。參考截短及視窗單 byte 變造均拒絕。所有編譯輸出在自動清除的系統暫存目錄，未修改候選或生成完整映像。

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
$ref = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
python experiments/tsl9-tx-loop-inline/verify.py --tool-dir $llvm --reference $ref
```

byte 相同不證明整體 ABI、來向、外部依賴、執行行為或硬體安全；未執行目標、OTA 或燒錄，不能用作可刷寫證據。
