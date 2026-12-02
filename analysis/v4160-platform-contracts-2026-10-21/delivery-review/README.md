# 平台契約交付 helper 獨立審查

結果 PASS，`blocking_findings=[]`。審查對象是 `scripts/deliver-v4160-platform-contracts.py`、平台 scope README、三份 source proof 的終端 seal／全部 members，以及另一 reviewer 已封存的 clock model review。未呼叫交付 main、compiler、host EXE 或 RV32；未寫入 D、未網路／硬體操作。

初版 helper 有兩個 gate 缺口：沒有明確要求三份來源 proof 已終端封存、沒有核舊 D numeric witness 的實際 hash。已先回報 parent，由 parent 修正；初版 SHA 與發現保留於 `preparation.json`。最終 helper SHA 為 `1ad007deb04e95bde18107c19a4db756390c900c7a10438d8f945d58f1c84923`，加入：

- `sealed_sources()`：每組只能有一份 terminal metadata；要求主 ledger 確實在完整 member 清單中，逐檔核 path confinement／size／hash。provider／rom 明確要求 `sealed=true`；IRQ 原 schema 沒有此欄位，因此核其明確 schema 與固定終端 SHA `a16e190226cac6538e28fd2fb2ccee93c403cd0048e0dffe8b615acce2811764`，沒有偽造預設 true。
- `verify_native_baseline()`：在 preflight 及 fresh host 後均核舊 D final receipt、原 fresh native receipt、實際 C／C++ object、numeric witness、ELF named UND、640 配置與 8107 RELA；不重編 native。

已親自從 **`C:/Users/locky`（非 W cwd）** 載入 helper 並呼叫只讀 `preflight()`，終端 exit0。獨立重算先前 guards／files union 加三份 metadata，共 **4,456** 個現有 D 檔案，全部 hash 符合；新 `experiments/tsl9-v4160-clock-contract` 與 `analysis/v4160-platform-contracts-2026-10-21` 目的地均不存在。交付 main 的 metadata 使用 exclusive-create，copy 前後檢不存在、path 侷限於 D 並逐檔 readback；本輪沒有任何 existing D 檔案的意圖更新。

原 D baseline final SHA 為 `564200247f8fbd45e527747b3f06eb1b73ac187829932b2628ecbae68941e4c9`。親自以獨立 ELF reader 核 C／C++ 原 native objects，仍同 SHA `65eb6581e6855ad15771fd3d0348c9d192de19253dbde46f94a7c3a962db03d7`，witness 同 SHA `06d6ebd4f3fd889d24248624ff6e7d7ab2927817dcc6e7c0730b8d768d196ed8`；31 個真 UND、640 配置／8107 RELA 均保留。

clock model 由獨立 `clock-model-review` 封存，review SHA `116ca1a4263c7e04b2257cb2d5b31e21993500802d5b8fd9c6ac7b5627b8ce33`、seal SHA `55993f995bca30a920dc81ca168ee3b432af684636ec3c201f3ddbd9d44f3511`。本次只核六份來源與兩份既有 host receipts／EXE hashes，未重跑行為測試；既有每語言結果為七組／36,602 項合成檢查。另親自解析兩份 RV32 ET_REL，named UND 為零，所有 strong／weak global definitions 恰為真 code FUNC `vc_init`／`vc_clock`。兩種語言的整個 object hash **不同**；helper 要求未來 D 每一種語言分別等於已審 W 對應物件，沒有要求兩種語言 byte-equal。

`reviewed_document_hashes` 固定 scope 與原 startup README、canonical obligations、三份 source ledger／seal／全部 members、clock review／seal／members，以及 helper 使用的 ELF parser source。三份來源 proof 的 unknown provider／ABI／physical memory／IRQ 結論未被交付 gate 改成已閉合。zero named UND 只屬本模組自己的間接 backend API 物件，不能代替原 clock／resident ABI，也不會減少 native31 義務。

交付 main 與 **D fresh host／cross compile 尚未在本審查執行**；最終目的地結果仍須由 parent 稍後執行 create-only 交付、每語言七組／36,602 項測試、同語言 RV32 hash 比對與 guard readback 取得。host EXE hash、RV32 object hash與原 BIN 是不同證據；沒有執行或模擬原／新 RV32，沒有產生可燒錄 BIN／OTA readiness。

只讀重播須從非 W cwd 執行：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B 'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/delivery-review/audit-delivery.py' --check
```

這是交付前快照，依賴新 D 目的地仍不存在。交付完成後該前置條件自然改變，不能把這份歷史 preflight 當作交付後 fresh receipt；既有 proof／review 的 W 路徑亦不宣稱搬移後直接可重跑。完成 seal／一次只讀重播後，本 scope 停止寫入。
