# V4.1.60 0x1441c shared-frame continuation

這是局部純 C 語義模型，不是獨立原廠函式、完整 frame、韌體重建或 byte-exact 證明。只用合成 callback host 測試；不執行固件、模擬器或硬體。

## 原始靜態證據

`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`：76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。映射基址 0x8000，因此半開 `[0x1441c,0x1443e)` 是檔案 `[0xc41c,0xc43e)`，34 bytes。逐項對照 `experiments/tsl9-v4160-startup/src/gatt_ingress_native.c` 原址指令及 relocation；以下離線 RISC-V decode 與實際 bytes 對照：

```
1441c 93874105 addi a5,gp,84
14420 9c43     lw   a5,0(a5)
14422 03c74700 lbu  a4,4(a5)
14426 218b     andi a4,a4,8
14428 01cb     beqz a4,14438
1442a 03c74700 lbu  a4,4(a5)
1442e 5d9b     andi a4,a4,-9
14430 2382e700 sb   a4,4(a5)
14434 efe05fd0 jal  ra,13138
14438 0145     li   a0,0
1443a ef303fdd jal  ra,820c
```

例如 `C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 13 @ 0x1441c" <BIN>`。`verify.py` 另外從原 bytes 解碼 branch/JAL 位移核對三個 targets。區間外的後繼 `0x1443e` 是 `mv a2,s2`，不在這 34 bytes 內，也不由本模型執行。

## 合約及限制

進入時假設 `gp+84` 的 word 已經指向有效的 p；模型只抽象此一次 pointer load 所選的 `p+4`，read/write callback 表示對同一位置的依序存取。第一讀 bit3 為零，只有 read、call820c(0)；非零則 read、fresh read、write(second & 0xf7)、call13138、call820c(0)。read callback 可返回不同值，所有動作均由 callback 觀察及保存。call13138 的傳入暫存器並未在本區間完整設定，故不假設其參數；兩個 call 都假設正常返回，允許任意未模型化的暫存器 clobber、記憶體或其他副作用，callback 可表現需要觀察的副作用；模型不推斷其結果或完整 ABI。返回值 `0x1443e` 僅代表控制流位置，不是原函式返回值。`s2` 的值未建模；後繼讀取當時的 s2，不能從此模型推定其值或 callee 是否保存它。非同步事件、指標讀取副作用、異常與不返回均在模型外。

## 驗證

`python -B experiments/v4160-1441c-semantic/verify.py`：固定 BIN hash、範圍與每條原址 bytes，驗證末尾截斷及 34×8 個 bit 翻轉皆被拒絕；以 C11、C++17 各編譯合成 host 測試，窮舉 256×256 的 first/second，包括 second 不同於 first，檢查讀寫與呼叫的順序、次數、值及續接點。五個實際編譯的錯誤模型（錯 bit、使用 first、錯清 bit、漏 call、漏二讀）必須以測試斷言失敗，而非 crash。另外逐址綁定標籤、指令及 relocation 的位置、類型與目標，並測試刪除、移動、註解及替換錨點的拒絕原因。C 與 C++ 各自編譯 object 後雙向混合連結並執行；移除 C++ 宣告的 `extern "C"` 時，負例必須因未定義的 C++ `continuation` 符號而連結失敗。也可用 `python -O -B experiments/v4160-1441c-semantic/verify.py` 驗證。原始碼完整 raw SHA-256 固定為 `b0ce97f95bb7f88e0c7ad2d76c46d6c6303176612c2b12ffa7e02df7b2092c08`，直接寫在驗證器內，不從可自更新的 manifest 取值；先驗證完整原始快照，再按 PC 順序解析指令及 relocation。整組三行被包在或移至 `#if 0`、指令行被註解等合成變動直接由 raw pin 拒絕；這依賴固定快照的已檢視活躍 asm，並不宣稱通用解析 C preprocessor。五個 mutant 各需匹配自身完整 oracle 失敗輸出及退出碼，編譯、連結錯誤和 crash 不算通過；連結負例要求完整的指定 continuation undefined 診斷行，並測試其他合成診斷不被接受。這是針對靜態指令推導的測試 stub，不是與原韌體執行的 differential test。
