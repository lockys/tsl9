# 0x1452e 靜態調查（不建立語意模型）

執行 `python experiments/v4160-opaque-1452e-survey/survey.py` 及 `python -O experiments/v4160-opaque-1452e-survey/survey.py`。正常結果是 JSON `bounded_survey_checks_passed: true`、`passed: false`、exit 1；若 JSON 未輸出則是驗證錯誤。腳本讀取完整 76,800-byte decoded reference BIN，核對 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`、下列 36 bytes、四個 JAL ra 和兩個 C.J 的位元欄位及目標，最後再次比對完整 BIN。映射基址 0x8000；檔案前後比對非原子，不能排除暫時改寫。`-O` 是 Python 模式，不是 C 編譯最佳化。

| PC | bytes | 靜態解讀 |
|---|---|---|
|1452e|2685|c.mv a0,s1|
|14530|8145|c.li a1,0|
|14532|eff04fe7|jal ra,13ba6|
|14536|0145|c.li a0,0|
|14538|efe08fd9|jal ra,12ad0|
|1453c|b1be|c.j 14098|
|1453e|2685|c.mv a0,s1|
|14540|8d45|c.li a1,3|
|14542|eff04fe6|jal ra,13ba6|
|14546|0945|c.li a0,2|
|14548|c5bf|c.j 14538|
|1454a|8d45|c.li a1,3|
|1454c|2685|c.mv a0,s1|
|1454e|eff08fe5|jal ra,13ba6|

前驅 `0x1451c` 跳表的 index 0 抵達 1452e，該入口只有兩個寄存器準備指令就直接 call；call 回來後僅設 a0 再呼叫，然後跳往 epilogue。其他兩個鄰接表入口也立即 call；14548 跳入 14538 的 call。這些不是本次所要求的有實質操作之 no-call bounded basic block，因此不把 call 前參數準備硬稱為合適模型，也不猜測被呼叫者的效果。範圍不含完整下游 CFG；表項可達性、其他入邊、callee 與 target 差異未證。此調查無 C/C++ 模型、mutants 或 host oracle，也不聲稱有相關驗證。沒有執行或模擬韌體／硬體。
