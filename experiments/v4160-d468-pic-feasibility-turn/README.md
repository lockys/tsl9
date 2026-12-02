# 0xd468 PIC 可行性：隔離 witness，不是正式 provenance

僅離線編譯、連結和檢查；不執行目標、模擬器或硬體。此實驗沿用 `../v4160-next-pure-c-turn2/` 的固定 reference、目標及其 ELF parser/映射負例，未執行或 import 舊 helper，也未修改 `src` 或舊 runs。參考 `../v4160-a968-extern-witness/` 的 extern/絕對 linker witness 策略；此處獨立 linker script 把 `live_halfword` 設為 0x2000bf60，**這是診斷假設，並非正式純 C 物件來源、所有權或 provenance 證明**。C 函式只讀 extern volatile unsigned short；section、可見性、noinline 與 C++ linkage 是實作擴充。

## 重播與結果

```
python -B experiments/v4160-d468-pic-feasibility-turn/verify.py
python -OB experiments/v4160-d468-pic-feasibility-turn/verify.py
```

本機 NDK clang/LLD 18.0.2：兩命令均 exit 1，`local_matches: [true,true,true,true]`，`leaf_checks_passed: true`，整體 `passed: false`。C11/C++17 各用 `-fpic` 隱藏 extern，分別以 LLD `--no-relax` 和 `--relax --relax-gp` 原址連結；四個完整 section 都是 10 bytes，與固定 BIN `[0xd468,0xd472)` 一致：`17f5ff1f035585af8280`。前一實驗絕對位址候選是 `37c50020035505f68280`，不同。每種組合以 0x2000bf62 真實重連作負例，得到 `17f5ff1f0355a5af8280`，被 bytes guard 拒絕；亦核對 ELF 絕對符號值；reference 和每個連結結果都必須嚴格符合 AUIPC a0、LHU a0,(a0)、compressed ret，並以有號立即數解出預期地址。

驗證器檢查固定 BIN 長度及 SHA-256、候選 SHA-256、實際 ET_REL/ET_EXEC ELF32 RISC-V flags、section 和 RX PT_LOAD 的位址、對齊、邊界及重疊、mapping 和 function symbols、物件 undefined witness 與實際 ELF32 RELA 的完整 relocation 序列及其 symbol/section/strtab，linked ELF 不允許 relocation section。以真實物件突變 relocation 類型、offset、addend、額外項目及 section 和 local symbol，並突變 reference 指令；另以真實 ELF 副本測試 mapping symbol 的邊界、類型及字串表突變；不是通用對抗性 ELF 驗證器。工具固定路徑、執行前後 hash 比對並印出 hash（非信任來源認證），最小環境、timeout、獨立暫存目錄自動清理；假設無並行惡意修改。Windows timeout 不保證殺掉子程序。

## 限制

線性 BIN base 0x8000、函式邊界與 0x2000bf60 的可讀性均為假設。需目標地址 2-byte 對齊、存在有效且型別/alias 相容的 unsigned short 物件及正確 volatile 存取語義；連結器絕對符號本身不建立 C 物件。ABI 假設 RV32IMAC/Zicsr、ILP32 soft-float，呼叫者和執行環境符合 ABI；GP 是否正確初始化及 relaxation 的全程環境沒有證明，所觀察的匹配指令序列不使用 GP。無完整映像、呼叫者、RAM 所有權、硬體或動態等價證明。
