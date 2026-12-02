# 新增回呼的靜態重播

從 `re-tsl9/experiments/tsl9-v4160-startup` 執行：

```powershell
python -X utf8 -B verify-data-anchor-extension.py --spec evidence/materialized-callbacks-integration.json
```

主入口與原父 verifier 沒有修改。新 spec 維持完整 callback baseline，保留前輪 RO7／typed anchor 模組，再加本輪 native module。預設讀專案下載的 ID2966 decoded BIN；W 快照可用 `--firmware` 明示 exports 中同SHA候選的絕對路徑。每次產生新的靜態 build，不覆寫舊收據、不執行 RV32、不連線、不輸出可燒錄 BIN。

frozen engine 的1AB58 consumer證明僅掃舊 baseline549；它不是新增全部 code 的 guard／ingress 證明。從保留的 W 工作區另執行最終獨立唯讀入口：

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/integration-review/audit_current.py --check
```

只有實際最後 review／seal、來源及 artifacts 全部吻合才算整合審查重播；baseline-contract.json不是finalPASS。該審查要重新掃combined全部code／raw controls／actualmaterializations／534relative operands與knownself-PC邊，維持1AB58條件，並從原10630指令重算首次counter讀域及七段274B union。任意動態 caller／alias／IRQ／runtime mutation仍不宣稱閉合。

封存 consumer／native producer 可能寫報告且需要歷史 W 路徑，不靠覆寫 producer evidence 宣稱唯讀驗證。analysis bundle內歷史絕對path是出處；主專案fresh命令則從D來源及當次build工作。診斷 `ADDRESS-WITNESS-ONLY.elf` 含未供應實作的原數字，只檢查配置，不是firmware。

目的目錄 `destination-verification.json` 另證preimage guards、唯一README更新的backup、copy hashes、fresh D build、兩語言及W/D artifacts一致。`check_readonly_domains` 核每個actual storage／舊symbol／原byte及原位址聯集，raw讀域語義由最後獨立證書提供；兩者不可混為硬體或OTA驗證。
