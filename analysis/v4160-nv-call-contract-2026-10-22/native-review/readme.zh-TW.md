# 五個真實 ASM 呼叫的編譯器契約審查

[English](readme.en.md) · [繁體中文](readme.zh-TW.md)

本輪修補的是未選 quarter 函式的兩個 ASM clobber 宣告：unlock／erase 實際會寫 A1，新的獨立 C overlay 將 A1 加入兩個呼叫的 clobber。舊來源、舊封存與普通編譯 profile 不變。實際 C/C++ 八個函式的機器碼及十個重定位皆與真實舊物件逐一相同；這是宣告修補，不是新增功能或原始 ABI／硬體相容性的證明。

檢查器不採用 producer replay 的判決。它直接讀取新物件、同一新建置目錄內的舊物件／IR 快照、完整 LLVM 反組譯與 IR。舊物件及每個函式指紋由本輪實際讀取舊 native.o 取得，沒有要求舊 W 收據路徑或身分；D/P 可使用新收據及本地 baseline 快照。

| 真實 callee | 原始指令欄位導出的自有寫入 GPR | 新宣告結果 |
| --- | --- | --- |
| unlock 18E98 | A1、A3、A4、A5 | A1 新增，其餘涵蓋 |
| status 18E90 | A5 | 涵蓋 |
| erase 18EC4 | A0、A1、A3、A4、A5 | A1 新增，其餘涵蓋 |
| program 18EF2 | A0、A2、A3、A4、A5、A6 | 涵蓋；僅輸入 A1 實際未寫 |
| lock 18EB6 | A3、A4、A5 | 涵蓋 |

`contracts.py` 從實際 IR 拆解輸出、輸入、clobber、記憶體宣告，並與獨立原始指令解碼的 callee 寫入集合比較。每個真實 callee 均為已閉合 leaf；JAL 自己的 RA 寫入另外要求 clobber，所有具記憶體存取的 callee 均要求 `~{memory}`。這不是拿預期 clobber 常數與自身比較。輸入／輸出同為 A0 的真實值被捕捉，僅輸入暫存器必須由該 callee 保留。

SSA 與實際機器指令另核對普通輸入及生命期：來源先以 volatile 保存至私有 frame，erase 後 fresh reload 才給 program 的 A1；unlock／erase／program 的 A0 都來自原目標；status 輸入 49；lock 接收 program 的真實 A0，quarter 回傳 lock 的真實 A0。S1 目標與 S0 CSR mask 跨呼叫存活，實際五個 callee 均不寫 SP／GP／TP／S0／S1。相同 S0 mask 的 CSR 清除／設定包住五次呼叫。有效私有 frame、沒有不利別名與非同步修改仍是明示前提。

C 與 C++ 皆保留八個 GLOBAL FUNC／八個真實 code 配置，合計 394 bytes／148 條指令，UND 0、RELA 10、全域 ABS 0。未選的 status／quarter 仍存在，沒有 stub、ABS provider、隱藏 provider 或刪除函式。完整新／舊 LLVM 指令欄位與原始位元組相符，所有函式與十個 genuine provider 重定位均被核對。新 write 仍為 72 bytes／26 條指令、16-byte frame；timer 60 bytes／23 條指令且無 frame。

完整 IR 僅忽略 module/source 檔名與經確認為單一 i64 的 srcloc 來源位置。除此之外，只有兩個由舊缺口推導出的 A1 clobber 新增；所有演算法、型別、屬性、效果、參數與其他宣告保持相同。舊寫入／計時器的五個真實 C 呼叫及十二個新鮮 volatile 計時器效果也由保留的獨立 SSA 檢查器重新核對。

每語言各拒絕十個實際反例。八個從實際 IR 修改而來：分別移除 unlock A1、erase A1、status A5、program A6、呼叫 RA、program memory clobber，或將 fresh source／program A0 改為錯誤來源。另兩個直接修改真實 callee 指令的 RD 欄位，令 status 新寫 A4、program 新寫 A7；保持原宣告時，導出的覆蓋檢查會拒絕這些新未宣告寫入。反例只在記憶體內靜態解碼，未執行或寫回物件。

完整 `-MD` 閉包為新 overlay C、未修改的 NV C/header、三個原 Flash 檔及 stdint。實際編譯／反組譯參數、成功日誌、完整檔案清單、來源／Python／工具／編譯器資源均以雜湊核對。原生物件只由 producer 的單一固定 profile 產生，本審查沒有重複編譯或採用其判決作為依據。

```sh
python3 check.py --project-root ROOT
python3 check.py --project-root ROOT --folder ROOT/experiments/tsl9-nv-write-call-contract/build/contract-v1/c --receipt NEW.json
python3 check.py --project-root ROOT --replay NEW.json
```

D／P 各 251 個既有外部依賴雜湊及 reader context 已唯讀核對相符；新 scope 尚未交付，不宣稱這兩個副本已完成新編譯。

預設只查封存 metadata／讀取器來源依賴，不讀 native 物件。實際模式直接讀取新舊物件並以 create-only 產生新收據，replay 唯讀重查實物。Python／POSIX sh 原始碼可攜；實際 LLVM 結果來自固定的 Windows 工具，沒有宣稱跨 OS 編譯或 sh runtime 已執行，也未重試先前被拒絕的 Git Bash。

`compiler_call_contract_complete` 僅指這個實際 ordinary profile 下，quarter 對這五個真實 callee 的宣告覆蓋與普通輸入生命期。既有 timer A1/A2 出口、原始來源槽／frame、scratch 暫存器與故障前綴差異仍存在。完整原始 ABI、fault／IRQ 等價、實體位置、installed provider、硬體相容性及刷寫成功均為 false／未證。沒有 CPU／ISA／ESIL／native／MMIO／HOST 執行、網路、硬體操作、連結或新 BIN。
