# TSL9 逆向工程

[English](readme.en.md) · [简体中文](readme.zh-CN.md)

**TSL9 = 非凡司令官**。

以 C/C++ 重建非凡 TSL9 韌體，研究藍牙 OTA 與原硬體相容性。

[`legacy-options-2026-10-20`](firmware-downloads/legacy-options-2026-10-20/) 收錄擷取自官方更新服務的韌體。

**免責聲明：本專案使用 Codex vibe coding 搭配 REA 進行實驗性重建，目前尚未成功逆向重建出已驗證可用的 TSL9 韌體。重建 BIN 未通過原硬體完整驗證；OTA 讀回成功不代表功能正常。**

**封存原位址 C/C++ 證據：95.75%**（73,538／76,800 bytes；程式 69,412B＋資料 4,126B）。僅計入該階段 C/C++ 重建後逐 byte 通過原位址比對的部分；不是功能完成率或可刷入比例。[驗證依據](experiments/tsl9-event-word-table-integration/summary.json)

最新離線位元組重現：**76,800／76,800 bytes（100%）**。C11／C++17 正式來源建置的診斷候選與 v4.1.60 原 BIN 全部相同，原有 93-byte TX 差異已消除。這包含指令層重建與明示資料，不代表功能完成或實機可用。[來源、重播與限制](experiments/v4160-original-tx-integrated/README.md)。

**零 opaque 來源建置**：[`scripts/build-v4160-zero-opaque.py`](scripts/build-v4160-zero-opaque.py) 完全由來源組成整個映像（封印來源跨段＋0x14056 的 85 個 `.inc` 編譯片段），**不使用任何 opaque payload**，C／C++ 皆逐位元組重現 v4.1.60 原 BIN（sha256 `0ee64183…`）並對照真實解碼 BIN 驗證。0x14056 區段另有獨立單檔組語交叉驗證。[說明與重現](experiments/v4160-14056-span-asm-byte-identical/README.md) · [產出映像](artifacts/offline-images/ID2966-V4.1.60-zero-opaque-source/)。仍僅為離線逐位元組保真，未經實機／可燒錄驗證。

產物門檻：[APP／BIN readiness](experiments/tsl9-event-word-table-integration/README.md)：目前未就緒。 · [第三查表合約](experiments/tsl9-third-provider-lookup-contract/README.md)

ROM候選：[C/C++](experiments/tsl9-resident-controller-callback-targets/README.md) · [序列資料](experiments/tsl9-sequence-pattern-data/README.md) · [中斷合約](experiments/tsl9-trap-profile-contract/README.md) · [RAM配置合約](experiments/tsl9-resident-task-layout-contract/README.md)，實機相容性未確認。

## 開始使用

需要 Python 3.10+ 與 C11／C++17 編譯器。在專案根目錄執行離線模型測試：

```sh
python3 scripts/portable_verify.py --model runtime-loop --language both
```

Windows 使用 `py -3` 取代 `python3`；不連接或刷寫硬體。

`scripts/` 的統一入口是 `scripts/tsl9.py`，依檔名動詞（`verify`、`check`、`audit`、`scan` 等）分群，原腳本不變：

```sh
python3 scripts/tsl9.py list              # 動詞與腳本數
python3 scripts/tsl9.py list verify       # 某動詞下的腳本
python3 scripts/tsl9.py verify publication [參數...]
python3 scripts/tsl9.py find rf-3534      # 依名稱搜尋
python3 scripts/tsl9.py run <檔名> [參數...]  # 直接執行 scripts/ 內任一檔
```

名稱可只打唯一的一段；多支符合時會列出候選。參數與結束碼原樣轉傳。

[重建程式](src/) · [編譯實驗](experiments/) · [分析證據](analysis/) · [原廠 BIN](firmware-downloads/) · [APK／實驗映像](artifacts/)

## Android 藍牙工具

獨立 Android App 與 Morphe patch 原始碼位於 [tsl9-morphe/](tsl9-morphe/)。App 提供 TSL9 藍牙連線、運行韌體更新、門鎖／座椅控制與即時 CAN 監看；建置與本機測試方式見 [App 文件](tsl9-morphe/tsl9-updater/README.md)。App 的本機／模擬器測試不代表已驗證本 repo 重建韌體或實車動作。
