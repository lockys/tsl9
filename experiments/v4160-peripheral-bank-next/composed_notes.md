# 五段 C 組合模型

`composed_model.c` 以單一 `composed_model` 入口依序呼叫既有的 bank、next、branch、tail、pack 五段；bank 的讀取轉接到同一個有寬度的讀取 callback。所有段共用呼叫者提供的 context，因此讀寫順序與別名可觀察。bank 返回 4 時立即返回，只寫入 `out[0]`；其他情況 `out` 為 a0、a1、a2、a3、a4、a5、a6。

執行 `python -B experiments/v4160-peripheral-bank-next/test_composed_model.py`：以既有 MSVC 環境將六個 C 檔連結成暫存 DLL，分別以 C11、C++17 的 Od、O2 執行；對照既有五段指令投影，逐項比較最終輸出、共享 RAM 和有序讀寫 callback。11 個案例包含各 bank、兩分支、提前返回、位址環繞與跨段 alias；檢查 BIN 的既有 SHA 和指令合約。編譯產物位於暫存目錄。

此結果僅涵蓋這些有限投影及合成成功讀寫情境；並非所有輸入或所有行為的證明。預期端亦由人工串接各段，不能獨立證明段間寄存器接線或完整 CPU 狀態。bank status 由獨立序列供值，而非共享 RAM，故不驗證 bank 與後續存取的記憶體別名；測試 callback 忽略 context，未驗證非空 context 的傳遞。此測試未對組合層本身插入接線 mutant，也不證實機、MMIO 或 ABI。
