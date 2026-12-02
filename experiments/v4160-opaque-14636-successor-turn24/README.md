# 0x14636 successor：有限靜態解碼

在 repository root 執行 `python -B experiments/v4160-opaque-14636-successor-turn24/test_survey.py`；它分別以 normal 和 `-O` 執行 survey。預期 survey exit 1、`passed: false`，`bounded_passed: true` 僅表示有限檢查成功，不代表全局正確。異常或不支援亦 exit 1 並回報 `bounded_passed: false`。

唯讀 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，完整檔案前、快照及後 SHA-256 均驗證為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。假設 file offset = PC − 0x8000；這不證明映射或可達性。source 可選快照 `src/native/receive/ota_dispatch_14636.inc`，前後均記錄完整 SHA-256（不存在時為 null）並檢查相等；僅報告與 `a2409d505e920de9ebd7606e9f2461e27039f0f8720aaf40c7587d6c151d0d7e` 是否相符，並非 BIN 證據，也不編譯。失敗路徑亦檢查兩者前後狀態，變動時不輸出部分結果。

假設 0x14632 的 callee 返回 0x14636，且依 ABI 保持 sp；外部 slot 可改變全部記憶體及 caller-saved registers，不能假定先前 stack 值或賦予讀取值。並不證明返回、存取有效或無 fault。純本地位元解碼，沒有執行或模擬目標；indexed r2 僅用作交叉核對。

線性窗口 [0x14636, 0x14660) 的 14 條指令及 PC、raw、length、type、rd、rs1、rs2、imm 逐一輸出並與獨立 ledger 精確比較。四個 byte reads：0x14636 sp+42、0x1463a sp+41、0x14648 sp+44、0x1464c sp+43；兩個 halfword writes：0x14644 sp+62、0x14658 sp+60。0x1463e 計算 sp+36，並非記憶體存取。本窗口不寫 sp。首個 control transfer 是 0x1465c `jal ra,0x82a8`，位移 -50100，編碼返回位址 0x14660；沒有條件 branch，不分析目標或下一段。

支援範圍僅窗口所需 RV32 編碼子集；其餘（包括未實作的 branch/jalr）、長指令、截斷、奇數 PC、越界及超過限制立即停止並視為 unsupported，不能當作完整反組譯器。檢查窗口每個 byte 的每個 bit 突變均被 pin guard 以指定錯誤拒絕、opcode/rd/rs1/rs2/immediate 位元突變及每一截斷邊界；不修改 BIN 或 source。
