# 重做與封存證據

目的地支援的fresh入口：

```powershell
python C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/verify-extension.py --spec C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/evidence/direct-expansion-integration.json
```

原Windows／NDK工具路徑仍固定；此命令逐層建置host靜態驗證，不執行RV32。它使用D的原始BIN與C／H／plan／CFG，並核對所有hash與真正missing dependencies；嚴格link失敗是目前正確結果，不是可忽略的警告。

此analysis資料夾保留原W producer／decoder／reviewer的來源與收據路徑；部分個別腳本依賴原工作區其他已封存工具，不宣稱copy到D後便全部可移動重播。沒有為改路徑而破壞舊seal或混用其他版本。獨立review內的W actual receipt與目的地fresh receipt分開保存，交付finalizer重讀兩邊actual object／numeric witness再比較SHA。

原78-entry inventory是較早、尚未解析8520計算分派的snapshot；本輪保存其原bits子圖，另外以獨立域證據增加16個instruction nodes，不覆寫歷史inventory。address-review的否定掃描也只限它明示的frontier59 code sections；新71-entry中出現的178EA／19BA8直接edge另列，不把有限snapshot的負向結論擴成全image。

只有entry fragment有FUNC label，不代表所有root的完整原函式範圍或C ABI。可達physical ranges與分派域、尚未配置的holes、真UND、其餘未知indirect domains都須一起閱讀；numeric witness不可執行或刷寫。
