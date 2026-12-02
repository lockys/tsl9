# R82 既有原始載體內容查核

目標仍是原硬體可啟動且相容原藍牙 OTA 的 C/C++ BIN；沒有通過實體、ROM、記憶體、IRQ、啟動與 OTA gates 前，不產出或宣稱可燒錄檔。

R81 是前一個有進展的 goal turn：實際指定目錄的 C/C++ 編譯與完整回讀成功，唯一新 address-only binding 是原 SP 數值 0x20010000；remaining memory UND 為 2。R82 不以修改驗證器或偽造 ROM/data provider 消除它們。

本輪唯讀輸入只限現有原始載體與其既有證據：

- APK `apk-analysis/TSL-electronic-module-1.2.7.apk`，48067278 bytes，SHA256 `10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee`。
- 更新器 `apk-analysis/vendor-updater/ffkjFirmwareUpdate-v3.0.exe`，360448 bytes，SHA256 `b20ecb9524db1414b9ad2834c3b1df44a9dcfda6150b69662718a7215b3662f4`。
- 原始 TSL9 payload/transport、R81 原始載體與 reset 證據；不得將 model-root/build/export/prior 副本算成獨立來源。

問題一：完整讀取 APK 各 ZIP member body，並解析格式有效的內嵌 wxapkg／ZIP 成員；是否包含可連到同一 Runtime 的原始韌體或其延伸片段？比較必須保留 member 名稱、大小、SHA256、局部 offset、使用的模式長度及完整比較結果。名稱／字串／短 prefix 命中只可作候選，不能當同版或實體 mapping 證明。未解析加密、壓縮或自訂封裝必須明列 unknown，不能宣稱全局不存在。

問題二：格式化解析更新器 PE headers、sections、resource、overlay 與選定靜態內容；是否有原始 Runtime、BOOT、韌體取得邏輯或硬體／ROM 身分線索？不執行 EXE、不呼叫其 API，不輸出可用憑證／個人識別資料。可記 API 名稱／資料欄位及來源位置，不可使用秘密值。相似字串及公開 SDK 候選不提升為原硬體證明。

解析預算：APK 根成員單一不超過 64 MiB，總 decoded bodies 不超過 256 MiB，最多 10000 子成員、巢狀深度 3。超過預算時明列未涵蓋範圍；禁止無限制遞迴。wxapkg 必須驗證 header、index、offset、length 與 body 邊界後才採用。更新器只查指定 360448-byte 檔案與既有 metadata。

兩個獨立 worker 僅分別寫入本輪 `independent-apk-content` 與 `independent-updater-content`；parent 先唯讀核對既有產品與整理最終需求／證據 gaps。worker 各附可重算的純本機 checker、完整 source hashes、結果與限制；資料與程式不得上傳。

禁止網路、套件安裝、API、識別資料外傳、驗證繞過、目標執行／模擬、BLE/CAN/UART/SPI/Flash，以及原始載體、舊 seal、舊 producer、產品來源或安全規範修改。不新增假資料、ROM 函式、Flash padding 或其他型號 bytes。

若只有分析證據進展，維持產品 R81 的 480 檔／292 inputs 清單，不為了輪次製造 C/C++ 行為變更；將新分析與重算指令封存於指定 re-tsl9 的 analysis/round82，保留舊檔。硬體照片／型號／原始 ROM 或 flash 證據仍依既有 R69 待回覆項目，不重複索取。
