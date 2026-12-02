# Residual callbacks：獨立 actual ELF 整合審查

結果為 PASS，`blocking_findings=[]`。本審查親自解析實際 C11／C++17 object、數值 witness、符號、原始指令與 relocation records，沒有執行 producer、原始／重建 RV32、模擬器、網路或硬體。

權威 receipt 為 `experiments/tsl9-v4160-startup/build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json`，SHA-256 `be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29`。目前兩種語言的 object 同為 `65eb6581e6855ad15771fd3d0348c9d192de19253dbde46f94a7c3a962db03d7`，witness 同為 `06d6ebd4f3fd889d24248624ff6e7d7ab2927817dcc6e7c0730b8d768d196ed8`。

| 實查項目 | 結果 |
|---|---|
| 舊基線完整保留 | 638 個配置記錄、所有 section bytes／type／flags／alignment、829 個 allocated globals、4,477 個 full allocated locals 及其 section-relative metadata、8,083 筆 semantic RELA Counter |
| 新 code | `85C8..8614` 76B、`8B90..8C82` 242B，共 318B／109 instructions／24 direct-control RELA；逐指令 raw CFG 與 reachable sets 相符，無填洞 |
| 新符號 | 兩個實際 section-backed GLOBAL NOTYPE／size0／default visibility；未定義任何原 canonical，也未增加 RO、RAM view 或 code view |
| current 整體 | 640 配置、8,107 RELA、831 allocated globals、4,494 full allocated locals；70,764B code＋3,708B RO 的 actual witness 全部與原 BIN 相同，沒有 physical overlap |
| 來源／provider／UND | 舊 source 與 engine pins 保留；兩個外部 direct targets 具有真舊 code provider；原 31 個 default-visible NOTYPE0 UND 身份保留，strict link 仍失敗且不出 ELF |
| 表與 guard | 539 個正式 relative32、原 VA 固定表七項、18 個已知 computed dispatch sites 保留；原型別 data anchor、local read domains 與 GATT parser guards 在 current640 重新核對 |
| 實際負例 | C／C++ 各 12 個 actual mutated ELF，全部由本目錄獨立 predicate 拒絕，共 24 個 |

完整 relocation multiset 比較包含 type、source section／offset、目標原位址與 addend，不以 final bytes 代替 relocation 語意。full-local 比較保留重複／空名稱 SECTION records，允許的新增集合只來自新 module 與 `ld -r` 的兩筆 SECTION records。沒有把 section index 重新編號誤判為原 metadata 改變。

`current_anchor_ingress`、`local_read_domains`、`conditional_gatt_ingress` 三份證書均由本次 actual640 object／witness 重新產生並綁定 SHA。掃描涵蓋全 current code 的 direct、linear、實際 relocations、539 個 symbolic relative targets、32 個既有 self-PC／linked-return edges，以及七個原 VA 固定表 targets。新增 code 沒有 AUIPC 或新表；其 direct controls、四處間接 transfer、11 個 GP-relative instructions 都由原 bits 核對。新增三個 indirect calls、一個 indirect tail、三個 returns，故 whole-code counts 為 call288／tail76／return544。

兩個條件 callback 的接納來源仍是 `registration-contract/` 的獨立 frozen proof。`19DE0=[8B90,0,85C8]`、13B AD-like `19DEC`、`19DFC=[0,888C,0]` 的三個 canonical 仍真 UND；私人 storage 與候選 SDK 欄位不會關閉原 resident consumption／callback ABI。新 body 內兩個 handle stores 在 ordinary register context 下可定位到 GP+150／154；未知 callee effects、別名、傳入 event pointer、IRQ ordering，以及 GP+36 UUID pointer 的生命週期都未被排除。

驗證入口仍是明確的 GATT adapter；本輪 adapter bytes 與已審基線相同，兩次 partition 各維持新 10／繼承 1,068 筆 ADD/SUB records，原 frozen CLI 曾失敗的歷史證據未改。本輪亦獨立重算完整 8,107 筆 Counter 與 539 個 relative-word 語意。原 `1A58C` 七個 raw words 位於舊 191B OBJECT 的 offset69，不新增 storage 或 RELA，仍只證明原 VA placement，不能宣稱任意 relocation 安全。

`reviewed_document_hashes` 固定 ROOT README、RESIDUAL-CALLBACKS 與本輪 scope index；`reviewed_delivery_helper_hashes` 固定 stage／delivery helper。helper 與 reset host model 的獨立審查由另一 reviewer 負責，交付仍須等待其 gate 與目的地 fresh 驗證；本 native review 沒有執行 delivery main 或寫入 D。`preparation.json` 是收到 actual stage 前的歷史準備快照，`actual-input.json` 與 `review.json` 才記錄本輪 actual receipt。

只讀重播：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B './apk-analysis/tsl9-v4160-residual-image-2026-10-21/integration-review/review.py' --check
```

此入口只讀取原始／現有 artifact，並逐 byte 比對 review 與 seal members；共用的獨立 parser／guard helpers 及其 transitive hashes 已固定。W 絕對路徑快照並未改成可搬移的通用工具。所有結論均限 current-known ingress：任意 callback／raw unrecognized pointer、ROM／IRQ ABI、alias／memory mutation、實體晶片與 BLE OTA 接受仍未知，沒有產生可燒錄 BIN。
