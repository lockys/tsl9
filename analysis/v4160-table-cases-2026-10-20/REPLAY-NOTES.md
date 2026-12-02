# 最新入口與重播範圍

目的地fresh入口：

```powershell
python C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/verify-table-extension.py --spec C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/evidence/table-cases-integration.json
```

新fork才支援same-word ADD32／SUB32、relative32初值與舊code section views；原verify-extension.py及舊spec未修改。新命令逐層以D的原BIN、sealed C／H／plan／CFG與本機NDK重新編譯C11／C++17，不執行RV32。Strict link的92個真UND必須fatal；numeric witness只驗原位bytes，不是完整程式或BIN。

W重播另給`--firmware <固定ID2966 BIN絕對路徑>`，因原封存位於exports，D在firmware-downloads。analysis內的producer／reviewer原W路徑是歷史證據；個別腳本可能依賴W其他封存工具，不宣稱整份analysis能移到任意目錄獨立重播。

Finalizer在D取得fresh receipt後重新讀actual merged／numeric witness，與已審W檔案比較SHA。舊配置與所有source／證據檔以hash保護；只有實驗README有明示更新與備份。原R81及V4.1.00專案不因本輪新verifier而替換。

本輪仍以原位layout核對machine code；表的symbolic差值表示不單獨證明整個程式可任意搬移，也不證硬體接受或安全刷寫。
