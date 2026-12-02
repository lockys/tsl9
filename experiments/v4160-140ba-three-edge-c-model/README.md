# 0x140ba 三出口模型（未完成驗證）

**passed: false**。這是有限度靜態模型，不是已驗證 ISA 語義或可替換的韌體函式。沒有執行 target、硬體或 host executable，未改 `src` 或既有實驗。

## 輸入與假設

`check.py` 固定 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長 76800 bytes、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，base 0x8000；逐字節核對 `[0x140ba,0x140dc)` 並核對前後快照。

假設入口正好 0x140ba；兩處是可讀、穩定、普通 little-endian RAM，讀取成功，排除 fault、MMIO、副作用、並行更動及不明 alias。s1 是完整 32-bit；first/second 是兩個零擴展前的 halfword 值。`second` 為純值參數，**不是已執行第二次讀取**：只有 `read2_required == 1` 才需要由環境取得第二值。此介面本身不執行任何讀取。只投影 s1/a3/a4/a5、出口與第二次讀取需求，不主張其他暫存器保留、caller、其他入口或完整 CFG。

## 手工解碼與計算

小端指令，`check.py` 核對固定編碼與 B/CJ immediate 位元重組；這不是獨立 ISA oracle。

| PC | bytes | 解讀與運算 |
|---|---|---|
| 140ba | 9787ff1f | AUIPC a5, 0x1fff8：140ba + 1fff8000 = 2000c0ba |
| 140be | 9387a76d | ADDI a5,a5,0x6da：A=2000c794 |
| 140c2 | 9786ff1f | AUIPC a3,0x1fff8：2000c0c2 |
| 140c6 | 83d6466d | LHU a3,0x6d4(a3)：讀 2000c796，零擴展 |
| 140ca | 3e87 | C.MV a4,a5：a4=A |
| 140cc | 6380d40e | BEQ s1,a3，B immediate +0xe0，PC 相對 141ac |
| 140d0 | 83d76700 | LHU a5,6(a5)：讀 2000c79a，零擴展 |
| 140d4 | e395f43a | BNE s1,a5，B immediate +0xbaa，PC 相對 14c7e |
| 140d8 | 8547 | C.LI a5,1 |
| 140da | d1a8 | C.J immediate +0xd4，PC 相對 141ae |

第一出口 a5=A、a3=first、a4=A；第二出口 a5=second、a3=first、a4=A；成功出口 a5=1、a3=first、a4=A。三者 s1 不變。

## 重播與限制

```
python -B experiments/v4160-140ba-three-edge-c-model/check.py
python -O -B experiments/v4160-140ba-three-edge-c-model/check.py
```

目前只檢查 pinned BIN 身分及指令解碼，並對 working tree 的 `model.c` 做文字條件 guard；不啟動任何子程序，也不編譯 source。`riscv_codegen_only`、`bounded_host_checks`、`compiled_mutants`、`independent_isa_oracle` 及 `passed` 均為 false，程式刻意 exit 1。source 只是未驗證模型，沒有目標硬體測試。

過往曾以 Android NDK clang 編譯 C11 和 C++17 RISC-V ELF object，僅核對 ELF 類別及 machine；那是歷史觀察，不是現行證據。文字 guard 不是 C parser 或控制流證明：註解或無關程式碼即可造成 false positive，不能證明條件讀取或模型正確性。

測試以 mock 攔截 `subprocess.run` 和 `subprocess.Popen`，在正常及污染環境驗證零呼叫；以普通與最佳化模式各執行一次：

```
python -B experiments/v4160-140ba-three-edge-c-model/test_check.py
python -O -B experiments/v4160-140ba-three-edge-c-model/test_check.py
```

尚未實作已配置 MSVC 專用、隔離且驗證的 host 執行 guard，也未建立編譯突變及其偵測；因此即使環境已配置 cl 也不執行 host 程式。沒有 compiler fallback，也沒有呼叫 VsDevCmd。上述缺口必須完成後才能主張 bounded host checks；人工解碼或編譯成功不能取代獨立 ISA oracle。
