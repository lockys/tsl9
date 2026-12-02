# A968 PIC 離線 link probe

以 `../v4160-a968-pic-aggregate/run-01` 的既有 C/C++ alias aggregate 為輸入，不重編、不改原 mapping 或腳本。重播（從 repo 根目錄；需 Python 3 與支援 RISC-V 的 LLD）：

```powershell
python -B experiments/v4160-a968-pic-link-probe/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
```

輸出 JSON，失敗非零；layout 與 ELF 僅存在自動清理的系統暫存目錄。`result.json` 是上述環境的實測記錄，兩模式均通過；linker 實際版本和 hash 在記錄中。無韌體、模擬器或硬體執行，沒有產生可刷寫映像。

先檢查兩 aggregate、參考 BIN、原 compact mapping 固定 SHA-256，然後真實執行既有 `audit.py`，必須成功才進行 link。基線 object pin、差異與 audit mutation 見該 audit 輸出與其 README。mapping pin 仍為 `af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b`；layout 按 run-01 的 `build-compact-source-layout.py` 選擇規則、排除範圍和 linker script 生成，PIC prelink bytes 有意不同，未更新或偽造原 prelink pin。原 linked digest 保持不變。

每模式 strict `--no-undefined --no-relax` 必須報告恰好原七個外部依賴加 `state_byte`；提供 JSON 所列八個數值 witness 後實際連結。逐 section 核對地址和大小，依 mapping 順序串接所有 6266 sections、73672 bytes，與原 pinned linked SHA-256 `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54` 比對；不是宣稱逐 section 各有獨立 digest 或逐項與 BIN 比較。另以固定官方 BIN（基址 0x8000、長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）核對 0xa968 的 14 bytes，解碼三個 caller 的 JAL 均指向 0xa968，並拒絕 PT_LOAD。

負例各模式均實際執行：漏掉 `state_byte` 的 linker 必須只報該 undefined；錯誤 state witness 真實連結後須被 linked digest guard 拒絕；另在暫存 linked ELF 非 leaf section 翻轉一 byte，須被相同 guard 拒絕。這些是定點負例，並非所有可能篡改的證明。

限制：audit、ELF parser、腳本和 linker 並非經外部信任根認證；工具 hash 僅記錄而非強制版本 pin。假設輸入和工具在執行時無並行變更。既有 audit 不覆蓋全部 ELF metadata/symbol；參閱其 README。數值 witness 是診斷假設而非依賴實作的驗證；selected digest 不覆蓋排除區域或完整韌體，不證明執行語義、安全性或可刷寫性。
