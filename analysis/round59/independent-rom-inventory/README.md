# R59 本機公開 ROM 證據盤點

這是離線靜態 inventory；沒有下載、安裝、Git／設定／記憶修改、硬體操作或 firmware 執行／模擬。沒有新增 TSL9 原 firmware code/data 讀取，也沒有重跑會連網的舊 `public-source.py`。所有輸出限於本目錄。

## 本機實際有什麼

已確認資料位於 `ninth-round/rom/official-*.json`，並非 `ninth-round` 根目錄。`inventory.py` 先對 function-hardware subtree做限定檔名盤點；`workspace-filename-check.json` 另保留一次 workspace filename-only補查，明確排除 model-root、native/build、exports、worker/snapshot與私人設定目錄。兩次只找到 `hardware/wchble_rom.h` 及 `ninth-round/rom/official-hex.json`，沒有符合條件的獨立 `.hex/.a/.elf`。這是有列明globs與排除範圍的negative，不能擴稱整台電腦或archive內都不存在。

| 既存資料 | 實際保留內容 | 能支持的結論 |
|---|---|---|
| `hardware/wchble_rom.h` | 完整243882B公開V1.40 header | 公開ABI宣告，沒有ROM執行碼 |
| `rom/official-header.json` | 公開V1.30 header的選取宣告 | 型別／slot參考，沒有物理ROM身分 |
| `rom/official-examples.json` | MCU、linker、startup、scheduler的逐行片段 | 公開source機制；不是native ROM image |
| `rom/official-metadata.json` | URL、commit、size、rawSHA與Git tree metadata | `libwchble.a` 存在於公開tree，不證明本機archive存在 |
| `rom/official-hex.json` | 解析摘要、table words、短target prefixes、reset prefix及version text | 確實有部分raw public ROM bytes；不是完整HEX或完整functions |
| `rom/public-source.py` | 舊擷取器原始碼 | 能追溯上述JSON怎麼產生；本輪只讀、不執行 |

`inventory-evidence.json` 保存六個實際本機input的size/SHA。原公開HEX來源：

`https://raw.githubusercontent.com/openwch/ch32v20x/64be9554615df522899579633530fd234d685682/EVT/EXAM/BLE/LIB/wchble_rom.hex`

舊metadata宣告原檔525136B、raw SHA256 `42766be9b9aea7a819b61ee6bdb6c49c47838b2177947a460364888c4b621c57`。這不是本輪對完整原HEX重新雜湊的結果。先前解析記錄11949 records、checksum failure0、overlap mismatch0、190864 mapped bytes、17 spans；本輪只能檢查摘要算術及保留片段，無法重做完整HEX checksum。

公開tree中的 `libwchble.a` 是1214712B、Git blob `00ce15574613ba7b0f0f35768ce358e1dba40990`。metadata明載 `binary not fetched or linked`。`public-source.py` L1..4亦寫明archive未下載、HEX只在memory解析而不保存binary。不得把這個blob ID或download URL當本機archive bytes。

## 實際保留的bytes與缺口

`official-hex.json` 現在含54個4B header/table words、46個16B target-prefix、16B reset-prefix、22B version文字，共102片段、990 bytes計入重複；逐位址合併後為966 bytes，重疊一致。沒有從metadata span SHA推造任何未保留byte。部分prefix是版本文字等data；966不能叫作966B可執行code，更不能當作完整190864B ROM。

reset第一條4B由有限RV32 JAL解碼器核對為 `JAL x0`，位址 `0x40000`、signed displacement187652，目的地 `0x6DD04`。該目的地連前4 bytes都不在保留片段；所以這條線在handoff入口後立即缺證。三個host sanity案例只核JAL opcode、rd與immediate算術，並未執行任何firmware。

公開version文字為 `CH32V20x_BLE_LIB_V1.30`。先前保留的prefix比較結果僅能說21B字串與V1.3 prefix相符，不能建立TSL9 resident ROM完整身分，也不能推定其他版本相容。

## RAM0／4／8的population是否已建立

**尚未建立。** 公開header的RAMJT宏給出index0/1/2對應RAM0/4/8的宣告。既存公開 `MCU.c` 在 `WCHBLE_Init` L89把RAMJT2所讀的LLE pointer快取到global；L151才BLE_LibInit、L158/159才enable BB/LLE IRQ。公開scheduler L90..92再從該global load→indirect call。這是consumer/cache機制，並未證明最早誰填入RAM0／4／8。

R58父方已重建的HAL pointer cache writer是另一條original/native evidence；本包不讀或重做它。它同樣不能憑空提供RAM8中pointer的實際值，或延伸成resident ROM writer證明。完整public-ROM reset initializer在 `0x6DD04` 處沒有本機bytes，其他retained prefixes也沒有形成可閉合的writer→RAMJT→consumer契約。本結論是coverage不足，並非全ROM「不存在writer」的全域negative。

## 最小下一份證據

1. 若合法取得該精確public revision的完整本地HEX，先驗完整rawSHA／record checksum，再只看 `0x6DD04` 起64B code及其明確直接後繼，找RAMJT初始化機制；當前沒有取得或下載。即使找到，也仍只是public reference。
2. 要與實際硬體連結，仍需獨立的resident-ROM身分證據，例如授權取得的對應ROM範圍fingerprint／官方exact revision mapping；版本prefix或推測晶片型號都不足。
3. 若未來另有明確硬體授權，最小lifecycle witness應只記RAM0/4/8 pointer值、GP384 cache與相關PC／事件順序：handoff前後、HAL cache前後、IRQ enable前後。應排除UID、憑證與其他RAM資料。這只是建議的證據schema，本輪沒有做硬體操作。

目前R58產品manifest只做metadata guard，不fullhash產品：325 members／228 inputs，SHA `f34d813aca3ef6226fca87542d2b46dffae5534c829179e9da123872c7e3fa45`。不把公開資料盤點宣稱為可燒錄、啟動或OTA成功。
