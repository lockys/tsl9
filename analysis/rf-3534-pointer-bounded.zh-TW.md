# Candidate RF 指標 word 0x20003534：有界後續

## 結果

尚未找到非零初始化 writer，也不知道值、分配者或生命週期。候選 startup zero 範圍 `20002EF8..20003618` 亦包含對齊 word `20003534`；這只在 [startup 證據](rf-3538-init-coverage.zh-TW.md) 所列 seed、先前 copy、缺失 source byte 等條件均滿足且 zero loop 完成時成立，不證明目標實際執行或非零初始化。

固定 SDK header 的 `RF_Config(rfConfig_t *pConfig)` 確實接受 caller pointer，`rfConfig_t` 的 `rfStatusCB` 是 callback；`RF_Rx` / `RF_Tx` 的 `txBuf` 是傳送資料，callback 的 `rxBuf` 是接收資料。宣告沒有說任一 pointer 存入 `20003534`。已知 APP constructor 傳 stack 設定給 Config，但只能在 resident identity/ABI 等條件下連接 candidate，見 [bridge](../experiments/tsl9-original-RF-bridge/README.md)。候選 Config 中有條件的 32-byte zero/copy 目的地是 `20003540..20003560`，不重疊 `20003534..20003538`；這依 helper 契約及有效記憶體成立，並非對所有 helper 副作用的否定。TX 間接寫入依 then-live pointer 等條件甚至可能 alias 該 word，不能當作已證明初始化；詳見 [Config 與 TX 固定 bytes](rf-3534-config-followup.zh-TW.md)。未逐一封閉 RF_Rx、其他 RF APIs、所有 callers 或 copy helpers。

## 獨立有界 signature 掃描

`scripts/check-rf-3534-bounded.py` 固定 candidate carrier 全檔長度 0x2EA66、SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`，base `40000`；header SHA-256 `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`，並重驗既有 TX 指令 bytes。來源為 `analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin` 及 `original-dec2023/wchble_rom.h`。這是候選，不證明設備 resident 身分。

全 carrier 每 halfword 作起點，只檢查連續 LUI、可選同暫存器 ADDI、接著同 base 的一般 load/store 或 C.LW/C.SW，找與 pointer word 重疊的存取。得到兩個 load signature、零 store signature：

| 起點 | 存取 | 檔案順序原 bytes |
|---|---|---|
| 539F8 | 53A00 | `b7370020938747519853` |
| 57CEE | 57CF6 | `b7370020938747519853` |

純 encoding 命中不證明是 code 或可達。另在既有識別範圍 `645DC..646A8`、`64BAE..64CEC`、`64CEC..64F04` 使用 forward syntactic scan：每 halfword 獨立起點，最多 32 指令，未知/控制流即停止、清除 facts；529 起點、1051 指令檢查、529 unknown/control stop、282 個不同 stop PC、零 store hit。這不是完整資料流分析，也不能涵蓋不相鄰且跨 control flow 的 stores、間接 alias、bulk copy、其他 code、RAM/ROM、interrupt 或動態值。前述 startup zero 就不屬這個 direct signature，不構成矛盾。

## 重現和測試

```text
python scripts/check-rf-3534-bounded.py
python -m unittest discover -s tests -p test_rf_3534_bounded.py -v
python -m unittest discover -s tests -p test_rf_3534_config.py -v
```

正例是原始固定資料及 host 合成 direct store；負例包含改變 store base、截斷合成 store、限制 forward 範圍、候選全檔不同位置變異、截斷與 header 變異。合成命中只測 scanner，不是 firmware writer；全檔 hash mutation 是來源身分測試，不是語意或完備性證明。未修改輸入、連接或操作硬體。
