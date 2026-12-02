# ID2966 條件回呼、reset 與剩餘映像

本輪增加兩個有原記錄來源的條件回呼 capture，以及一份可讀 C11/C++17 Runtime reset 模型。原始來源只使用 ID2966 的76800B映像，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。未取其他版本補碼，未執行或模擬原始／重建RV32，沒有網路、硬體或刷寫操作。

已確認的來源事實：

- `native-triage/`：85C8的76B與8B90的242B，共109條指令及24筆直接控制重定位；私人 NOTYPE0只表示原始storage身份。記錄來源、候選回呼型別與實際resident是否使用該記錄分開保存。
- `registration-contract/`：19DE0記錄含8B90／0／85C8，19DEC開始為13B AD-like資料，19DFC則為0／888C／0。候選SDK只能解釋形狀，沒有把原三canonical義務關閉。初始化RAM快照不當成registration時的當前狀態。
- `reset-model-review/`：六份可讀模型來源、原138B reset與128B initializer已綁hash；兩個實際host EXE各5組／459392檢查通過。測試為合成provider；13個選定HALT／TRANSFER前綴不宣稱涵蓋全部操作前綴。
- `header-reset-source-proof.json`：8000的JAL x0跳186AA，略過52B NOP／EBREAK。未證明任意間接入口不會進入該區，也未允許最終映像省略它。
- `current-image-coverage.json`：實際C／C++物件與數值witness相同，所有按原VA配置的code／RO共74472B逐byte符合原BIN；尚有23個缺口共2328B。來源byte覆蓋不是功能還原率。
- `data-contracts/`：1AB44的兩個byte有條件式LHU reader；指標生命週期、未知ROM讀取與其他完整讀域仍保留未知。本輪未新增該carrier，也沒有用候選C struct尺寸補完整物件。

完整整合使用 `experiments/tsl9-v4160-startup/verify-gatt-ingress-extension.py --spec evidence/residual-callbacks-integration.json`。目前實際W receipt在該工程 `build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json`，SHA-256 `be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29`；70764B code、3708B RO、640配置、8107 RELA。539 symbolic relative32與7個原VA固定表項保留，嚴格連結仍拒絕31個真UND。

獨立檢查位於 `integration-review/` 與 `delivery-review/`。專案交付位置為 `C:\Users\locky\Documents\projects\re-tsl9`；其最新實際交付與該位置fresh驗證結果，以 `analysis/v4160-residual-image-2026-10-21/destination-verification.json` 為準。該final receipt必須存在且實核通過，不能用此README或W結果替代目的地結果。

距離可經原BLE OTA寫入原硬體的BIN，仍須分別補足：剩餘code入口及資料讀域證據、31個canonical義務、resident／IRQ／boot ABI、實體晶片／PCB／記憶體與時鐘適用性、最終映像配置及更新格式／完整性／復原相容性。candidate header、數值地址相同、host測試通過、來源逐byte一致都不能單獨證明這些條件。沒有可燒錄重建BIN，`OTA_ready=false`；原目標保持未完成。
