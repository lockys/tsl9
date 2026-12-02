# 0x1059c offline pure-C leaf probe — mismatch, not integration

選自 formal source `src/native/receive/feature_state_records.c` 的 REGION，非先前 105c4/105d0/105ec；source 完整 SHA-256 `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3`。抽查時拒絕 0x10cf6：它是 0x10ce0 的內部 return block，有 fall-through 和其他分支入口，不能當完整 leaf。候選 0x1059c 的連續完整範圍是 `[0x1059c,0x105c4)`，不是單個 REGION：先前函數於 0x10596 返回，0x10598 的跳轉指向 0x10594；下一個 0x105c4 為另一入口。這些是靜態邊界證據而非對所有間接入口的證明。

參考 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；假設線性載入基址 0x8000。使用 r2 靜態 RV32 反匯編，整段原始 40 bytes：

`8347350085e30357450019eb0357650001eb0357850009e78347a50093b717003e8582808147edbf`

0x1059c 讀 byte +3，非零跳 105c0 置零；否則依序讀 halfword +4、+6、+8，任一非零跳 105bc 返回先前為零的 a5；全部為零才讀 byte +10、seqz 後返回。範圍內所有分支目標均在範圍內，無呼叫、GP、MMIO 常量或 witness；所有路徑返回。caller 線索：0x10938 的 AUIPC/ADDI 將 1059c 放 a0 並於 10940 跳 1083c；1083c 以 a1 作參數並 `jalr a5`。0x10bf8 將 1059c 放 a3，10c08 跳 10bbe 再跳 107c6，107cc 將 a4 移至 a0、107d6 `jalr a3`。這些指令及鄰近 bytes 和 formal source identity 由 verifier pin；並不證明實際可達、所有 caller、函數指標原型或沒有其他入口。caller 本身用到 GP 不代表 leaf 使用 GP。

模型假定 RV32 ILP32、8-bit byte、16-bit `uint16_t`、標準 ABI、合法存活且適當對齊的 `record` 物件及匹配的 effective type / C++ lifetime，offset 3、4、6、8、10 分別正確；實際來源資料型別尚未證實。volatile accesses 按短路順序進行，不保證同步、原子性或 MMIO。無資料競爭。編譯器 attribute 和 C++ `extern "C"` 是放置/ABI 擴充，運算函數體是 ISO C；不是宣稱整個翻譯單元完全 ISO。沒有 target 執行或硬體操作。

## 重播

```
python -B experiments/v4160-next-c-leaf-turn4/verify.py
python -OB experiments/v4160-next-c-leaf-turn4/verify.py
```

均 exit 1 且 global `passed:false`。C11/C++17、兩種表達各在 -Oz 得 38 bytes、-O1 得 50 bytes，對 40-byte BIN 均在 byte offset 1 首次不符；完整 linked section bytes 和每項結果記於 `results.txt` / `results-opt.txt`。不因長度或語意模型而宣稱相等。這不是 formal replacement，無 manifest/source 修改，亦未證明整體 image。

驗證器基於 `v4160-105ec-structure-turn3/verify.py`，使用 pin SHA 的本機 NDK clang/LLD/readelf，RV32IMAC_Zicsr ILP32、原址連結 `--no-relax`，獨立自清理 temporary directory、隔離環境和 timeout。檢查 ELF32 little-endian RISC-V identity、sections/bounds、唯一 section、symbol、map owner、RX segment 映射和重疊、ET_REL relocation 限制、linked relocation 缺席；比對整個 linked section（不把 ET_REL 當成已重定位 bytes）。每個語言/最佳化組合有另行編譯的語意負控制、實際 ELF 修改負控制、截斷 ELF 負控制和正控制。前後重讀工具、reference 與 source；這些 hash 和 parser 並非對抗並行竄改或任意惡意 ELF 的安全保證。Windows timeout 亦不保證終止子孫程序。
