# 重做與實際產物核對

目的地支援的fresh入口：

```powershell
python C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/verify-extension.py --spec C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/evidence/code-continuation-integration.json
```

此命令讀取D的固定ID2966 BIN、sealed C／H／plan／CFG，逐層重新編譯C11／C++17並核對實際ELF；不執行RV32。strict link因真實61 UND拒絕是應保留的依賴證據。沒有給--spec仍只驗舊core-flow。

W工作區重播需另給 `--firmware <原BIN絕對路徑>`，因W的官方封存位於exports而非D的firmware-downloads。初次未給此參數的W呼叫只得到FileNotFoundError，沒有編譯結果；本輪有效receipt是明給固定原BIN後的extension-eb46b3d5c531432a8406c2a844792041。

analysis內保留producer與reviewer的歷史W路徑；若個別腳本依賴W其他已封存工具，不宣稱它們在任意新位置可獨立執行。目的地fresh receipt與獨立review的W receipt分開保存，finalizer重新讀取兩邊actual object／numeric witness比較hash；不只比較PASS字樣。

47個本體都是有限entry capture；三個address NOTYPE0 view與FUNC helper共用原bytes，不是另配置一份storage或恢復C原型。witness的未知數字只供原位byte核對，不提供callee或資料本體，不可執行／刷寫。
