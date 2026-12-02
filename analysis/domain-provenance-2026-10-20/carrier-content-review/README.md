# 原始載體內容檢查：有界結果

已實際讀取原APK全部1805個成員body、其中wxapkg的76個原始成員view、原更新器EXE及可辨識的巢狀／文字編碼候選。**在本次明訂的來源、編碼與解析範圍內，沒有找到原ID2581 Runtime的長anchor命中，也沒有找到可關聯至它的缺失272B來源。**這不是「所有位置均不存在」的證明，未解析範圍列於下方。

`review-carriers.py`可重算，兩次執行均exit0。完整檔案body雜湊、來源鏈、解碼候選、unknown與上限都在`carrier-content-audit.json`。所有操作均為本機資料處理；未執行APK、EXE、韌體、模擬器或網路操作，未落地解壓成員，也未修改原始來源。

## 來源身分與上限

| 原始來源 | 大小 | SHA256 |
|---|---:|---|
| TSL-electronic-module-1.2.7.apk | 48067278 | `10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee` |
| release_2_wx64f19032ca1ea79e.wxapkg | 946284 | `6476a038c1861a431c5039b1644774cb60c338ce64ec64802955f069e19c37e3` |
| ffkjFirmwareUpdate-v3.0.exe | 360448 | `b20ecb9524db1414b9ad2834c3b1df44a9dcfda6150b69662718a7215b3662f4` |

開始解析前先核對上述大小與完整SHA256。限制為單一body64MiB、全程materialized bytes512MiB、巢狀深度3、body records10000；每body最多128個長文字解碼候選、每種嵌入格式signature最多8個候選。上限內只使用ZIP、已知BE/ED wxapkg、gzip、xz、bzip2、zlib與嚴格hex/base64解析器，不載入目標程式。

原Runtime僅作比對參考：76800B，SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。沒有把此參考、其他版本韌體、`model-root`、`prior-product`或export複製品當成新來源。

## 實際覆蓋

- APK的1805個file members全部讀取、CRC／長度檢查成功，總body bytes為132385964；最大member23307888B。沒有ZIP成員因上限、加密或讀取錯誤被略過。
- 獨立保存的wxapkg與APK內原member直接逐byte相同；既有unpack的76個檔案也逐byte對回wxapkg原offset，並核對原紀錄hash。它們是同一載體的views，不是獨立新來源。
- wxapkg index完整解析，原body沒有未覆蓋bytes。重算有33次view overlap、721222B共享view bytes；這是容器共享配置，不是新的韌體區段。
- 全程2055個body records、1898個不同body digests，總materialized186103487B。實際解析並搜索1個gzip輸出、2個hex文字解碼輸出、164個base64文字解碼輸出；文字候選不因可解碼就被當成韌體。
- 單body、總量、body數及文字／嵌入候選數限制都未觸發。唯一深度停止是depth3的WOFF2候選；其原始bytes仍先完成長pattern搜索。

## 判定方法

從原Runtime選8個256B anchors，file offsets為`0x180,0x2180,0x4180,0x8180,0xC180,0x10180,0x11D10,0x12180`。每個anchor在原Runtime恰出現一次，且至少含24種不同byte值，並涵蓋程式與目標讀域已知部分。沒有使用8B短片段或單一字串認定同一影像。

每個已讀body搜索208個長patterns，包含原bytes、官方固定XOR-B7表示、hex大小寫、標準與URL-safe base64，以及這些文字表示的UTF16LE／BE形式。base64 anchor從完整canonical encoding的相應位置取得，避免獨立編碼切片造成3-byte對齊錯誤。另找足夠長的ASCII hex/base64 run，先去空白再嚴格解碼，並對解碼結果再次搜索。**全部anchor hit records為0**，因此沒有需進一步以完整76800B比對裁定的候選。

## 殘餘unknown與結論界線

保留550筆明確unknown：545個壓縮媒體內容（540 PNG、3 GIF、2 JPEG）只搜索了原carrier bytes，未解碼媒體內部語意payload；4個非零offset壓縮signature候選無法被對應parser驗證（2 bzip2、1 xz、1 gzip）；另1個WOFF2在深度上限停止。JSON保留每項原來源、大小與原因。

其他未知包括自訂壓縮／加密、目標程式計算後才形成的資料、分割或重排載體、escaped code arrays、未辨識的嵌入格式。UTF16形式只做連續長pattern搜索，空白正規化僅限ASCII；嵌入zlib只在body起點辨識，未窮舉native資料中每個可能的zlib offset。上述邊界不能被零命中結果抹去。

原缺失272B本身沒有已知內容或hash，不能單獨搜索後宣稱找到；必須先有同一影像及上下文的可靠關聯證據。本次沒有取得這種關聯，也沒有產生新的原4096B讀域provider。這一輪把指定APK／wxapkg／EXE的metadata-only範圍推進到實際body與可辨識候選內容檢查，**沒有關閉未知編碼或媒體內部載體的所有可能性**。不補零、不借其他版本tail，`target_ready=false`、`ota_verified=false`。
