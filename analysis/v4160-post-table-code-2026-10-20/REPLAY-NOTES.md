# 最新重播入口

在目的地用本機Python與NDK重新編譯C11／C++17：

```powershell
python C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/verify-table-extension.py --spec C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/evidence/post-table-code-integration.json
```

必須給本輪spec；不給spec仍驗前輪table-cases。原generic、舊spec與舊sealed證據不修改。入口逐層以目的地原BIN、C／H／plan／CFG與本機工具重建actual objects，並核86個relative32 expressions、原位bytes與全semantic RELA。Strict link的116個UND必須保持fatal，不能把numeric witness當缺失provider或BIN。

W原BIN在exports，因此W重播另給 `--firmware <固定ID2966 decoded BIN絕對路徑>`；D預設使用firmware-downloads原封存。來源SHA256必須是 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

analysis的producer／reviewer腳本、receipt與原W絕對路徑是歷史取證資料；部分腳本依賴W其他sealed scopes，不宣稱任意搬移後整份analysis可獨立重播。上述D實驗入口則是交付時fresh驗證入口。Finalizer另核D actual merged與numeric witness等於獨立審過的W產物，並回讀所有source／舊檔／備份hash。

五個新增跨section fallthrough需原位相鄰，表達成symbolic relative32不等於whole-program任意可搬移。只做離線編譯、partial link、嚴格失敗及地址見證；不執行／模擬目標，不網路、不硬體、不OTA。
