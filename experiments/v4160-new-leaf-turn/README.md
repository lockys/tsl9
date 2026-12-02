# V4.1.60 0x105c4 standalone leaf：離線純 C 比對

目標為 `src/native/receive/feature_state_records.c` 的 `tsl9_feature_state_records_provider_105c4`，該來源以暫存器綁定 C／inline asm 表示 `[0x105c4,0x105d0)`；不是後續共用 return block。候選以 `unsigned leaf(const volatile unsigned char *p)` 讀取 `p[3]` 並判斷是否為 4，沒有 asm、絕對地址、外部 witness、GP 或指定 MMIO。這是根據指令推定的局部 ABI：a0 為可讀取至少四 bytes 的有效指標；呼叫者、指標實際來源、映射屬性與物理用途並未由本實驗證明，也不保證所有 target 地址的 C 語意。volatile 只描述本候選的存取，不證明裝置行為。

## 重播

在 repo 根目錄執行：

```
python -B experiments/v4160-new-leaf-turn/verify.py
python -OB experiments/v4160-new-leaf-turn/verify.py
```

使用 pinned BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，假設線性 base `0x8000`。使用 Android NDK 27.1.12297006 LLVM clang/LLD 18.0.2；工具路徑列於腳本。C11 與 C++17、`rv32imac_zicsr`、ILP32、`-Oz`、`--no-relax`；唯一新暫存目錄在本實驗內建立並清理。來源快照供所有編譯使用。只讀 BIN，不執行或模擬 target、硬體。

## 結果與驗證界線

兩種語言 object 和原位 linked `.leaf` 的完整 12 bytes 均為 `034535007115133515008280`，與 BIN 完全相等：`lbu a0,3(a0); addi a0,a0,-4; seqz a0,a0; ret`。檢查 object 與 linked ELF32 little-endian RISC-V 類型及 RVC/soft-float flags、section flags/地址/檔案範圍、GLOBAL FUNC symbol 的大小及 section、兩者均無 relocation section、link map 的 output/input/symbol，並驗證唯一 RX PT_LOAD 中檔案、VMA 與物理位置映射一致，以及所有其他 PT_LOAD 在虛擬地址、物理地址和檔案範圍均不重疊 leaf。ET_REL 須無 program headers；ET_EXEC 檢查整個 program header table 與每個 header 的檔案範圍。非 PT_LOAD 不視為載入映射，並未宣稱排除其與 leaf 的重疊。比較整個 section 而非前綴。

C11/C++17 均實際重編譯並連結 `p[3] == 5` 真 ELF 負例，完整 bytes `034535006d15133515008280`，須被拒絕；另測試截斷 ELF、改動 section bytes、錯誤 section 地址、ELF flags、ET_REL 非零 program header 數量、非 PT_LOAD 檔案範圍越界、非 executable／RWX segment、重複與重疊 load，且要求指定錯誤。檢查不使用 Python `assert`。局部檢查通過時印出 `leaf_checks_passed:true`，但全局仍為 `passed:false` 並 exit 1；錯誤時明確印出 `leaf_checks_passed:false`，亦 exit 1。這些不是通用對抗性 ELF parser 或獨立 provenance 認證；本機 Python、檔案系統與工具鏈為信任依賴，假設操作期間未遭並行更改。objdump 輸出只供觀察、未自動解析；上面的指令解讀是人工解讀，並非自動驗證。子程序使用固定工具路徑、最小環境、獨立暫存 cwd 和 30 秒 timeout；工具在操作前後雜湊，但不驗證其可信來源，Windows timeout 不保證清理所有子孫程序。BIN hash 僅釘選身分，非原廠來源認證。無正式來源修改、整合、完整韌體或 live ABI 證明；byte match 不放寬現有 guard 或建立新的信任鏈。
