# 八 leaf 離線 linked-image 診斷（fail-closed）

**目前停用：**審查發現下述歷史執行會在 hash 後重新讀取輸入，且舊 audit 的遞迴依賴及寫入尚未安全隔離。現在的 probe 在任何 pin 讀取、舊 audit、工具或 link 執行之前直接 fail closed；不會寫入舊 source run，也不聲稱本次 image checks 通過。branch script 的 PINS 值是本地觀測、不是外部核准；尚未實作防最終路徑 symlink/reparse、驗證後使用相同 bytes 或完整依賴 snapshot。工具 hash/version、strict undefined 完整診斷也尚未修復或重驗。gap 負例程式已改為從 builder 輸入省略 section 重建，但目前不可達、尚未實跑驗證。下述收據與結果僅為修訂前歷史記錄，不能作為目前版本的驗證。即使未來允許執行，也必須明確假設執行期間沒有並行修改可信目錄、工具及 snapshot；此假設不能取代驗證與安全 snapshot。

依 `v4160-seven-leaf-image/probe.py` 改作；對 pinned seven/eight aliases 和 unplaced objects 驗 hash，實際使用 aliases 做 C/C++ strict 及 relaxed links。seven 是 baseline；eight 是實驗對象，不是 fresh source build。每次建立獨立暫存目錄，不執行韌體、模擬器或硬體。

```text
python -B experiments/v4160-eight-leaf-image/probe.py --tool-dir C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin
python -O -B experiments/v4160-eight-leaf-image/probe.py --tool-dir C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin
```

`final-normal.json` / `final-optimized.json` 為最終版本的兩次 fresh 收據；暫存根目錄分別是系統 temp 下 `eight-image-final-ynkfkj2l`、`eight-image-final-kcpf5z_s`，沒有覆寫前次 run。兩次均 exit 1、`passed: false`、`linked_image_checks_passed: true`。較早 `result-*.json` 是加入 seven parser pin 前的執行記錄，保留不覆寫。

兩模式各檢查 6266 個 selected sections 的位置、名稱唯一、互不重疊、大小與 seven baseline bytes，相同固定 selected digest；八個 leaf 分別比對 reference bytes，12 個 JAL 檢查 opcode、rd 和 target。strict undefined 清單與每個 witness 缺失均實際 link，缺失負例限定 `--no-check-sections`，只核對完整 undefined diagnostic，不證負例 layout。每個 leaf witness（包含 10408）也實際錯置 link，要求指定 leaf bytes 錯因；另有 gp、JAL rd、nonleaf mutation 負例。

只用本次 final ELF 的 alloc sections、兩段各自固定 SHA-256 opaque payload 初始化 76800-byte 零 buffer，檢查插入 bounds、coverage、早期 collision 和完整覆蓋；重新編譯 C/C++ TX、提取並覆寫指定範圍，驗最終 coverage，逐 byte 對 pinned reference 比較。兩模式 image SHA-256 均 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。保留 payload、TX、section、coverage 等定點變造負例；並非窮舉。

**未完成：**八 leaf ET_REL witness relocation 身分、relocation offset/bounds 與完整覆蓋尚未獨立審核；不能從 missing/wrong link 推論已完成。eight aggregate 的 provenance、flags 與 ET_REL audit 未完成；aggregate objects 並非此次 fresh 編譯，opaque payload 和 inline asm 仍存在。seven audit 只適用 seven。hash pin 不是來源認證；工具、Python、間接依賴以及執行期間無並行修改均屬信任假設。直接 Python children 的 optimize mode 已檢查，descendants 未驗證。不是完整 C、執行行為或可刷寫證明。
