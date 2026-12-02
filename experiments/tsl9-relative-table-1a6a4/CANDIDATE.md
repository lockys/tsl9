# 獨立相對跳轉表診斷 candidate — NOT-FLASH-VALIDATED

`scripts/build-v4160-relative-table-candidate.py` 使用既有 original-TX 診斷 candidate 為基底，C11／C++17 各自原位連結 `table.c` 的五組 ADD32/SUB32，僅以連結結果取代 `0x1a6a4..0x1a6b8` 的 20 bytes；`0x1a6a0..0x1a6a4` 保留基底原資料。既有 candidate 未修改。目標符號為 linker 地址替身，不聲稱已證明執行或 provider。其位置在完整映像中核對；每項分別偏移兩 bytes 的連結 mutation、來源 mutation、缺源編譯及映像 mutation 均須被拒絕。

在 repo 根目錄，提供 LLVM 工具目錄、固定 decoded APP 及專案外不存在的輸出目錄：

```sh
python scripts/build-v4160-relative-table-candidate.py --tool-dir "$LLVM_BIN" --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --out /path/to/new-output
```

完整 76,800-byte 映像與固定 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` 逐 byte 比對；不是完整 source build，仍依賴 opaque 原資料。C/C++、五目標與各種負向控制均通過才輸出最終兩個 candidate。基底建置的中間產物保留於輸出目錄。

原機 resident ROM／ABI、啟動、硬體及刷寫安全均未證明；靜態一致不等於可執行或可刷機。未刷機。
