# 指定專案的重做入口

在`re-tsl9/experiments/tsl9-v4160-startup/`執行`python verify-dependencies.py`，會使用專案內已下載BIN並重新建立reset／clock／vector基線與main／callee元件。Python只做本機編譯、連結與ELF取證，不執行RV32。

本analysis封存的個別review／generator腳本保留原工作區路徑與當時收據，用於追溯原始審閱；直接搬移後不保證其預設路徑可用，沒有把搬移當成重跑證據。指定專案fresh build的merged與numeric witness SHA會另外與已獨立審閱的工作區產物比較，結果在`destination-verification.json`。

此移交說明不更動獨立審閱已封存的source、plan、receipt或文件快照。三UND、動態pointer、硬體與OTA限制保持；沒有最終BIN。
