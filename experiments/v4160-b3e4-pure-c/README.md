# V4.1.60 `0xb3e4` 純 C leaf 原位驗證

依 `src/native/receive/state_leaf_reads.c` 既有靜態指令紀錄，`[0xb3e4,0xb3ee)` 為 `auipc a0,0x20001; lbu a0,-1264(a0); ret`：位址 `0xb3e4 + 0x20001000 - 1264 = 0x2000bef4`，讀取一個 unsigned byte，零擴展返回，無巢狀呼叫。`leaf.c` 以 extern hidden volatile `uint8_t` 表達該讀取，並返回 `uint32_t`；不包含 asm 或機器碼。witness 是連結時指定的位址，不是對其實際用途、生命周期或硬體屬性的證明。

## 重現與依賴

```
python -B experiments/v4160-b3e4-pure-c/verify.py
python -OB experiments/v4160-b3e4-pure-c/verify.py
```

需要 Python 3、Android NDK 27.1.12297006 的 clang/LLD 18.0.2（預設路徑見 verifier，可用 `--ndk-bin` 指定），以及 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`。參考全檔 SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；hash pin 識別檔案，不認證其來源。假定 BIN 線性映像基址 `0x8000`，故比較檔案偏移 `[0x33e4,0x33ee)`。

腳本在暫存目錄分別以 C11 和 C++17 真實編譯：`--target=riscv32-unknown-elf -march=rv32imac_zicsr -mabi=ilp32 -mno-relax -fpic -ffreestanding -fno-stack-protector -Oz`，以 LLD `--no-relax` 將 `.text` 放在 `0xb3e4`，將 `state_byte` 定義為絕對位址 `0x2000bef4`。兩者連結後皆為 `17150020034505b18280`，10/10 bytes 與 pin BIN 相同；僅將此 section 覆蓋原始副本後，整份 76,800 bytes 保持相同。其餘映像來自原檔，並非從 C 重建。

## ELF、重定位與 PIC 範圍

驗證器檢查 ELF32 little-endian RISC-V executable、起始位址恰為 `0xb3e4` 的唯一 section（該 section 必須為可執行 PROGBITS；不檢查其他 section 是否與其位址範圍重疊）、檔案範圍及可執行 PT_LOAD 對應，並比較整個 section，而非只比較前 10 bytes。C11 物件可用 NDK `llvm-readelf -r leaf.o` 觀察 `.rela.text` 中的 `R_RISCV_PCREL_HI20 state_byte` 與 `R_RISCV_PCREL_LO12_I .Lpcrel_hi0`；linker 解決這對 PC-relative relocation。hidden 令此 PIC 編譯使用直接尋址而非可搶佔符號的 GOT；不代表原固件的符號可見性已知。這是固定程式位置與 witness 的連結結果，不證明單獨搬動 code 或 witness 後仍相同，也不證明整個系統具備 PIC。

## 負例及不可檢測範圍

`leaf.c` 的 C11 `_Generic(&state_byte, volatile uint8_t *: 1, default: 0)` 靜態斷言檢查物件指標的完整型別，避免 lvalue conversion 丟失頂層 volatile；C++17 使用 Clang `__is_same` 與 `decltype(&state_byte)`。腳本對兩語言實際移除宣告中的 volatile 並要求編譯因該斷言失敗。另以獨立 C caller 物件連結 C++ 編譯的 leaf；將 `extern "C"` 改為 `extern "C++"` 的負例必須因未定義 `leaf` 而連結失敗。這些檢查驗證宣告型別及連結，並不由相同機器碼推論 volatile 語義。

兩語言分別實際重編譯 `return state_byte + 1`（12 bytes）及連結錯誤 witness `0x2000bef5`，均被完整比較拒絕。腳本亦測試截斷 BIN（由 hash 首先拒絕）、截斷比較資料及 ELF、修改 BIN 或參考視窗、錯誤 section 位址、非可執行 section/segment、section 越界。兩種 Python 模式均通過。

ELF 檢查不是完整 ELF 驗證：不檢查 entry、所有 flags、符號、所有重定位或其他 section／段的語義；未 pin 工具版本，也不驗證 linker 的所有行為。固定 hash 下截斷 BIN 會先觸發 hash mismatch，不能單獨證明長度檢查路徑。相同 bytes 無法檢測執行時記憶體內容、呼叫者、loader、硬體、競態或 witness 所指物件真實性；也無法證明其他編譯器與配置的結果。未執行固件、模擬器或硬體。
