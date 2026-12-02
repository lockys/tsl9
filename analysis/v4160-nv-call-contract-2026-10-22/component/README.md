# 修正呼叫宣告後的真實 C/C++ 元件

[English](readme.en.md) | [繁體中文](readme.zh-TW.md)

實際讀取新 call-contract profile 的 C11／C++17 物件，再以固定版本 ld.lld 真正連結八個 C 定義。新 profile 補上 quarter 對 unlock／erase 呼叫缺少的 A1 clobber；完整演算法、指令、函式尺寸與十筆 relocation 仍與前一輪相同。此處保留兩個未使用的真實函式，沒有 GC、relaxation、stub、opcode carrier 或虛構 ABS provider。

輸出為394-byte code 的 ET_EXEC、八個 global FUNC，五個 JAL 與五個 CALL_PLT 全部解析至真實 C 定義。UND／剩餘 RELA／ABS providers 為零。唯一 RX LOAD 精確涵蓋 `.text`，另有非 LOAD 的 RISC-V attributes metadata。C／C++ code SHA256 都是 `bc6c4438642ee15072836bb30b7e97fdff168b1c49bda5fe9ce9fdde58283aca`。

除了 builder 自己的讀回，本輪沿用已封存、不同實作的 ELF reader 與前輪獨立審查 core，對實際新物件和 ELF 重新檢查函式界線、十個 call targets、260個 immediate bits、其餘 bytes 保持與七個真實 ELF 反例。這是重用既有獨立檢查程式，並不宣稱本輪新增另一名獨立元件審查者。

**沒有產生韌體 BIN。** VMA0及entry offset322只表示離線元件布局；不證明原機 memory ownership 或可用 Flash。補完 compiler 呼叫宣告不會消除 write frame、timer 出口暫存器、故障／IRQ與完整原 ABI 的差異，也不證明實體 BOOT／ROM／BLE OTA。未執行 native／MMIO／CPU／ISA／ESIL／硬體。

```sh
python -B check.py --project-root /absolute/project/root
python -B probe.py --project-root ROOT --native-folder NEW_NATIVE --tool-dir LLVM --build-root NEW_CASE_BUILD
python -B check.py --project-root ROOT --component-receipt EXISTING_BUILD/verification.json
```

default只檢查封存 metadata；實際連結必須選新的本 case build 目錄。明示 receipt 只讀回既有實檔，不重新連結或產生 BIN。
