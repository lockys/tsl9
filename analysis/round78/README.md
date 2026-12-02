# R78：C/C++ 查表視窗與初始化資料唯一配置

已更新使用者指定的 `C:/Users/locky/Documents/projects/re-tsl9`。新增實驗位於 `experiments/tsl9-lookup-domain-closure`；實際目的地 C 與 C++ 編譯、靜態連結與 ELF 審核皆通過。目標仍是原機藍牙 OTA BIN，目前沒有可燒錄映像。

本輪完成三個直接讀取查表的有限視窗，資料聯集1298B。其180B已存在於既有 RO，136B已是原初始化映像，所以相對前輪 memory 的新增實體覆蓋為982B。僅新增差集 fragment，依原位址與原資料區段合成，不丟棄舊區域標籤，不填補未知洞。原六筆跳躍表的12條 ADD32/SUB32 重定位保留，計算後與原始切片逐位元組一致。

`data_load` 提前成為 RF 視窗內原址136B的 RO OBJECT；RAM-only C 僅明示移除舊初始化 definition，完整原 C 檔與刪除來源均可核對。`data_start` 仍是 RAM 的136B OBJECT，BSS為35016B，37個 RAM aliases 在後段綁定。這避免兩份初始化資料互相重疊。

新實驗的 C／C++ memory 物件都是302388B，SHA256 `f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8`；平台都是315808B，SHA256 `71370adb8d9a5c377d9bf75913b1c994450b13d28a43a906559a08794c174103`。所有618個函式本體、707個FUNC名稱、4591條重定位的目標／addend與原程式碼保持，包括 local、section及無名符號；3455B舊RO完整保持。新memory有4573B RO及647個不重疊配置區塊。

新實驗未解析符號11→8，嚴格最終連結實際逐一拒絕這8項，未生成可執行 ELF 或 BIN。既有 R77 主程式、C/H/PS及驗證入口均保持，仍報原有11 UND；本輪證據與該歷史報告分開。根目錄 `verification-r78.json` 是本輪實際目的地結果，`verification-local.json` 保留R77結果。

本次重用已驗證且重新核對來源／工具／物件雜湊的 R77 平台，新 C/C++ 單元在暫存與實際目的地分別編譯及連結。獨立有限視窗提案、44個合成 compiler/linker 命令及 stage-only migration review 各自封存；目的地由父流程另外核對，沒有把stage review改標成硬體驗證。

前置包裝器有兩項已修正錯誤：不存在的 `readonly_bytes` 報告欄位造成誤判，改以實際ELF與來源雜湊核對；產生的 linker ASSERT 放置不符已用的語法，改為與既有已驗證腳本相同的 SECTIONS 外部形式。失敗暫存目錄保留；最終兩語新流程及目的地測試均為terminal0。沒有降低原本的資料／重定位／嚴格連結條件。

目前最具體的兩個資料缺口：19D10完整 byte 索引域需要4096B，但現有固定映像的尾端還差272B；1A2D0把指標交給ROM，讀取長度單位與持有規則仍不明。沒有供應這兩個未確定視窗，更未用零值、忽略UND、虛構provider或修改原比較／錯誤分支讓連結通過。

原硬體的MCU／PCB／晶振、根啟動0000..0FFF、resident ROM版本與ABI、RAM0/4/8角色、IRQ／stack、最終VMA／LMA與原廠OTA格式都仍未確認。來源固定為V4.1.00，不能推成截圖V4.1.60的完整實作或原機相容性。本輪全程離線，未呼叫API、傳送識別資料、操作BLE／CAN／UART／SPI／Flash、執行或模擬原始或重建RV32目標。

交付442個產品檔案，283個明列來源輸入；除根README加上進度外，舊清單中其他426檔保持原雜湊。全部429份工作區前像保留，目的地另存R77 manifest、驗證收據與README三份備份。相關分析證據另以round78 package封存；完整性核對不等於功能或實體硬體驗證。
