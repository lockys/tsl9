# 重做與取證路徑

目的地最新整合入口：

```powershell
python C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/verify-extension.py --spec C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/evidence/direct-closure-integration.json
```

它讀取D內固定ID2966 BIN與sealed C／H／plan／CFG，逐層重新編譯C11／C++17，核對實際ELF的bytes、符號與重定位。這是host靜態編譯，不執行RV32。真實未解依賴必須讓strict link拒絕；numeric witness只有原數字與原位bytes核對用途，不提供缺失本體。

W工作區另給 `--firmware <固定原BIN絕對路徑>`，因W的封存位於exports，D則在firmware-downloads。不帶--spec仍只驗舊core-flow，不代表本輪整合。

analysis內保留W producer／reviewer原路徑，部分單元腳本依賴W其他已封存工具，不宣稱整份analysis可在任意目錄獨立重播。交付finalizer在D fresh編譯後讀取實際object／witness，與已獨立審閱W產物比較hash；目的地結果另外保存在destination-verification.json。

原address191c6維持NOTYPE0 view，與captured-body FUNC共用相同指令storage；這不是原始C函式型別／完整extent證明。先前未走訪holes、表的目標義務與其餘間接指標域也不因本輪進展而自動閉合。
