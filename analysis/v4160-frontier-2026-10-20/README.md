# ID2966 direct frontier：盤點、數值觀察與十個本體

- `inventory/`：78個直接入口的有界CFG、raw bits、r2與區段重疊盤點；61個連續候選，其餘17項的holes／外出edge保持明示。
- `hardware-observations/`：十個高位入口的數值操作、ROM slots及caller證據；不是SKU、周邊或動態行為證明。
- `native/`：十個本體／762B的C11／C++17元件、語意重定位、原位byte witness與standalone負例。
- `integration-review/`：以實際ELF、原始bits及前一materialized artifact作獨立審查；以`review.json`／`final-audit.json`為準。

來源僅ID2966／伺服器標籤V4.1.60，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，不填補其他版本的尾段。原型、ROM ABI、硬體相容性與OTA仍未知。沒有執行／模擬RV32、網路或刷寫；沒有可燒錄BIN。

本輪程式與完整限制見 `../../experiments/tsl9-v4160-startup/FRONTIER.md`。D交付後，`destination-verification.json`記錄fresh建置、所有原始檔案保留及actual merged／witness hash讀回；在該收據存在並通過前不宣稱交付完成。
