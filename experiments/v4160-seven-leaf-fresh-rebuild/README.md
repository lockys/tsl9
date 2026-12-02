# 七 leaf fresh rebuild：部分結果，FAIL-CLOSED

此實驗以 `v4160-six-leaf-fresh-rebuild` 為起點，對 `v4160-seven-leaf-aggregate/run-normal/tree` 的 **440 檔**建立本地 SHA-256 inventory；不是獨立歷史信任根。全新系統臨時目錄複製 tree，執行副本中 `scripts/verify-source-aggregate.py --compact-map --source-tx`，輸出至副本外的全新 out，不寫原 run/src，不以原 object 當輸出。結果與 `v4160-seven-leaf-selected-link/probe.py` 的四個 seven object pins 相符，並與原 object 逐 byte 比較。normal 和 Python `-O` 實跑收據分別為 `result-normal.json`、`result-optimized.json`；各模式實測 147 link inputs、72 aliases、15 undefined，四 object 差異均為 0。147 不是獨立編譯 object 數：source-TX composite 取代 transport-frame。此收據不是完整 audit。

重播（預期 exit 1，stdout 明列部分結果和 FAIL-CLOSED）：

```
python -B experiments/v4160-seven-leaf-fresh-rebuild/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
python -O -B experiments/v4160-seven-leaf-fresh-rebuild/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
python -B experiments/v4160-seven-leaf-fresh-rebuild/test_probe.py
python -O -B experiments/v4160-seven-leaf-fresh-rebuild/test_probe.py
```

實測 Python 3.11.15；測試各 5 項，真 symlink 測試因本機權限不足 skip。其餘包括 source byte mutation、mock reparse/特殊檔及邊界測試；不是完整建置 mutation suite。工具檔 hash 固定於 probe：clang `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`、ld.lld `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`、llvm-objcopy `e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469`、llvm-readelf `5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39`。這些是本機身分 pin，不是供應鏈簽章；Python、動態函式庫、LLVM resource directory、環境及被 pin 的 scripts 必須信任。tree inventory 涵蓋 scripts/source/manifest；inventory 本身由 probe pin。

**尚未滿足要求**：僅在複製前後及建置後掃描 tree、out、原 aggregate；無法保證內部建置每個階段都拒絕 symlink/reparse/特殊檔，掃描亦非原子且不防並行替換。未獨立完整盤點/固定所有實際 compiler flags；未將 object 差異、tool/script pin 及建置中間階段的 mutation 做完整端到端負例。因此頂層永遠 `passed: false`，不得把 `rebuild_comparison_passed` 當 full audit。要完成需在每個讀寫/子程序階段設計並測試安全邊界、驗證實際 flags 與 mutation，重新執行完整審查。

本實驗不重跑或證明原始 transformation，不證明 tree 源於正式 src、歷史 object 的生成過程、完整純 C、原址連結或執行行為；亦無韌體/硬體執行，產物不可刷寫。完整 seven-leaf provenance audit 仍 fail-closed。
