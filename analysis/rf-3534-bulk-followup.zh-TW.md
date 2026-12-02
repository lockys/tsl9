# V1.31 候選 RF_Config / RF_Tx bulk-copy 有界追查

## 結論

**找到條件式 bulk-copy alias 候選，未找到已證明的非零初始化。** RF_Tx 有一個 copy 呼叫，其目的地是本次從 `[0x20003534]` 讀出的值 P 加 2，而不是固定的 `0x20003540`。假設 helper 僅按一般 copy 契約寫入 `[P+2,P+2+長度)`，範圍可與 `[0x20003534,0x20003538)` 相交；例如 P=0x20003532、長度至少 1 就會寫到該 word 的第一個 byte。這只是數值範例，沒有證明 P、長度、呼叫可達性或資料內容，更不等於 pointer 的有效初始化。有效地址、非環繞、helper 正常執行和來源有效皆為前提。存取可能重疊來源時另需符合 helper 的實際契約。

## 來源與參數落點

使用 [既有候選與窗口身分](rf-3534-config-followup.zh-TW.md)，非已確認設備 resident。header `wchble_rom.h:4733,4765` 分別宣告 Config 的 A0 為 pConfig，Tx 的 A0/A1/A2/A3 為 txBuf/txLen/pktTxType/pktRxType；以此 RISC-V ABI、候選實作及 caller 配對成立為條件。header 的 txLen 是 uint8_t；實際進入值和 private ABI 不在這裡證明。

| 原始 PC / bytes | 觀察 |
|---|---|
| 64BC0 `aa84` | Config 保存 entry A0 至 s1。 |
| 64BCE `37390020`、64BD2 `13060002`、64BD6 `8145`、64BD8 `13050954` | A0=0x20003540、A1=0、A2=32。 |
| 64BDC `97b0f91f` / 64BE0 `e780007c` | AUIPC/JALR 計算目標 0x2000039C；按既有 zero helper 契約清 32 bytes，非在此證實 helper 本體。 |
| 64BE4 `13060002`、64BE8 `a685`、64BEA `13050954` | A0=0x20003540、A1=s1（entry pConfig）、A2=32。 |
| 64BEE `97b0f91f` / 64BF2 `e7804074` | 計算目標 0x20000332；按 copy 契約複製 caller buffer。目的區間不重疊目標 word；caller source 本身即使別名目標，讀取不等於寫入。 |
| 64D20 `2a8c`、64D32 `ae84`、64D34 `b28b` | Tx 保存 entry A0 至 s8、A1 至 s1、A2 至 s7；跨呼叫保留依 ABI / callee 行為。 |
| 64E0E `0850`、64E10 `63080c0c` | 載入 P=[s0+32]=[0x20003534]；s8 為零則跳 64EE0，不經 copy。 |
| 64E14 `23007501`、64E18 `04b1` | 非零分支先在 P 和 P+1 存 s7 和 s1 的低 byte；這些 store 自身亦可能 alias word。第二條是 WCH 擴充指令，解碼依既有 [TX 證據](../experiments/tsl9-original-RF-tx-path/evidence-v1.json)。 |
| 64E1A `2686`、64E1C `e285`、64E1E `0905` | A2=s1、A1=s8、A0=P+2。 |
| 64E20 `97b0f91f` / 64E24 `e7802051` | AUIPC/JALR 計算目標 0x20000332，同 Config copy 呼叫目標；這是靜態算出的地址，不是已解析 helper 本體。 |
| 64EE0 `23207501` | txBuf 為零的分支以 P 為目的地存 word s7；與 copy 分開分析。 |

以上路徑另需通過前置 guard；完整 Config 和 Tx bytes 窗口及 guard 固定於既有 verifier。`0x20000332`、`0x2000039C` 是算出的 RAM 執行地址；其內容、重定位、實際 copy/zero 寫入範圍、間接副作用與重入未於此封閉。Tx 其他 direct/indirect calls（包括 `64E50` 的 register-indirect call）以及其他間接 store 的目的地亦未知，不能據此排除其寫入 pointer word。這不是全 image writer 搜索，也不涵蓋其他 RF API、interrupt 或所有 caller。

## 重現

`python scripts/check-rf-3534-bulk.py` 固定完整 carrier/header、既有三個原始連續窗口和上表指令；`python -m unittest discover -s tests -p test_rf_3534_bulk.py -v` 在記憶體逐 byte 變異每一條所列指令，獨立於全檔 hash 驗證拒絕，並測試截斷及非環繞區間相交邊界。測試不執行或模擬目標；區間模型不證明 helper 的實際行為。未接觸硬體或原建置。
