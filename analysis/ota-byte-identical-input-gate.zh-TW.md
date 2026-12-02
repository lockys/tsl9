# Byte-identical APP 的 OTA 離線輸入門檻

**此工具不是燒錄許可。** 它只接受本機固定的 ID2580 BOOT、ID2966 V4.1.60 APP 參考、與該參考逐 byte 相等的替代檔、指定的 WCH resident 候選。PASS 不表示這些內容來自同一台設備，亦不表示設備可更新或可復原。沒有連線、讀取或寫入設備。

## 依賴與本機契約

* BOOT 為 12,288 bytes，SHA-256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`；分析 base `0x1000`，header offset `0x38` LE32 為 `0x1000`，入口 JAL 至 `0x2bd8`。只含 `[0x1000,0x4000)`；root 和 metadata 不在檔內。這是資料定位的交叉證據，非硬體測量。[BOOT 證據](v4160-ota-handoff-2026-10-21/boot-acceptance/README.md)。
* APP 參考為 76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，分析 base `0x8000`；入口 JAL 至 `0x186aa`，header offset `0x38` 為 `0x8000`、offset `0x40` 為 `0x18738`。替代檔必須全檔相等，不能只比較 header、局部 CODE 或 checksum。[原始 layout](tsl9-ota-image-contract-2026-10-21/native-image-review/README.md)。
* APP 間接依賴 resident API slots；此工具要求 SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22` 的候選 bytes，另核對 `0x40048=0x2000039c`、`0x4004c=0x20000332`、`0x40080=0x43c4e`。這只識別候選及少數 slot，**不是完整依賴清單，也不是 installed ROM 身分或 ABI 的證據**；實際功能還依賴 RAM、初始化、IRQ、其他 slot 與外部服務。[APP slot 分析](../experiments/tsl9-original-APP-task-binding/README.md)。
* 將相同 APP 合成 75 個 BE16 index + 1024-byte 頁，總 76,950 bytes，加總 mod 65536 為 31872；頁索引 0..74 在所選 BOOT W 的 0..95 數值 guard 中。此為合成，不是 ID2966 伺服器 PageCount/BytesCount/CheckCode 擷取，也不是 APK 執行。原 APK 依賴伺服器的頁資料與 metadata、PackSize/PageSize guard、UID、回覆及 BLE；[具體行為和弱回覆驗證](tsl9-ota-image-contract-2026-10-21/apk-contract/README.md)。加總不是簽章或強完整性檢查。

## 失敗封鎖與仍未解除的封鎖

缺檔、長度或固定 digest 不符、任何替代 APP byte 不同、header/slot shape 不符均非零退出；不自動修補，不提供覆寫或豁免。PIN 是本地基準，不認證供應商來源。即使輸入門檻通過，仍須封鎖實機刷寫決策：installed BOOT/root/resident 身分與 pairing、實際 Flash alias/容量和分區、UID/mode 與 metadata 持久化、真實 server 資料及傳輸、全頁完整讀回、重啟、斷電與復原均未知。BOOT W 的逐頁比較、E 排程與一般 startup 首 byte guard 均不足以證明整體成功；E 路徑可繞過該 startup guard。[有限路徑](ota-integrity-local-replay/README.md)。

## 執行

在 repo 根目錄，明確提供四份檔案，替代檔不得自動選取：

```sh
python -B scripts/check-ota-byte-identical-offline.py --boot apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --replacement PATH_TO_REPLACEMENT --resident analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin
python -B -m unittest discover -s tests -p test_ota_byte_identical_offline.py -v
```

正例用參考檔自身，不聲稱現有候選 byte-identical；負例涵蓋四輸入分別截斷與變更、缺檔、加總碰撞及入口 JAL 寫入連結暫存器。工具不輸出映像、不操作硬體；退出 0 僅表示上述**離線輸入**通過。

## 獨立審查界線

上述執行命令的來源是使用者提供的路徑，程式並不尋找或建置產物；四個 pin 是程式內的本地常數，不是來源簽章。實測保存的 `artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin` SHA-256 為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`，作 replacement 被拒；本次未重新建置，不能推論其他或未來產物。測試缺少此檔亦會失敗。

原 CLI 讀取後比較的是記憶體中的 bytes；成功不鎖定路徑，也不產生不可變的核驗產物。若檔案在讀取後被替換，後續重新開啟路徑可能取得不同資料（TOCTOU）；本工具不能授權後續使用，消費端必須對實際使用的同一份 bytes 自行驗證並維持隔離。獨立 API `scripts/ota_verified_bytes_offline.py` 的 `verify_and_read(boot, reference, replacement, resident)` 將四個路徑各讀一次，驗證同一批快照後只回傳不可變的 replacement `bytes`；失敗時拋出例外、不回傳 bytes。消費端必須直接使用回傳 bytes，不能重開路徑；此 API 未接正式 updater，也不是授權。可用 `python -B -m unittest discover -s tests -p test_ota_verified_bytes_offline.py -v` 執行離線測試。各檔不是原子快照，亦不證明彼此來源或設備配對。入口 shape 現明確要求 JAL x0，先前只檢查 opcode 和目標，會把寫入 ra 的 JAL 誤認為相同入口形狀；完整 digest pin 原本仍會阻擋這類 BOOT/APP 變異。
