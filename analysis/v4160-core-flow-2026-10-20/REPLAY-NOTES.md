# 指定專案重做與歷史證據

在`re-tsl9/experiments/tsl9-v4160-startup/`執行`python verify-extension.py`，預設重做完整core／初始化第一層，並從本機已下載BIN重新建立全部baseline。Python只執行host編譯／link／原bytes與ELF解析，不執行RV32。

`--baseline-receipt <路徑>`可以重用同專案build樹中的已通過基線；所有transitive source／工具／收據digest仍須吻合。`--spec evidence/core-flow-only-integration.json`只表示194B core中間scope，不是本輪完整整合。

此analysis中的standalone review／generator／audit保留原工作區相對路徑與當時收據。搬移到指定專案不會自動把其預設路徑改成新位置；它們是原審閱快照。目的專案驗證改跑正式`verify-extension.py`，並將fresh物件及數值witness的SHA與已獨立審閱的工作區產物比對，不會假稱搬移後另跑了同一review script。

最後移交與舊檔保留結果見`delivery.json`、`preimage-guards.json`、備份及`destination-verification.json`。所有數值witness均不可執行或燒錄；沒有最終BIN。
