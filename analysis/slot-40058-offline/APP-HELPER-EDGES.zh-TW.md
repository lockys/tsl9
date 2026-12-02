# 七個 helper edge：此 APP 呼叫的有限範圍

`python -B -m unittest test_app_helper_edges`（在本目錄執行）檢查以下結論。條件同 README：兩次 slot 均指向所研究的 V1.31 候選，相關 ABI、記憶體及控制流成立；並非真機證據。

第一個 APP 呼叫的 D 按 `scaling_model.app_d`，對 post-remap S0=0..14 和各 divisor 的全部可能餘數枚舉；第二個 D=80。兩者聯集的範圍為 80..104000（不主張每個中間值都可產生）；fresh scale 為 U16，故 `D*scale+800 <= 104000*65535+800 = 0x1963e6ce0`，高字最多 1。分母為 1600，其高字 A3=0，低字 A2=1600，故在 helper 入口 `6df22` 不跳、`6df26` 不跳（A1<=1<1600）。

測試用固定 carrier hash、逐指令 bytes/邊界及表檢查載入 listing，將這兩個入口方向限定為 fallthrough，其餘條件分支均保留兩個方向做 CFG 過近似。結果連 `6e12a`、`6e134`、`6e138`、`6e168`、`6e234` 這五個分支指令都不可達，因此原先未觀察的七個方向在**此有限 APP 入參範圍**不可達。這是基於已固定 listing 解碼及 APP D 模型的條件式靜態結論；不是對其他 APP 呼叫者或任意直接 helper 入參的結論。尤其直接傳入較大的被除數高字或非零除數高字時，上述入口約束不成立；那七個方向的一般可達性仍未知。

CFG 實作是 `test_app_helper_edges.py` 內的 `app_cfg`，不是 RF tx audit 的 CFG。原 listing 共 296 條，限定入口後可達 71 條；全 listing 有 7 條 `ret`，其中僅 `0x6dfd4` 可達，沒有 `jr`、`jalr` 或 `mret`。`ret` 被視為依 ABI 返回 caller、終止 helper CFG；這不是獨立證明返回位址或硬體行為。未知指令及未建模的間接跳轉／返回一律拒絕，而非當成 fallthrough；兩個入口分支的 opcode、運算元與目標亦須符合假設。回歸測試直接將這些指令注入此 CFG，並檢查實際 listing。此判斷仍以 listing 解碼正確為前提。

測試另用獨立的固定機器碼 interpreter 重播 D=80、3200、4800、104000 和 scale=0、1、65534、65535，核對整數商和執行路徑均在上述 CFG 內；樣本本身不是窮舉證明。CFG 依賴 listing 而非完整機器碼獨立解碼；既有 `check_helper_decode.py` 的標準指令核對及 Xwchc 條件限制仍適用。無硬體執行，未聲稱候選 resident 已安裝或物理 ISA 已驗證。
