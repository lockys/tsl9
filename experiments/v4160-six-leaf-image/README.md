# Six-leaf image — 未完成

本目錄目前只保存兩個既有實驗的獨立重跑收據，**不是 six-leaf image 建構或驗證結果**：

- `link-baseline.json`：`v4160-six-leaf-link-real/probe.py`，six-leaf 實際 strict / relaxed link 和該腳本的負例。
- `four-image-baseline.json`：`v4160-four-leaf-pic-image/probe.py`，four-leaf image 及其 TX、coverage 和負例。

兩者不能合併推論成 six-leaf image 驗證：前者的暫存 ELF 已刪除，後者使用的是不同 aggregate。尚未實作從 six-leaf 最終 linked sections 建構空 buffer、加入 pinned opaque payload、編譯並覆寫 TX、逐 byte 比對 reference，或在該整合流程執行所有要求的負例。不得把這些收據當作整合通過證據。

重跑於 repo 根目錄（Windows，先設定 `TOOLS` 為下面目錄）：

```powershell
$TOOLS = 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
python -B experiments/v4160-six-leaf-link-real/probe.py --linker "$TOOLS/ld.lld.exe" > experiments/v4160-six-leaf-image/link-baseline.json
python -B experiments/v4160-four-leaf-pic-image/probe.py --tool-dir "$TOOLS" > experiments/v4160-six-leaf-image/four-image-baseline.json
```

各收據記錄實際 linker 路徑、版本和 SHA-256；信任本地工具鏈，並假設執行期間輸入沒有並行更改。此工作不是完整純 C 重建，也不是正式 `src`；opaque 原始資料仍不可省略。沒有執行韌體或硬體，也未證明產物適合刷寫。
