# V4.1.60 下一個最短 leaf：唯讀靜態調查

重播：從 repo 根目錄執行 `python -B experiments/v4160-next-leaf-survey/survey.py`（Python 3 標準函式庫；輸出 stdout，不寫其他檔）。也可從任意目錄以絕對路徑執行腳本。輸入是 `src/native/receive/state_leaf_reads.c` 和 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`；固定長度 76800 和 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，線性基址 `0x8000`；hash 固定身分，不認證來源。改變輸入會拒絕或反映於清單，請重新審查。未編譯候選、執行韌體、模擬器或硬體。

## 篩選及限制

以原始檔 `entry` 的完整 `[start,end)` 長度排序，排除內部 `block`：29 個 entry 最短均 6 bytes，恰好下列五個。腳本僅列出符合 `experiments/v4160-*-pure-c` 的目錄名稱；原先對目錄內容的盤點是手動調查，不由腳本重播。後續已新增不符合該 glob 的 `experiments/v4160-gp-leaf-pure-c-probe/`，探測 `0xd190` 與 `0xf992`；其他命名的實驗也可能存在。這不是推薦將地址生成當作記憶體讀取。section 原始 bytes 指原始 BIN 中對應完整候選範圍；BIN 本身沒有 ELF section table，本調查沒有產生或比對候選 ELF section。

## 固定參考證據及候選

從 BIN offset `0x106aa`（VA `0x186aa`）讀得 `97c1fe1f93816195`：`auipc gp,0x1ffec; addi gp,gp,-1722`，算得 `gp=0x20004000`。下列 witness 均是**如果進入 leaf 時 gp 仍為此值**的條件位址，不是 RAM 測量，也非證明所有 caller 均保留 gp。`c.jr ra`（`8280`）返回；每個 leaf 只寫 a0，依賴 live gp 和 ra，無直接 callee、無自身 stack 存取。記憶體版本另依賴該地址可讀及其值；load 均零擴展。對齊是條件位址的數學性質，不是硬體讀取成功的證明。

| entry/end | BIN 完整 bytes | 精確指令 | 條件 witness；存取 width/對齊 | 直接 JAL ra 原始掃描命中 PC |
|---|---|---|---|---|
| d190/d196 | `1385810e8280` | `addi a0,gp,232; c.jr ra` | `0x200040e8`；不讀取，width/存取對齊不適用 | 1391c |
| d754/d75a | `1385c10f8280` | `addi a0,gp,252; c.jr ra` | `0x200040fc`；不讀取，width/存取對齊不適用 | 139dc |
| f992/f998 | `03c551118280` | `lbu a0,277(gp); c.jr ra` | `0x20004115`；1 byte，mod 1 = 0 | 134fc, 138d0, 1609a |
| 10402/10408 | `03d501058280` | `lhu a0,80(gp); c.jr ra` | `0x20004050`；2 bytes，mod 2 = 0 | a3d2, ad36, bef4, bf98, d090, d5d8, d5f0, dea8, e6ee, fdb6, 10470, 137e8 |
| 10408/1040e | `03c521058280` | `lbu a0,82(gp); c.jr ra` | `0x20004052`；1 byte，mod 1 = 0 | 139aa |

表內 PC 均為十六進位。腳本對整個 BIN 每個偶數 offset 解碼 32-bit `jal ra`，列印每個命中的原始 4 bytes；這些是**潛在 caller 位址**，可能是資料或重疊指令，未證明指令邊界或可達；也不包含間接呼叫、tail jump、其他形式的轉移或 BIN 範圍外 caller。部分有 source relocation 可交叉查核，例如 `134fc`、`1609a` 對 f992，`a3d2`、`d090` 對 10402；靜態 source 引用不是執行證據。

兩個 addi leaf 需用能維持 live gp 相對位址的模型；三個 load leaf 還需處理 volatile、unsigned width、位址、對齊與可能的讀取副作用。一般 extern witness 的 PIC 編譯未必產生 gp-relative 原碼，也未證明 C/C++ 結果或重定位相等；任何後續純 C 實驗須獨立檢查完整 section、指令、連結及 ABI。此調查不猜測欄位物理或業務意義、不主張 caller 完整、記憶體有效性、並行穩定性或完整映像等價。
