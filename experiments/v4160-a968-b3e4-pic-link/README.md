# A968 + B3E4 離線 compact link

從 repo 根目錄重播（Python 3，勿使用 `-O`；需要支援 RISC-V 的 LLD）：

```powershell
python -B experiments/v4160-a968-b3e4-pic-link/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
```

`result.json` 為實測結果；layout、ELF 和負例只存在自動清理的暫存目錄。先固定兩個 candidate-aliases 和供 audit 使用的兩個 unplaced object hash、mapping hash `af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b`、76800-byte reference BIN hash `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，執行既有 aggregate audit。unplaced 的 caller relocation 清單和 candidate-aliases 的 relocation、alias 所屬 leaf section 均核對；兩模式靜態指定 B3E4 caller 恰為 `.text.tsl9_events_13a48` offset 4，連結後解碼 JAL 指向 0xb3e4。也核對原 A968 三個 caller。

實際 strict `--no-undefined --no-relax --error-limit=0` 連結報告恰好九符號：原七個加 `state_byte`、`state_b3e4_byte`；完整清單及七個原 witness 在 JSON。分別指定 RAM witness `0x2000bed1` 和 `0x2000bef4` 後真實連結，逐 section 驗證位置與大小，按 mapping 次序串接完整 6266 sections、73672 bytes，SHA-256 均為原 pinned linked digest `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54`。A968 14 bytes 和 B3E4 10 bytes 各自與 pinned BIN 對照，拒絕 PT_LOAD。

每模式負例：省略 B3E4 witness 只允許該符號 undefined；B3E4 witness 錯一位元組仍實際連結，但須被 linked digest guard 拒絕；另翻轉暫存 linked ELF 非 leaf section 一 byte，須被同一 digest guard 拒絕。

限制：數值 witness 是診斷假設，不驗證依賴實作；digest 覆蓋所選 sections 而非完整韌體或排除區域。既有 audit、parser 和工具並非外部信任根，linker hash 僅記錄；假設執行期間輸入沒有並行改動。定點負例不代表涵蓋所有篡改。未執行固件、模擬器或硬體，也未產生可刷寫映像；不證明執行語義或安全性。
