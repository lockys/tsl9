# OEM OTA 保留 resident：條件式離線稽核

## 證據與界限

* [BOOT 靜態契約](../../analysis/tsl9-ota-image-contract-2026-10-21/boot-contract/README.md)：留存 BOOT 等於 catalog ID2580（SHA-256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`）。其 GATT W 數值目的為 `0x08008000 + page*1024`，頁號 0..95，合計 `[0x08008000,0x08020000)`；逐頁四次 256-byte program。這是候選 BOOT 的靜態數值路徑，不是實體 Flash 映射或擦除範圍證明。metadata 寫入及其他路徑不能忽略。
* [映像地址稽核](../tsl9-image-address-audit/README.md)與[入口形狀](../tsl9-bounded-boot-shape/README.md)：ID2966 V4.1.60 為 75 頁，名目 APP `[0x8000,0x1ac00)`；reset 跳往 `0x40000`。這提供不重建 resident 的條件式設計方向，但數值地址與 `0x080...` 是否別名、寫入／擦除是否影響 resident 均未證；75 頁數值形狀不能證明實機保留。
* 保存的 BOOT 是 ID2580；ID2966 是另一個下載項目。repo 中前述文件未證明它們同時安裝或同板配對；不可把 catalog 名稱、共通版本標籤或入口形狀當配對證明。另見[OTA 契約](../../analysis/tsl9-ota-image-contract-2026-10-21/README.md)對 readback 和 E 的限制，以及[TX 候選記錄](../../artifacts/offline-images/ID2966-V4.1.60-tx-integrated/README.md)對既有使用者回報的限定。
* 欠缺版本及設備可溯源的 installed BOOT／resident、實體 alias 和 erase geometry、APP-to-resident ABI、metadata ownership、完整更新後啟動及復原證據。優先尋找已合法取得、同設備同版本的完整 Flash／BOOT／resident 與分區資料，再獨立核對上述契約；本次不操作真機。

## 重播

```sh
python -B -m unittest discover -s experiments/tsl9-ota-preservation-audit -v
python -B experiments/tsl9-ota-preservation-audit/check.py firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin
```

固定官方參考 hash；候選須為 76800 bytes。預設沒有被授權的變更範圍，也沒有宣稱已覆蓋區間：目前候選 93 個變更 bytes 全部在範圍外，覆蓋缺口為完整 76800 bytes，exit 2（條件不滿足）。exit 1 是輸入錯誤，exit 0 僅是使用者所提供假設下通過；永不代表 firmware ready。

可重複傳入 `--allow START:END` 宣告名目 APP 中容許的**差異**、`--covered START:END` 宣告已自行舉證的覆蓋區間（半開、整數可用 `0x`）；不得重疊或越界。工具只核算使用者聲稱，不驗證這些區間的來源、語意或 provenance；空缺不是自動填充。它比較完整檔案但不證明只寫入差異：OTA 傳輸頁面可能覆蓋未變更 bytes，擦除範圍更可能大於頁。不能以此檢查作刷寫准入、簽章／完整性判定或保留 resident 的物理證明。
