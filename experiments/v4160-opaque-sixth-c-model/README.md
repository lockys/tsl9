# V4.1.60 靜態 survey（未完成模型）

這是未完成時的可重播靜態調查，**overall=false，exit 1**，不代表已找到不可解問題，也不代表沒有合適 basic block。只讀取 BIN 和執行 host 靜態反組譯工具；不執行或模擬 target、韌體或硬體。沒有修改 `src` 或舊 run。

## 重播

在 repository 根目錄，以 Python 3 執行：

```
python -B experiments/v4160-opaque-sixth-c-model/survey.py > survey.txt
python -O -B experiments/v4160-opaque-sixth-c-model/survey.py > survey-opt.txt
```

兩次均預期 exit 1，即使 survey 成功；輸出最後一行區分成功調查與錯誤。工具固定使用 `C:/Users/locky/Tools/radare2/bin/r2.exe`，RV32；線性 `pDj` 不是可達性或 CFG 證明。輸出完整 window bytes、逐指令地址、原始 bytes 與工具解碼；嚴格驗證完整 reference SHA-256、檔案長度、每筆 bytes、連續性和 window 邊界。輸出只在使用者指定的重導向檔，腳本不更動 repository。

Reference：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；映射 base 0x8000，調查 `[0x14056,0x14c8a)` 對應檔案 `[0xc056,0xcc8a)`。六個使用者指定舊片段的入口被標記，但這並非它們的完整範圍；不能僅憑標記之外就宣稱未重疊。

## 觀察與缺口

例如線性反組譯在 0x140ba 顯示 AUIPC/ADDI、AUIPC/LHU、move、0x140cc BEQ；其後 0x140d0 LHU、0x140d4 BNE。這些提供可調查的記憶體與分支線索，不是已驗證的新模型：尚未完成所有直接與間接前驅、精確基本塊界線與六個既有片段的完整非重疊核對；AUIPC 指向的物件是否一般記憶體、可讀、與其他物件 alias 或屬 MMIO 也尚未確定。線性反組譯可能跨越資料或非可達 bytes，別將其當作已證明執行路徑。

尚欠真正 opcode 欄位和完整 immediate/target 人工核實、入口及 frame/fault 假設、純 C11/C++17 continuation 和不同資料流 oracle、實際編譯的 add/endianness/load/branch mutants 與精確 guard、host 執行前後 guard、normal/-O 邊界測試。故不聲稱語義、實際執行或差分驗證成功。下一步應先對選定候選核實邊界與既有片段完整範圍，再明確限定一般記憶體及 alias 假設，最後才建立和負測試模型。
