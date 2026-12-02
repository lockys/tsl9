# V1.31 缺口：本機有界候選搜尋

針對 V1.31 稀疏 HEX 的 startup word-copy 來源缺口 `[0x6eb2c,0x6eb30)`，以同一絕對位址逐 byte 比較全部已記錄的 V1.31 位址交集；只有交集非空、全部相等且候選覆蓋四個缺口位址才算符合。缺席不是零或擦除值；不輸出缺口內容、不合併影像。

| 明確列入的本機檔案 | 交集 bytes | 不同 bytes | 缺口覆蓋 | 結果 |
|---|---:|---:|---|---|
| `analysis/wch-resident-candidate-2026-10-21/original-dec2023/wchble_rom.hex` | 191244 | 0 | 0/4 | 同 hash 的 V1.31 副本，無法補缺 |
| `analysis/wch-resident-candidate-2026-10-21/original/wchble_rom.hex` | 191244 | 186680 | 4/4 | V1.40，交集不符，不能用於補缺 |
| `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin` | 0 | 0 | 0/4 | 已有 BOOT，按既有分析基址 0 映射；零交集不是相符 |

執行 `python scripts/search_v131_gap.py` 可得各檔 hash、完整 mismatch 位址區間及覆蓋區間（半開），`python -m unittest discover -s tests -p test_search_v131_gap.py -v` 重現並測試 hash 拒絕、嚴格 parser 負例和比對條件。參考、候選和 parser 均固定 SHA-256；parser 拒絕 checksum、EOF、重疊等錯誤。此外 `discovered` 掃描 Git tracked 與未忽略的 untracked 普通 `.hex`／`.bin`，逐檔限制 2 MiB，對已讀檔案輸出 SHA-256 和 repo 相對路徑；忽略項、符號連結、壓縮檔不搜尋。HEX 僅按嚴格解析出的絕對位址比對；發現的 BIN 不猜基址；僅對下述明確封存的 map 驗證身份及映射，其餘列為 `unmapped_bin`，上表固定 hash 的 BOOT 映射仍是獨立的既有分析。依可靠度輸出：交集全相符且完整覆蓋缺口是候選（即使只有一 byte 交集也不證明來源）；交集相符但缺口不完整、零交集均不足；有差異則衝突；無映射、無效、超限或不可讀不予比對。路徑可能含私人資訊，公開前須審查。此為有界本機搜尋，不涵蓋 Git 忽略的檔案或 repo 外檔案；`download.hex` 是非 Intel HEX 的編碼文字，不當 Intel HEX 解析。兩份同 hash 檔案並非獨立證據。

## 解析與映射安全審閱

本次 Git 可見清單重跑中，原先 22 個 `invalid_hex` 全是 `firmware-downloads/legacy-options-2026-10-20/evidence/*/download.hex`，均不以 Intel HEX 的冒號開頭；它們是既有下載證據中的編碼文字，不能因嚴格 Intel parser 拒絕就斷言檔案無效。現在列 `noncanonical_or_non_intel_hex`；包括 BOM 等合法變體亦可能落在此類。以冒號開頭但不符合固定 parser 政策者列 `hex_rejected_by_strict_parser` 及原因，不宣稱所有 Intel HEX 變體均無效；例如重疊、空行與 start record 政策均可能比其他工具嚴格。

BIN 僅選用兩份固定 SHA-256 的 `analysis/wch-resident-candidate-2026-10-21/{carrier-dec2023,carrier}/source-map.json`，有界讀取並逐段檢查明確路徑、長度、SHA-256 和半開位址範圍；映射是各 map 對應的候選 carrier，不代表設備身份。重跑 82 個 BIN 中 34 個有明確映射：17 個交集一致但缺口不完整、16 個無交集、1 個交集衝突；其餘 48 個未映射，不推測基址。固定清單中 BOOT 基址零的獨立比較仍保留。結果依工作樹及 Git ignore 狀態而變，無完整缺口且交集一致的候選；逐段比較不將段合併、不補字。固定 map hash 不符會中止，檔案身份不符不比較。未列入的 manifest/map、壓縮檔及忽略項尚未確定，這不是完整來源盤點。

## APK BOOT 繼承映射

僅對 `apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin` 增加 `inherit`：以固定 ID2580 BOOT 的 12,288 bytes、SHA-256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb` 符合才繼承上述既有 base `0` 比較座標；同長錯 hash 也拒絕比較。此座標不是實測載入位址，也不新增身份認證或證明原機配對。此次重跑 Git 可見清單 107 個檔案：47 未映射、19 交集一致但缺口不完整、2 衝突、17 零交集、22 非 canonical／非 Intel HEX；APK BOOT 為零交集，缺口仍完全缺失，沒有完整缺口且交集一致的候選。數量依工作樹而變。

## 條件 build manifest 與 ELF 的精確證據

以本次 43 個未映射 BIN 為起點，選取 `candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.bin`。相鄰 `manifest.json` SHA-256 `077d8aa4dd4e356c5ead532e387203c07d95df8d847288d13439dd4bf3495b02` 明列成功的條件 build、base `0x8000`、end `0x1ac00`、長度 76800，並 pin BIN SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。相鄰 ELF SHA-256 `43466ef03bd09c9613ff4840684c502b11adc6d5cc9acbe8c8cd7e2d89567fc7`，ELF32 little-endian RISC-V executable，首個 PT_LOAD 的 file offset `0x1000`、physical/virtual address `0x8000`、filesz/memsz 76800，該段與整個 BIN 逐 byte 相等。這是 manifest 和 ELF 對同一 artifact 的交叉核對，不代表兩個獨立來源或原機載入證明。

掃描器只在 manifest 固定 hash 與欄位、BIN 長度及 hash 符合時採該比較座標；manifest 不存在則不加映射，存在但不符即中止。既有 identity inheritance 也讓另外三份完全同 hash／長度的 BIN 繼承該座標；不聲稱下載來源由此得到認證。本次 Git 可見清單共 107 項：39 未映射、22 零交集、22 交集一致但缺口不完整、2 衝突、22 非 canonical／非 Intel HEX。候選與 V1.31 位址零交集、缺口覆蓋 0/4，並未補足缺口。其他 39 個未推斷基址；忽略檔、壓縮檔及外部路徑不在搜尋範圍。上述 ELF 核對由測試另行執行，掃描器本身使用 pin 的 manifest 及 BIN，而非動態解析 ELF。

僅本機離線分析，無網路、設備、目標執行或燒錄；輸出不含 firmware bytes、裝置識別資訊或私人路徑以外的絕對路徑。檔案本身及其他 repo 證據未做全面隱私稽核，公開前仍須另行審核。結果不識別實機 resident，不證明 ABI 或可燒錄性。
