# 0x14636 memory footprint（靜態、有限）

執行 `python -B experiments/v4160-opaque-14636-memory-footprint-turn25/test_survey.py`。survey normal 和 `-O` 均 exit 1、`passed: false`；`bounded_passed: true` 只代表局部檢查通過。失敗只輸出錯誤、不輸出部分 listing 或 footprint。

唯讀完整 BIN，前、資料快照、後 SHA-256 均核對固定值；必要的 source 檔完整讀取並在前後核對本地固定 SHA-256，不編譯。此 source 雜湊是本地回歸基準，並非外部認證；缺失或變更即失敗且不輸出觀察資料。假設 PC − 0x8000 為 BIN offset，從 0x14636 線性到 0x14660，14 條指令均與本地固定 raw ledger 比對。只有窗口內的 lbu 和 sh 格式需要解碼；其他指令由獨立精確 raw ledger 限定，不宣稱通用反組譯。六筆記憶體 operand 與另外手寫的語義 oracle 比對；逐筆翻轉指令的真實暫存器欄位，要求 raw 和 operand 各自以指定錯誤拒絕。

假設前一呼叫返回且依 ABI 保持 sp，窗口內 sp 不變；不假定 stack 內容、sp 數值、呼叫可返回、記憶體有效或不 fault。地址皆為未知的 sp 加 offset，不可推論絕對地址；這是靜態窗口足跡，不證明可達性、執行次數、callee 副作用或全程記憶體安全。0x1463e 僅計算 sp+36，不是讀寫；0x1465c 是窗口結尾呼叫，不分析目標。
