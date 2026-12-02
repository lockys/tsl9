# 重播入口與歷史證據路徑

指定目的地的支援入口是：

```powershell
python C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/verify-extension.py --spec C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/evidence/frontier-integration.json
```

此命令以目的地的C／H／plan／CFG及原始ID2966 BIN重新建置，並逐層重做凍結基線。它僅執行host compiler、linker及靜態ELF檢查，不執行RV32。工具鏈仍使用原Windows／NDK固定路徑；來源hash與工具hash須保持。

`analysis/v4160-frontier-2026-10-20/` 內的 inventory、hardware-observations、native、integration-review scripts及其JSON是原工作區的封存來源與審閱證據。部分腳本保留原始W路徑，並引用先前原工作區decoder或audit；不能僅因把證據copy到D，就宣稱這些個別腳本已成為可移動的獨立工具。沒有為了更換路徑修改既有sealed檔案或hash。需要重播其原始命令時，依各README使用原W來源環境。

獨立審查的receipt指向被審的W實際artifact。`destination-verification.json`另外記錄D fresh receipt，並重新讀取W與D的actual merged object及numeric witness，驗證兩者SHA一致。數值witness不是缺失函式的實作，也不可執行／刷寫。

本輪inventory的78個候選盤點與十個本體的native整合是不同scope。inventory中17個非獨立連續候選仍保留holes或外出edge；未把那些未走訪bytes補成程式。hardware-observations的`native_generated=false`描述該獨立數值觀察步驟，不能把它改成native建置收據。
