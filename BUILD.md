# 編譯方式：可讀 C/C++ → RISC-V 物件／BIN

本倉庫的可讀還原（`experiments/v4160-*-readable/*.c`）以 **RISC-V `rv32imac`** 為目標，與原始 `v4.1.60` 韌體映像相同的架構。工具鏈使用 Android NDK 內附的 clang/lld/llvm-objcopy。

## 工具鏈

- clang：`.../Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe`
- 目標三元組：`riscv32-unknown-elf`，`-march=rv32imac`
- 連結器：`lld`（`-fuse-ld=lld`）；flat BIN：`llvm-objcopy -O binary`
- 可用環境變數 `CLANG` 指定路徑。

## 一、逐檔編譯檢查（C/C++ → 物件）

每個還原檔都以 C11 與 C++17 各編一次（`-Wall -Wextra -Werror`）：

```sh
bash experiments/build_readable.sh
# 或既有的檢查器（輸出 JSON）：
python -I experiments/compile_check_readable.py
```

單檔示例：

```sh
CLANG=.../clang.exe
"$CLANG" -std=c11 -x c -ffreestanding -nostdlib -target riscv32-unknown-elf -march=rv32imac \
  -Wall -Wextra -Werror -fdeclspec -Wno-ignored-attributes -Os \
  -c experiments/v4160-12506-service-init-readable/service_init.c -o service_init.o
```

## 二、連結成映像（C/C++ → ELF → flat BIN）

```sh
bash experiments/build_readable.sh --bin experiments/v4160-12506-service-init-readable/service_init.c
# 產出 experiments/build-out/service_init.elf 與 service_init.bin
```

手動步驟：

```sh
"$CLANG" -std=c11 -ffreestanding -nostdlib -target riscv32-unknown-elf -march=rv32imac -Os \
  -c service_init.c -o service_init.o
"$CLANG" -std=c11 -ffreestanding -nostdlib -target riscv32-unknown-elf -march=rv32imac -Os \
  -fuse-ld=lld -Wl,-e,_start service_init.o _stub.o -o fw.elf      # _stub.c 提供 _start
llvm-objcopy -O binary fw.elf fw.bin
```

## 重要說明（還原性質）

這些 C 檔是**逐函式的結構化還原**：被呼叫端（callee）以 `env` 的函式指標表（callback struct）抽象表示，而非直接內嵌整份映像。因此：

- 它們能乾淨地針對 `rv32imac` 編譯與連結（證明語法／型別正確）。
- 但這**不是**原始韌體的位元組級重建；`--bin` 模式用 stub callback 連結，產出的是**示範映像**，用來證明「C/C++ → BIN」這條路徑可行。
- 與原始 BIN 的**行為等價**是由 `rv.py` 直譯器差異測試（每批 `test.py`，對照原始映像執行數萬～數十萬組隨機輸入）建立的，而非由重新編譯建立。

要產出可直接燒錄、位元組等價的韌體，需再補齊整份映像的葉函式與 linker script／啟動碼，將 `env` callback 綁回實際實作；本倉庫聚焦在「可讀、可驗證行為」的還原，不在位元組級重建。
