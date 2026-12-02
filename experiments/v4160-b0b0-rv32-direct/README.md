# V4.1.60 `0xb0b0` RV32 離線直接檢查

`verify.py` 只讀取既有 ELF、固定原始 BIN，以及 `experiments/v4160-b0b0-return-value-candidate/leaf.c` 和 `leaf.h`；不編譯、不執行 ELF、不模擬、不連網、不寫入映像。兩個來源檔以原始 bytes 的 SHA-256 分別固定為 `125459d53d0c9a111b2f28d7b5949b9945b64de777fc13403b5fb2849dadee56` 和 `4c16e55b67d349cd1fbc04aaeeb01d299239cf934eb4f53ecdd1cdd90daf4e77`，BIN 也以 SHA-256 固定。缺檔、來源變動、格式錯誤、候選 bytes 不符均失敗。CLI 必須提供 `--elf PATH`；不相等亦以非零狀態回報，絕不宣稱 target bytes 相符。

```text
python -B experiments/v4160-b0b0-rv32-direct/verify.py --elf path/to/existing.elf
python -B experiments/v4160-b0b0-rv32-direct/test_verify.py
python -B -O experiments/v4160-b0b0-rv32-direct/test_verify.py
```

ELF 檢查 ELF32 little-endian RISC-V ET_EXEC、RVC flag、entry、section 名稱表及邊界、唯一 10-byte `.text` 的位址和 flags，以及唯一覆蓋 `.text` 的可執行 PT_LOAD 檔案與虛擬位址對映；拒絕其他重疊 PT_LOAD。靜態解碼樣本：

* BIN 原址 `97170020a38da7e28280`：AUIPC **a5**（x15），SB **a0**（x10），offset -453，c.ret。
* 已提供的新 ELF bytes `b7c50020a385a5ee8280`：LUI **a1**（x11），SB **a0**（x10），offset -277，c.ret。

兩者計算的 byte store 有效位址皆為 `0x2000beeb`，但 bytes 不同。這是原址 BIN 的局部樣本及靜態計算，並未證明 ABI、位址可寫性、硬體效果或執行結果；不能依此 patch 映像。來源 pin 僅識別候選檔，並非 C 來源產生該 binary 的證據。已編譯背景不代表本檢查曾執行該 ELF。合成 ELF 測試不包含 target 執行。
