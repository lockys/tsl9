# R81 原始載體 coverage／provenance

有界結論：在此次指定的原始本機載體中，沒有確認可提供 Runtime 模型位址 `[0x1AC00,0x1AD10)` 的同一映像來源。缺口為 **272 bytes**；沒有新增資料、補零或借用其他型號。本檢查通過代表此範圍的取證一致，`target_ready` 仍為 `false`。

## 回應與抽取器

`carrier-evidence.json` 的 `images` 保存每份來源檔案的大小、SHA-256、頁數與檢查結果。獨立 host parser 重算全部 5 份 JSON，拒絕重複鍵／JSON 尾隨內容，檢查完整頁長、big-endian 序號及含序號整頁 sum16。四份既有 carrier 與由回應衍生的 bytes 逐 byte 相同。

| 原始來源組 | 回應頁數 | Transport | 去序號 payload | 移除量 |
|---|---:|---:|---:|---:|
| TSL9 BOOT | 12 | 12,312 | 12,288 | 24 |
| TSL9 Runtime | 20+20+20+15 = 75 | 76,950 | 76,800 | 150 |

Runtime payload SHA-256 為 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。四個 Runtime JSON 的 `PageCount=75`、`BytesCount=76950`、`PackSize=1026` 一致；每個 `hex[]` 元素恰有 2,052 hex chars。最後回應包含頁 60..74，沒有被忽略的較長末頁／額外陣列／未解析欄位。

靜態讀取 `apk-analysis/tsl9-server-current/verify-and-extract.mjs`，**未執行它**：

- L15–28：排序回應並要求起始頁連續。
- L30–50：hex 格式、固定長度、序號、checksum。
- L58–60：`expectedPage`、`PageCount`、`BytesCount` 及總頁長完全一致。
- L61–68：只移除各頁開頭 2 bytes，再加回序號作 byte-exact round-trip。
- L74–78 的 `.slice(0,180)` 僅限制字串報告長度，沒有裁切輸出 payload。
- L111–116 已明示 checksum 只證明完整性、版本關聯是推論、payload 不是確認的完整 flash dump。

因此未發現抽取器遺失尾端的證據；但服務回應自身的完整性不代表它包含實體 flash 全部內容。

## 基址與 coverage

基址依據是已保留的 `apk-analysis/tsl9-reconstruction-analysis/findings.md` L24–32：Runtime 向量 `0x1848C` 減去對應 stub 檔案 offset `0x1048C` 等於 `0x8000`，並與其他啟動指令地址計算交叉吻合。這是靜態分析模型，不是 MCU、實體 flash 或 hardware readback 證明。沒有用 r2 的 `-m` 設定本身證明基址，也沒有用相同 prefix 證明版本相同。

在這個已採用模型下：

- Runtime 檔案 `[0,0x12C00)` 對應模型 `[0x8000,0x1AC00)`。
- 缺少的模型 `[0x1AC00,0x1AD10)` 對應檔案 `[0x12C00,0x12D10)`，在所有上述 Runtime 回應／transport／payload 之外。
- BOOT 12,288 bytes 只支持模型 `[0x1000,0x4000)`；不能把保留 slot 延伸到 `0x8000` 當成已有資料，也不能當作 Runtime 尾端。

韌體回應沒有版本欄位。此次映像與 offered version 的對應仍是先前查詢 metadata 的推論，沒有把它冒充截圖 V4.1.60 或其他版本的來源。

## 其他原始載體

`TSL9-api-firmware.zip` 為 198,241 bytes，SHA-256 `fac183537106d94ebb843f9fb1e84f08ca78a7df6bbf9244ca1ef2e2f0724123`，與既有 `package-verification.json` 一致。16 members 均有目前原始資料夾內對應檔，大小／CRC 一致。local records 從 offset 0 連續到 central directory `197099`，central directory 到 `198219`，EOCD 到 EOF；沒有額外 prefix、gap、comment 或 trailing 區段。此次不重新解壓成員，沒有將 package 與其來源回應算成獨立韌體來源。這是已知封裝的 metadata／hash 核對，不是廠商簽章證明。

`TSL6-firmware-archive.zip` 9 members，SHA-256 `3aad1a80f76e2554dc65324869d6c27d0045772442f73b7c0cc8dc4ac9874b24`，同樣沒有額外結構區段。`tsl6-public-archive/original` 的 runtime manifest 與本機 transport hash／長度一致：72×1026 = 73,872 bytes，對應去序號長度為 73,728。它是明示 TSL6 的不同來源組，未當作 TSL9 或缺口的候選替代品；不保留其 identity 值。

原始 `TSL-electronic-module-1.2.7.apk` 只做 **1805 個 ZIP member 的名稱／大小／CRC inventory**，完整清單在 `apk-member-inventory.json`。寬鬆的 firmware/bin/hex/boot/ota 名稱篩選有 10 個結果，多數是 rotate／annotation／bootstrap 子字串；較嚴格篩選只出現 `DebugProbesKt.bin`（1,738 bytes）。另有一個 946,284-byte `.wxapkg` 成員。沒有讀取這些 member body，所以不能據名稱宣稱 APK 內完全沒有隱藏或巢狀韌體，也未取得可認定為這個 Runtime 缺口的來源。

`vendor-updater` 只讀既有 `artifact.json`、`pe-format.json`、`rea-pe-resource-evidence.json` 與 `selected-strings.json` metadata。其記錄的 x86 PE32 EXE 360,448 bytes，三個 resource descriptors 的 type IDs 為 3／14／16；選定字串 metadata 指向韌體取得功能，沒有已保留的同一 TSL9 尾端載體。此有限 metadata 不排除未檢視的 executable code/data 內容，沒有讀／執行 EXE，也沒有使用其 API。

## 缺少的條件與驗證

需要另有可合理連到**同一 Runtime** 的原始來源，且能涵蓋檔案 `[0x12C00,0x12D10)`；或獨立證明目前相關 mapping／4096-byte 任意 U8 domain 需要修正。現在沒有這些條件。不能以其他型號、相同字串／prefix、假設 erased-flash padding 或僅有地址常數代替。

沒有搜尋各輪 model-root／prior／export／build 副本作為獨立來源；沒有新 tail／ROM／BOOT／identity payload 選取、網路、原 extractor 執行、target 執行／模擬、compiler/native producer 或產品／舊 seal 變動。

從此資料夾執行 `python check-carriers.py` 可重算並唯讀驗證三份 evidence、來源 hashes 及封存 members。`source-inputs.json` 記錄 31 份輸入，APK 只記 metadata inventory，未 hash／讀取 member body。可追加的 R81 `SCOPE.md` 只固定最初 L1–47 `prefix_only`，沒有聲稱後續 scope 全檔不變。
