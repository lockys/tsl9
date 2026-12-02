# 0x145a0：未完成的靜態調查

**未實作 C model；未完成逐指令手工編碼欄位確證。** 本資料只是可重播的局部 survey，不是功能或 CFG 完整證明，也不是獨立 ISA oracle。不可把下面的反組譯結果當成已完成的手工確認。沒有執行或模擬目標 ISA／硬體。

## 可重播固定證據

執行 `python -B experiments/v4160-opaque-145a0-c-model/survey.py`，或加 `-O`。腳本驗證真 BIN 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`、70 個原始 bytes，並對照既有來源 `src/native/receive/ota_dispatch_145a0.inc` 的 raw SHA-256 `fcb305974375114c1a45a3ac1264427e342ef061080e5f6e2266856934b8984c`。失敗印 `passed: false`、退出 1；不依賴 Python assert。目標位址映射基址為 0x8000，因此請求 `[145a0,145e2)` 對應檔案 `[c5a0,c5e2)`，66 bytes；另固定後續 4 bytes 以調查邊界。腳本僅利用 little-endian 半字的 RISC-V 長度編碼列舉位置，並非語義解碼。

可用靜態交叉檢視：`C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 27 @ 0x145a0" firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`。反組譯輸出提示兩次 word store 在 `145c2`（sp+52）和 `145e0`（sp+56）；`145e2` 為 `jal ra,0x82a8`，在請求半開範圍之外。既有實驗 `experiments/tsl9-ota-dispatch17-source/README.md` 是較長的 `[145a0,145e6)` 70 bytes，包含該 call，兩者不可混淆。靜態連續解碼起點是分析假設，非已證明的唯一入口；依賴既有 dispatcher frame，未檢查所有外部入口，不聲稱 CFG complete。

## 未完成與下一步

需逐條從原始 encoding 手工驗算 rd/rs1/rs2、立即數、壓縮指令格式和 store bytes/endianness；確認入口及 alias、非 MMIO、無 fault 等約束，再設計輸出全部暫存器與記憶體 stores 的純 unsigned C11/C++17 模型和兩個獨立 dataflow oracle。尚無編譯 host 測試、mutants、優化模式 C 測試或模型正確性結論；不要將本 survey 的通過誤認為那些驗證已完成。
