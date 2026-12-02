# 指定專案重做

在`re-tsl9/experiments/tsl9-v4160-startup/`執行：

```text
python verify-extension.py --spec evidence/materialized-integration.json
```

本層會以同verifier預設core-flow spec建立fresh基線，再追溯main、vector、clock與reset；不帶`--spec`僅表示上一輪凍結core-flow，不能當本輪已重做。可用`--baseline-receipt`重用同build樹且通過完整source／工具／收據digest的對應基線。

此analysis中的獨立standalone scripts保留原工作區來源路徑與當時收據；搬移不等於改好預設路徑或重跑證據。目的專案使用正式入口fresh build，並讀回實際物件／witness SHA與已獨立審閱stage比較，結果在`destination-verification.json`。

所有數值witness都不是韌體，禁止執行或刷寫。1AB34只提供已證local read的3B，沒有為19DEC／19DFC或其他未知地址供應資料。未改原scope型別／ABI／硬體／OTA未知界限。
