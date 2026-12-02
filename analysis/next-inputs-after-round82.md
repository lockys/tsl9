# TSL9 原機 BIN：等待必要來源

稽核時間：2026-10-19 19:30 UTC（台灣2026-10-20）。目標保持完整：以C/C++重建必要功能與原機執行層，產出相容原藍牙OTA與原硬體的BIN；未達成，不宣稱可燒錄。

## 當前結果

本次重新執行R82 published delivery audit，實際程序exit0：480個產品檔／292 inputs、R82的19個分析檔、59份既有分析package及導航檔均保持；C/C++來源與產物未變。strict最終連結仍有2個fatal UND，現有memory產物仍為ET_REL，沒有final executable或可安全燒錄BIN。

```
__tsl9_opaque_address_19d10
__tsl9_rom_entry
```

產品manifest SHA256：`76466902d3d7092657f3edc2a9207f20890770d9cc2c788cd04b74a21efe39e7`

R82分析manifest SHA256：`6b1145f2d9eca1dbe9da0902c69154ac43d8d657acf337ad6fefc5451da7700d`

## 同一必要條件持續缺少

本次直接讀取以下最近三輪證據，沒有把歷史檔數／UND當作current：

- R80 `native-target-status.md`：原硬體ROM／ABI、MCU／PCB／晶振、ROOT與實體記憶體／OTA未證，19D10仍缺272B。SHA256 `43e7658fa34de85fe5b88ae965ec907596198c76c3d8a754282d56f0fa48e547`。
- R81 `native-target-status.md`：SP純位址常數已接回，但實體stack／ROM／ROOT仍缺，19D10仍缺272B。SHA256 `f8cc0cb507f7c7c8f807dd6995828d935d706fab7a8e9743daeda967c53a81c5`。
- R82 [completion ledger](round82/completion-ledger.md)：現有APK／更新器及指定編碼／容器內容的有限查核未建立同版缺失資料或ROM來源；最終配置／IRQ／OTA實體驗收均未證。SHA256 `5293ffd9bf5ce9d21e20a4e4f27806ceb5ad92d16e05696afa0fd35c6d0e05e9`。

R80、R81、R82各有實際進展；並非聲稱它們是三輪沒有工作。相同的原機ROM／硬體證據條件則連續未解，R82已完成目前具體可用的載體內容查核。本次沒有新來源或硬體資訊，已到必須依賴使用者資料或外部狀態改變的交接點，不以新增相同manifest／mock測試冒充目標進展。這不宣稱已窮盡所有可能的未知編碼或逆向方法。

## 能改變下一步的資料

1. **先補本顆硬體身分**：主晶片完整料號、PCB版號及晶振標示。文字即可，不需要UID、VIN或憑證；這會先縮小實體平台候選。
2. 若已合法取得本顆或可對應同版本的完整BOOT／ROM／Flash來源，提供**既有本機檔案路徑與版本／來源說明**。目前分析來源關聯V4.1.00，截圖是V4.1.60，不能直接互換。
3. 仍須涵蓋或獨立解決ROOT `[0,0x1000)`、ROM入口0x40000與RAM0/4/8初始化／ABI，以及模型資料缺口 `[0x1AC00,0x1AD10)`。不能以猜測填充值、其他型號或條件值域代替。

上述資料可讓離線研究繼續；它們本身不等於全部完成。final VMA/LMA、實體RAM／stack／IRQ／clock、BOOT接受與恢復、OTA持久寫入及重新啟動／BLE功能仍須逐項取得相應證據。全程離線限制保持，沒有進行新的API、網路、目標執行／模擬或硬體操作。

既有程式在`C:/Users/locky/Documents/projects/re-tsl9`；R82報告與可重算工具在`analysis/round82`。本次只記錄交接條件，沒有修改C/C++行為、舊seal、原始載體或安全規範。目標應標記`blocked`（等待資料），不可標記`complete`或使用者未要求的`paused`。
