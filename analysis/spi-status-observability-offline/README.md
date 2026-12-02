# SPI 狀態判斷的可觀測性：離線有限域核對

原廠 CH32V20x Flash 原始檔本次未找到，不能以舊摘要當作原廠來源。查過專案樹（包括忽略的 build）、`firmware-downloads`、`apk-analysis`、相關既有實驗及 Downloads；`Documents`／`Tools` 的廣域搜尋超時，因此不能聲稱整台機器沒有。專案下載 zip 是 TSL firmware 選項，非已確認的 SDK。舊紀錄指向的 `apk-analysis/tsl9-function-hardware/hardware` 不存在。本次沒有原廠 fast erase 的一手重驗。

作為可推進的另一項實體介面契約，固定 ID2966 V4.1.60 三個原始指令窗口：transfer `0x16896..0x168de`、三次 transfer wrapper `0x16994..0x169dc`、消費者 `0x16e0c..0x16e88`。位址採分析座標，檔案 offset 為 address - `0x8000`。靜態讀法是 transfer 逾時回傳零、正常回傳資料低 byte；wrapper 只返回第三次結果；消費者比較 `(byte & 0xe0) == 0x80`。檢查器固定窗口 hash 並拒絕各自截斷及首位元變動；這不重新解碼指令，語意仍須獨立反組譯確認。

在這些靜態讀法及正常呼叫返回前提下，窮舉所有 256 個第三 byte，僅 `0x80..0x9f` 通過；第三次 timeout 回傳 0 不通過。但成功收到零與 timeout 回傳零無法由回傳值區別。模型亦窮舉前兩次是否 timeout：因 wrapper 不返回那兩次結果，單憑最後比較通過無法推論前兩次成功。模型不模擬 SPI 或宣稱硬體實際會在先前 timeout 後返回指定第三 byte；設備狀態、晶片選取與後續重試均可能限制實際情況。

執行 `python -B analysis/spi-status-observability-offline/check.py`。另可執行 `python -B analysis/boot2580-erase-sdk-comparison/check.py`：未提供固定 hash 的 SDK 時明確報告未獨立重查；`python -B analysis/boot2580-w-erase-2026-11-01/check.py` 重驗 BOOT 固定指令 bytes 和負測。以上均不連接設備、不刷寫、不執行 target，不能證明實機配置、時序或 flash 幾何。
