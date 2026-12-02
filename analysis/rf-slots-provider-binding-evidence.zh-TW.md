# V4.1.60 RF slot 候選與實機綁定的證據邊界

**結論：已有公開 SDK 候選及 APP 呼叫位置，但沒有證明實機在呼叫時安裝或使用任何候選。** 下列交叉比較不是實機擷取、ABI 認證或執行結果；未操作硬體。

## 各層證據

| 層次 | 可重現的觀察 | 不可推論 |
| --- | --- | --- |
| 原始 APP | [retry 靜態分析](tx-tail-40058-v131-static.zh-TW.md)：`17442` 遞減 byte 後，非零時經 live `[40058]` 尾跳，參數為當時 `[2000c7a0]` byte、1、2；零時跳 completion。初值零會回繞。 | 該路徑必然發生、目標身份、排程成功或時間單位。 |
| 原始 APP | [completion 分析](rf-tx-slot-4005c-conditional.md)：`17406` 經 live `[4005c]` 呼叫，參數為當時同一位址的 byte、2，link `17408`；後續不以返回 a0 分支。 | 兩次讀到相同 task 值、呼叫必然返回或取消成功。 |
| V1.31 獨立公開 carrier | `[40058]=43728`、`[4005c]=439a8`；候選標頭分別對應 start index 9、stop index 10；兩者的條件式行為及原始視窗見上述分析和[候選 timer 服務](../experiments/tsl9-resident-timer-service/README.md)。 | APP 執行時 slot、body、RAM helper、ISA 或狀態與候選一致；slot 值是指標而不是實機證據。 |
| 另一公開 carrier | V1.40 的同位置分別為 `437b4`、`43a34`；這只是不同來源檔案的數值，未驗證本體語意或可用性。 | 以不同地址證明實機使用哪一版本，或證明兩版功能相同。 |
| APP 版本 gate | [既有 gate 證據](resident-version-gate-static/README.md)：APP 傳 21-byte `CH32V20x_BLE_LIB_V1.3` 給 live comparator；候選 V1.31 前綴相同，V1.40 不同。候選 comparator 的特殊契約及前提見 [APP library binding](../experiments/tsl9-original-APP-library-binding/README.md)。 | 實際 comparator 身分、實際版本或通過 gate；即使候選前綴相同也不能識別完整版本、slot 或 body。 |

若要將 APP 的呼叫解釋成候選 start／stop，至少還須證明當時 slot 和對應程式、RAM 初始化及 ISA／ABI 相容，指標有效，callee 所需狀態和正常返回條件成立；把事件連到 APP handler 還需 task 註冊、live GP／byte 不被改寫及事件實際送達等條件，詳見 [APP handler 流程](rf-tx-4005c-app-handler-flow.zh-TW.md)。stop 請求本身不是事件投遞證據。現有資料未提供上述實機綁定，亦未證明 RF 發送或取消。

## 離線重現

```sh
python -B -m unittest discover -s tests -p test_rf_slot_binding_evidence.py -v
python -B analysis/resident-version-gate-static/verify.py
python -B -m unittest discover -s tests -p 'test_*4005*.py' -v
```

新增測試重用兩個既有檢查器固定 APP、V1.31 carrier 和 header 的完整 hash／選定 bytes，並對兩個 carrier 核對既有 gate marker／hash 及 slot 數值；直接變異 V1.31 slot 和各候選 gate 資料以測拒絕，不依賴整檔 hash。它固定靜態 bytes，不是反組譯、語意、全程控制流或實機綁定證明。候選來源路徑和 hash 見各檢查器；不下載、不執行目標或模擬 ISA。
