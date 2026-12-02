# R78 原機 BIN 尚未通過的條件

已確認：C/C++ 新查表與記憶體實驗可靜態編譯，保留既有618個函式本體與4591條重定位；初始化136B僅配置一次。來源V4.1.00，沒有執行或模擬RV32指令，沒有硬體驗證。

| 尚未解析符號 | 已知證據與缺口 |
| --- | --- |
| `__tsl9_ble_const_19a78` | 原始參照仍在；資料用途／必要結構尚未完成可用的provider證明 |
| `__tsl9_ble_event_ro_1a2d0` | 呼叫ROM時raw count為6，但單位／讀取extent／持有規則未知；不能以假設1572B直接供應 |
| `__tsl9_ble_event_ro_1a300` | BLE event資料參照仍未完成可用provider證明 |
| `__tsl9_ble_event_ro_1a30c` | BLE event資料參照仍未完成可用provider證明 |
| `__tsl9_ble_service_callbacks` | 19A94服務callbacks的用途／callback ABI仍需證據 |
| `__tsl9_opaque_address_19d10` | raw row0..255與counter0..15需4096B，artifact缺尾端272B；不可補造 |
| `__tsl9_rom_entry` | 40000只確認原始跳轉意圖，resident ROM實體版本／完整內容／ABI與可呼叫性未證明 |
| `__tsl9_stack_top` | 20010000只確認原始SP設定意圖，實際RAM／IRQ／stack配置未證明 |

嚴格最終連結實際對這8項全部報undefined並失敗。ET_REL視窗、規劃位址與ASSERT不能證明最終VMA/LMA、啟動可執行性或可燒錄性。

資料供應之外還需證明：實體MCU／PCB／晶振、缺少的0000..0FFF根啟動、原BOOT與常駐庫身分、RAM0/4/8角色、中斷與stack配置、完整Flash/RAM連結配置、原OTA容器／驗證／跳轉與失敗恢復契約。使用者先前硬體識別問題仍未有可用答案，沒有假設目前手上的TSL9就是某份公開開發板。

下一輪可繼續離線追查有限BLE資料與descriptor證據、整理callback ABI的已知與未知。任何未知範圍仍保留真實UND，不以固定值或放寬錯誤條件替代；新增原資料切片前仍需明確有限範圍。本輪不操作硬體、不經藍牙上傳、不產生宣稱可用的假BIN。
