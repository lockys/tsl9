# AB7C → 167A6 → AB7C：離線有限組合

`test_ab7c_167a6_composition.py` 在相同初態下，對 C、C++ 真實編譯並連結的 AB7C sections 與原 BIN 的 AB7C bytes 做差分；兩側均執行原 BIN 的 `0x167a6..0x16858`。連結探針另驗證 BIN 身分、section 位置、位元組及呼叫目標。這是兩側使用同一有限解碼器的差分，不是獨立 CPU 正確性證明。

- AB7C 執行至 `0xaba8`，驗證 JAL 目標，設定 `ra=0xabac`，再執行 167A6 兩迴圈至真實 `ret`；確認返回目標後從 `0xabac` 執行尾段至 `0xabbe`。
- 三段使用同一個 RAM 字典；沿用既有前段和尾段解碼器，以檢查過的精確文字替換僅移除其防禦性 RAM 複製，並驗證物件身分。167A6 的讀寫與 callback 直接作用於同一字典。每段的記憶體讀寫、呼叫、返回按次序合併，與最終全部暫存器、RAM、尾段 PC 及 167A6 指令步驟一併比較；檢查兩個 frame 各自保存及還原，總共 10 次 stack 寫與 10 次讀。
- 初始 `sp=0x20010000`、`gp=0x20000000`，入口返回位址 `0x12345679`；兩層 stack 範圍 `[sp-48,sp)` 事先檢查不與任何已配置資料重疊。這刻意排除 stack alias，不涵蓋任意 sp 或 wraparound。檢查 167A6 保持 sp 和所有 s0–s11，正常返回 `0xabac`；外部 hook 採既有 CPU 的 caller-saved 毒化、保留 sp/callee-saved 及正常返回假設。
- 外部函數只有 `0x155d0`、`0x1798a` 被 hook；它們的行為是既有 `World.call` 人工規則，而非真實函數實作。第一次 callback 將 GP+100 slot 改指向 C，第二迴圈 table 0 命中後 callback 將 GP+104 改指向 C；測試檢查後續讀取順序及兩表的呼叫順序。
- 覆蓋 AB7C 生成事件 150、151、第一表命中/不命中，以及高值 0、1、2、3、254、255；命中且高值為 2 的 case 明確檢查雙表 index 1、2、35 的六次呼叫。這些是有限樣本，不是所有路徑或所有輸入的窮舉。
- 另以手寫 fixture 語意產生預期事件，對照實際呼叫順序、GP+96/100/104 的讀寫、兩迴圈資料讀取與尾段寫入及最終狀態；逐次檢查 GP+100 改寫後第二迴圈的使用順序，包含 callback 改寫 GP+104 後的讀取。此預期不使用指令解碼器，但僅驗證所列可觀察行為及有限樣本，並非逐條指令獨立驗證。
- 負控制在暫存 ELF 副本中把 `0xab9a` 的真指令 `addi a0,zero,150` 改為 149；差分抓到語意變化。另一負控制變造 167A6 內 `0x167be` 的指令位元，執行後由同一手寫語意比較檢出。原始 BIN、正式 source 和既有檔案不受修改。
- BIN 與編譯 sections 執行仍共享各段 decoder，完整結果差分無法發現兩側共同的解碼錯誤；手寫預期只降低其可觀察行為的盲點，未獨立驗證其他暫存器、指令步驟或未涵蓋路徑，hook 和 fixture 也不是實機證據。

重現（Windows，從本目錄）：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B test_ab7c_167a6_composition.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O test_ab7c_167a6_composition.py
```

兩種模式各 3 tests 通過。使用既有本機 clang/ld.lld 離線連結，暫存產物自動清除；沒有連接設備。這不是硬體執行、完整 RISC-V CPU、真實 callback ABI、非同步中斷或實機可達性的證明。
