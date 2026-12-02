# R54 原機／可燒錄條件

最終目標仍是原藍牙OTA可寫入原硬體的C/C++ BIN。目前是24物件ET_REL。

| 條件 | 已有證據 | 尚缺 |
| --- | --- | --- |
| 模式／篩選器支援 | 8函式254指令／738B、7槽表與105C8 incoming已接回 | 64其他下游與9既有執行／callback引用、受保留13B5C的完整閉合 |
| 共用實作 | 8強hidden alias、原239實體／256名稱與RO／向量保持 | 4opaque引用包含104AE frame producer與199FC資料來源 |
| 記憶體／ROM | 原stack／GP／RAM數值引用與copy指令契約 | initialized payload、最終配置、ROM40048/4004C內容／ABI、stack／IRQ相容性 |
| 建置 | 247實體／272名稱、24物件兩語嚴格編譯 | 所有UND閉合、最終地址／短分支、ET_EXEC、BIN |
| 原硬體 | 固定server V4.1.00 Runtime／BOOT | MCU／PCB／resident ROM、原機V4.1.60 dump與相容性 |
| 原OTA | 既有更新通路離線證據 | BOOT接受layout／metadata／checksum、實體BLE更新與啟動驗證 |

C prototype承載原register-level入口，非portable host-call ABI。原指令一致、ET_REL與host檢查都不能代替原機啟動／OTA。完整替代／混合原下層方案仍未決定。本輪未執行target、模擬、連網或操作硬體，尚無可燒錄BIN。
