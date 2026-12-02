# V4.1.60 B3EE / B3F8：純 C leaf 的靜態原位比較

依 `src/native/receive/state_leaf_reads.c` 與固定 BIN 各自解碼：

| 範圍 | 原始指令 | 計算（AUIPC 使用該指令自身 PC） | 結果 |
|---|---|---|---|
| `0xb3ee..0xb3f8` | `auipc a0,0x20001; lhu a0,-1268(a0); ret` | `0xb3ee + 0x20001000 - 1268` | `0x2000befa` |
| `0xb3f8..0xb402` | `auipc a0,0x20001; lhu a0,-1280(a0); ret` | `0xb3f8 + 0x20001000 - 1280` | `0x2000bef8` |

兩者地址皆可被 2 整除；`lhu` 為 16-bit 無號讀取、零擴展至 RV32 的 a0，接著返回。`leaf.c` 為普通 C/C++ 表達式，分別讀取 hidden `extern volatile uint16_t` witness 並回傳 `uint32_t`，不含 asm 或指令 bytes。hidden 是促使 PIC 直接尋址的實驗連結條件，不是原始符號可見性的證據。

## 重現

```
python -B experiments/v4160-b3ee-b3f8-pure-c/verify.py
python -OB experiments/v4160-b3ee-b3f8-pure-c/verify.py
python -B experiments/v4160-b3ee-b3f8-pure-c/test_verify.py
```

支援並實測 Windows Android NDK 27.1.12297006 LLVM；亦可 `--ndk-bin` 指定工具目錄，但負例嚴格依此版本的 clang/LLD 診斷格式與 return code 驗證，其他工具鏈若格式不同會拒絕，未保證相容；使用 clang C11/C++17、`--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mno-relax -fpic -ffreestanding -fno-stack-protector -ffunction-sections -Oz`，以 LLD `--no-relax` 固定兩函式及各自 witness 的地址。編譯與連結檔僅在自動清理的系統暫存目錄。C++ 使用 `extern "C"`，linker assert 要求兩個未修飾函式名及地址；移除 ABI 聲明的 C++ 負例也實際連結失敗。

參考 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，線性基址 `0x8000`。每個 leaf 獨立解碼 opcode、立即數、計算位址、檢查對齊；驗證 ELF32 little-endian RISC-V、兩個可執行 section 長度及原位，以及對應可執行 PT_LOAD 映射。兩種語言均各自 10/10 bytes 相等；將兩段覆蓋到原 BIN 副本後完整 76800 bytes 相等。hash 固定身分而非認證來源。

負例逐一將 witness 加 2，皆因指定 leaf bytes 不同拒絕；逐一將回傳值加 1 可能使程式碼變長而與鄰近 section 重疊：此工具設定下 B3EE 與下一 section 重疊被 linker 拒絕，B3F8 因 section 長度變成 12 拒絕。正例不受此負例變更影響。逐一移除 volatile，C 的 `__builtin_types_compatible_p` 與 C++ 的 `__is_same` 對指標型別的 compile-time assertion 都實際編譯失敗；截短 ELF 亦拒絕。診斷檢查限定目標 leaf 與錯誤種類，逐行只接受已知 stderr 格式（成功連結僅允許已知缺少入口點警告），未知內容一律拒絕；unit test 也模擬 LLVM ERROR、其他格式的錯誤、其他 leaf 及混合錯誤不得被吞。兩種 Python 模式實測通過。

## 限制

這是靜態、指定工具和連結設定下的相等性，不是全韌體從 C 重建：其他 bytes 直接沿用原檔。ELF 檢查不是完整格式驗證；工具版本未由腳本強制鎖定。地址模型假設可對齊讀取 16-bit、volatile 存取對應原始 load；實際硬體記憶體性質、讀取副作用、呼叫者與並行狀態均未證明。沒有執行韌體、模擬器或硬體，也沒有提交或推送。
