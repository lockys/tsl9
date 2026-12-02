# gp leaf isolated link（未完成）

從 repo 根目錄執行，輸出必須是本目錄下不存在的新目錄：

```
python -B experiments/v4160-gp-leaf-split-link/probe.py --out experiments/v4160-gp-leaf-split-link/run-NEW
```

可用 `--ndk-bin` 選擇 LLVM 工具目錄；需 clang、ld.lld、llvm-readelf、llvm-objdump。讀取原 probe 的 `leaf.c`，將整份來源複製到新 work，編譯 C11/C++17 hidden、`-fno-pic`，各 link 丟棄另一個 leaf section；因此每次 link 只有一個 leaf，但 object 仍包含兩個 leaf，不是拆成兩個 translation units。參考 BIN size/SHA 和 startup gp bytes 有檢查。link 用原址、gp `0x20004000`、witness `0x200040e8` / `0x20004115`，`--relax --relax-gp --emit-relocs`。逐 section 檢查 ELF 可執行映射和完整六 bytes。保存 object/ELF、命令、readelf 與 disassembly。只做離線編譯連結，不執行韌體。

`run-01` 使用 Android clang/LLD 18.0.2，兩語言均為 d190 `1385810e8280`、f992 `03c551118280`，等於原址六 bytes。`ld.lld -r` 直接接受 executable 作為輸入的負例均被拒絕；此測試不等於檢查 objcopy 裁出 section 後再包裝的所有風險。linked ELF 是 ET_EXEC，且 gp-relaxed 機器碼依賴 live gp；`--emit-relocs` 不使它成為可安全任意搬移的 C object。

**未完成：** 未實作拆分 translation unit、搬移/裁剪的精確負例、relocation/flags/visibility/caller 自動驗證，也未建立 aggregate source seam 或執行四-leaf aggregate `--relax-gp` 對 `--no-relax` 的全部 selected section digest 比較。不能用本實驗證明 aggregate 不受影響，亦非正式整合或完整映像。此目錄只保留部分可重播證據。
