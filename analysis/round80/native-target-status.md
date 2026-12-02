# R80 原機 BIN 尚未完成

目前只有C/C++離線靜態產物，沒有可藍牙燒錄BIN，亦未在原硬體執行。52B差集補入使captured-view資料相依4→3，不能據此推定實體ROM、stack或OTA已相容。

| 未完成條件 | 現有證據與缺口 |
|---|---|
| 19D10 | 完整raw byte索引域4096B，來源檔仍缺272B；ROM／pointer alias寫入未閉合，不可縮為猜測0..5或補零。 |
| ROM entry／ABI | 有呼叫點與候選公開資料；原硬體ROM身分、實際入口、參數保存及可用性未知。 |
| stack／啟動 | stack top仍UND；0000..0FFF根啟動、RAM0/4/8、IRQ／stack有效配置未證。 |
| A2D0視窗 | 已配置1572B有限view，正常返回／callee-save／byte-count／不超讀是前提；實體讀域、原型別、物件邊界與身分用途未知。 |
| 最終映像 | MCU／PCB／晶振、最終VMA/LMA、OTA容器及校驗／相容性未證。 |

下列3項必須保持嚴格連結失敗：

```
__tsl9_opaque_address_19d10
__tsl9_rom_entry
__tsl9_stack_top
```

原始映像為V4.1.00，截圖顯示V4.1.60。既有硬體證據請求仍待使用者提供；不以public-board或候選ROM相似性替代實體辨識。全程離線，未執行或模擬目標，未進行硬體操作。
