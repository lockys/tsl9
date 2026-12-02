# R82 APK 全成員與有限編碼內容核對

結果是**有界 negative**：在原 APK、完整解壓的 ZIP members、有效 wxapkg 索引 views、gzip decoded member，以及本輪限定的連續 hex／標準 base64 候選中，沒有找到四份已保留 TSL9 韌體的完整 bytes，亦沒有開頭或具辨識度 64-byte 視窗命中，因而沒有取得可合理連到同一 Runtime 的延伸來源。這不是所有自訂編碼／加密／壓縮內容都不存在的證明。`target_ready=false`，不改產品或 native source。

## 輸入與完整性

唯一 APK 為 `apk-analysis/TSL-electronic-module-1.2.7.apk`，48,067,278 bytes，SHA-256 `10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee`。checker 固定比對此來源 SHA，實際完整讀取 **1,805 個 ZIP member bodies、132,385,964 decoded bytes**，每個都檢查 ZIP CRC32 並保存 SHA-256、大小、名稱、local header 及 compressed range。最大成員 23,307,888 bytes；108 個 stored、1,697 個 deflate，全部 UTF-8 flags=2048，沒有加密 flag／data descriptor。原始 APK wire bytes 也作 raw pattern 搜尋，沒有只依名稱篩選。

四份參考來自 `apk-analysis/tsl9-server-current/`，size／SHA 均固定核對，詳細在 `summary.json.source_inputs` 與 `match-evidence.json.patterns`：

| 參考 | bytes | SHA-256 |
|---|---:|---|
| BOOT payload | 12,288 | `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb` |
| BOOT transport | 12,312 | `1c92aeec56a2322a6d082b02aeed345e9e777a1d961098abc80f6287be23ceda` |
| Runtime payload | 76,800 | `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc` |
| Runtime transport | 76,950 | `16c86c71f4ac93136adf6e79730486d9c528d1f10578327a249767e86d5cb6f7` |

四個參考是同一次已保留 API capture 的不同形態，沒有當成四個獨立來源。這次不把其他 rounds／model-root／build／export 副本作為韌體來源。

## wxapkg 格式與 view 重疊

APK 成員 `assets/SaaA_embed/release_2_wx64f19032ca1ea79e.wxapkg` 為 946,284 bytes，SHA-256 `6476a038c1861a431c5039b1644774cb60c338ce64ec64802955f069e19c37e3`。本輪從原始 APK 成員重新解析，沒有依賴先前解包副本。

- 14-byte header 的起訖 markers 為 BE／ED，reserved field=0。
- index length=2,697，body length=943,573；`14+2697+943573=946284`。
- index 從 14 到 2711，76 筆大端 name-length／UTF-8 name／offset／length 逐筆解析，恰好消耗完整 index。
- 每個 view 均位於 `[2711,946284)`；其 union 恰為 943,573 bytes，沒有 unindexed body gap。
- 76 個 entry **是 views，不能當成獨立內容來源**。view size 合計 1,664,795 bytes，其中存在 33 組包含式 overlap，涉及 `/app-service.js` 與 appservice／chunk views；沒有 crossing overlap。`container-ledger.json.overlap_pairs` 保存每對 indices、names 與共享實體區間。所有 view 都完整讀取／hash，重疊只影響計費和來源計數，沒有漏讀底層 bytes。

有效容器共三個：原 APK ZIP、上述 wxapkg 與下述 gzip；沒有找到另一個可驗證的巢狀 ZIP。原 ZIP member 的 decoded offset 不能直接當成壓縮載體的 physical offset；ledger 分開保存 compressed interval、decoded origin、wxapkg plaintext index interval。

## 比對方式與結果

每個 body 都搜尋完整四份參考、head64、tail64，以及分別從頭／尾往內找第一個至少含 **16 種 byte** 的 64-byte 視窗。所有 pattern 都附長度、原參考 offset、SHA-256、distinct-byte count 及 Shannon entropy。相同 pattern bytes 合併成同一 pattern、保留多個 roles，不視為多次獨立佐證。

| 參考形式 | 具辨識度 head64 offset | 具辨識度 tail64 offset |
|---|---:|---:|
| BOOT payload | 101 | 11,980 |
| BOOT transport | 103 | 12,004 |
| Runtime payload | 85 | 75,849 |
| Runtime transport | 87 | 75,999 |

這些視窗各有 16 種 byte，entropy 約 2.24–3.21 bits/byte；仍只是候選 fingerprint，不能直接證明版本。checker 在任何非 uniform 命中時會計算對齊後**整個可用 overlap** 的相等性、第一個 mismatch、完整參考是否被涵蓋、末端後有多少 bytes。只有完整 Runtime payload 相等且後續至少有 272 bytes，才會建立需另行審閱的延伸候選 metadata；沒有任一命中走到這個條件。

限定編碼搜尋是 maximal contiguous ASCII hex tokens（至少 128 chars，允許兩個 nibble phase）與 canonical standard-base64 tokens（至少 86 chars，正確 padding 或無 padding）。共得到 **1,157 個有效 decoded candidates**：58 hex、1,099 base64，共 946,566 bytes；另有 2,107 個候選不符合支援格式而拒絕。候選只保留來源 node／byte interval、編碼、decoded size／SHA、offset mapping 與比對結果，**沒有保存 decoded raw bytes、原碼或秘密值**。沒有遞迴嘗試任意文字轉換。

搜尋結果：

- 四份完整參考：raw 與 decoded candidates 命中均為 0。
- head64 及具辨識度 head／tail 視窗：命中 0，完整 overlap 候選 0。
- 四份 tail64 完全相同且只有一種 byte、entropy=0，僅屬 padding。29 筆 source-view match records 合計 628,822 個 overlapping 起點，壓縮成 **768 組 inclusive offset-runs** 完整記錄，沒有逐 offset 膨脹，也沒有把它們算成韌體或版本證據。

本輪讀取與 decoded-view 計費共 **135,091,976 bytes**，小於 256 MiB；1882 個 body nodes（1805 ZIP＋76 wxapkg views＋1 gzip member），小於 10,000；最大 body 小於 64 MiB，最大實際 member 深度 2（上限 3）。沒有因預算跳過的 record。view 合計 bytes 包含索引 overlap 與各 encoded views，因此不能當作新增獨立來源的大小。

## 具體未知與停止邊界

所有 body bytes 都已做本輪 patterns 搜尋，但沒有執行／語意解碼 DEX、39 個 ELF、WebAssembly、Android binary XML／resource table、音訊／影像等程式或資源。其分類、數量、bytes 在 `summary.json.body_types`，每筆來源在 `member-ledger.json`。

gzip member `okhttp3/internal/publicsuffix/publicsuffixes.gz` 為 34,000 bytes，SHA-256 `be8da686d208b34e4b3f0bf90aa2e0b7638295641132c3f0caa81b03499032ff`。checker 實際解析 header `[0,10)`、raw-deflate `[10,33992)`、trailer `[33992,34000)`，完整解出 **94,651 bytes**，SHA-256 `d818c29ce5a385b13fa5909ce988c521442f9636ce9c96867f093aa0c7a5d6aa`；CRC32 `af103c20` 與 ISIZE=94651 均通過。解碼時 `zlib.decompress(..., max_length=allowed+1)` 的 allowed 取單檔／全局剩餘預算，超額即停止；不以不可信的 ISIZE 決定 allocation。逐 member 支援 concatenated gzip 並驗 trailer；本檔只有一個 member，沒有 trailing data。解碼結果同樣搜尋 raw／hex／base64，無非 padding 命中，沒有保存 inner raw bytes。檔名本身不當作 inner semantics 證據。

其他 opaque/custom body 還包含 `.dat`、`.fpiib`、`.fpcssb`、Kotlin metadata 等；raw pattern negative 不等於這些格式的所有變換都不存在相關資料。

未窮盡 whitespace-wrapped／串接字串、URL-safe base64、UTF-16、XOR／自訂編碼、加密、其他壓縮流或大 blob 內任意 archive carving。有效 ZIP／wxapkg 只在完整 body 可驗證時採用。這些限制不應被「無預算 skip」掩蓋；支援範圍完整與語意全知是不同層級。

即使日後得到完全相同 bytes，也還需要來源／版本關聯與實體 mapping 證據，不能直接推成相同硬體、可執行 ROM 或可燒錄映像。本輪沒有提供 Runtime 模型 `[0x1AC00,0x1AD10)` 的新 272-byte provider，也沒有改動任何產品／舊 seal。

## 產物與重算

`check-apk-content.py` 僅用 Python standard library，讀取固定原 APK、四份參考及 R82 SCOPE；不抽出 member body 到磁碟，不執行 target、編譯、連網或安裝套件。

- `member-ledger.json`：全部 1882 bodies 的 name／size／SHA／CRC／來源位置。
- `container-ledger.json`：ZIP headers/ranges、wxapkg header/index/overlap 與 gzip header/deflate/trailer/CRC/ISIZE validation。
- `encoded-candidates.json`：候選來源 offsets／hash／size／encoding，以及拒絕／skip metadata。
- `match-evidence.json`：13 個去重 patterns、完整 offset-runs、overlap 比較結果。
- `summary.json`：來源 hashes、完整性／預算／counts 與 unknowns。

在原 workspace 的本資料夾執行 `python check-apk-content.py` 會完整重算並唯讀比較 evidence；封存前 `--write` 只重建本資料夾的五份 evidence JSON，已有 final audit 時禁止 `--write`。

封裝複本不會包含原 APK／BIN。從指定 D 複本重算時，必須明確指定既有原 workspace；checker 不會搜尋磁碟或複製原始資料，所有 size／SHA／budget assertions 仍相同，報告應 byte-exact 一致：

```powershell
python "C:\Users\locky\Documents\projects\re-tsl9\analysis\round82\independent-apk-content\check-apk-content.py" --workspace "C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea"
```

輸入與完整性已交 parent 審閱，parent 亦獨立核對 wxapkg index／33 組 overlaps 與 gzip 解碼 hash／CRC／ISIZE 後封存。`final-audit.json` 是封存狀態與 member hashes 的依據；分析完成不表示目標韌體已完成。
