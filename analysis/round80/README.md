# R80 BLE 比較資料視窗的 C/C++ 重建

本輪實際補入原始資料差集52B（48B＋4B），以13個既有輸入葉區塊及兩個gap，單次合成2204B RO union；保留原2152B與唯一136B initializer。提供1572B有條件的byte view，memory未解析相依4→3；仍無可經原藍牙OTA燒錄的BIN。

來源11EB4初始化k=0，11F22唯一回邊前加1，11F26對4比較；LBU值保持任意0..255，不能猜成正常狀態0或1。11F04的k+128路徑直接離開此迴圈，不混入回邊。在正常call-return／callee-save與候選byte-count／不超讀模型下，最大起始位移為1566，加count6，形成 `[1A2D0,1A8F4)` 的1572B視窗。公開候選header僅定義長度為uint32_t，沒有直接證明單位或overread界限；**此範圍不能當實體ROM讀域或原始物件大小證明**。

C與C++離線編譯均通過：platform `7471787af802e76ae5aa9e92fcfc80a275e599fafc30539ee7fb40a40d17aab0`，memory `32f5a12ed33ecae7068b816d3363dd3ff92e26f908df13b0ab326ccd40e4e96e`。771個FUNC、5654條重定位保持，RO4685B、668個memory配置區塊。新增單元沒有程式或重定位；原始型別與資料身分用途未知。這是捕獲視窗的符號閉合，沒有完成實體provider驗證。

證據入口：

- [索引與控制流程契約](independent-ble-index-contract/final-audit.json)：915個handler rows、214個native LOCAL transfers與1024個有限整數case。
- [共體配置與保留契約](independent-ble-overlap-contract/final-audit.json)：41筆affected symbols、567個place-rebased與295個target-rebased RELA；整體5654項語意保持的metadata方案。
- [原生遷移獨立審查](independent-native-migration-review/final-audit.json)：實際兩語ELF與原R79產物比對。
- [52B有限捕獲](finite-view-capture.json)、[生成器初次診斷](source-generation-diagnostic.json)、`verification-r80.json`的實際指定目錄收據。
- [原機剩餘條件](native-target-status.md)。

原R79 source preimages與舊報告保留；舊主驗證仍有11 UND，本輪有效實驗有3 UND，兩者不混用。來源固定V4.1.00，非截圖V4.1.60。沒有API、網路、識別資料外傳、BLE/CAN/UART/SPI/Flash操作、目標執行或模擬。

ELF配置改變須精確區分：先前linker產生的8個匿名LOCAL／STT_SECTION容器，這輪隨8→1合併而由一個A2D0容器取代，不能宣稱它們的symbol multiset不變。原有具名／mapping／FUNC／OBJECT與全部RELA的原位址及target語意須保持；僅A2D0從UND轉為有實體支撐的1572B OBJECT view。
