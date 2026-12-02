# NV 寫入呼叫契約：離線 C/C++ 元件

[English](readme.en.md) · [繁體中文](readme.zh-TW.md)

本輪修正兩處實際缺少的 A1 compiler clobber 宣告：quarter 對 unlock 與 erase 的呼叫。演算法與舊封存資料保持不變；新 profile 位於 `experiments/tsl9-nv-write-call-contract`。

## 已確認

- [實作](implementation/README.md)：在目前專案根目錄實際編譯 C11 與 C++17；8 個真實函式、394 bytes、148 指令。兩個缺漏已消除，完整函式機器碼與舊 profile 相同。
- [獨立物件審查](native-review/README.md)：從實際 object 與 LLVM IR 檢查五個 callee 的寫入暫存器及呼叫宣告；每種語言通過 10 項負向控制。UND=0、RELA=10、global ABS=0。
- [元件連結](component/README.md)：真正 ld.lld 連結並重新讀回 ELF；5 個 JAL 與 5 個 CALL_PLT 全部解析至真實 C 定義。UND、剩餘 relocation、ABS provider 均為零；另通過 7 項 ELF 負向控制。
- [原始 caller](caller-review/README.md)：重讀原韌體 602 bytes／221 rows，以及兩份候選 resident 共 1744 bytes／626 rows。正常返回、明確 callback binding、相同 GP 及無不利 alias 等條件下，已知 A1..A5 差異在下一個未審閱呼叫前被覆寫。

兩種語言的連結 code SHA256 均為 `bc6c4438642ee15072836bb30b7e97fdff168b1c49bda5fe9ce9fdde58283aca`。此數值只識別離線元件程式碼。

## 本機實物證據

以下路徑相對於專案根目錄，屬於本機 build 產物，不是必須提交的來源：

- `experiments/tsl9-nv-write-call-contract/build/canonical-20261022-root1/{c,cpp}/verification.json`
- `analysis/v4160-nv-call-contract-2026-10-22/build/canonical-native-review-root1/{c,cpp}.json`
- `analysis/v4160-nv-call-contract-2026-10-22/build/canonical-component-20261022-root1/{c,cpp}/verification.json`
- `analysis/v4160-nv-call-contract-2026-10-22/build/canonical-driver-20261022-root1/`

舊工作目錄的收據未被改寫；本輪在目前根目錄產生新的物件、連結結果與獨立審查收據。各子目錄提供可攜 CLI，明確指定既存收據才執行實物 replay。

## 重播入口

```sh
python3 CASE/check.py --project-root ROOT
python3 CASE/check.py --project-root ROOT --native-build-root NATIVE --review-root REVIEW --component-build-root COMPONENT --firmware FW --candidate-root CANDIDATES
```

CASE 是本目錄；所有輸入用絕對路徑。預設只檢查四份封存 metadata；完整指定五個實物輸入才額外讀回兩份 native、兩份獨立審查、兩份 component 與實際 caller 來源，共七項。它不重新編譯或連結。parent-seal 釘選四份 child seal 及父層文件／入口；通過這些檢查不等於完整行為或硬體測試。

## 未確認與下一步

原始 write 的 32-byte frame／新讀來源，與新程式的 16-byte frame／S0 保存仍不同。timer 的出口暫存器、fault／IRQ／非同步觀察、私有 frame 殘留、未知 caller、實際 installed ROM 與固定記憶體配置尚未證明。

caller 審查的封存邊界是 App `19AF8 → 19106`；後續離線閱讀顯示該 leaf 對 `0x40021014` 執行有條件的 word 讀改寫，App 最後在 `19B14` 經保存的 RA 返回。另有[新 C/C++ leaf](../../experiments/tsl9-init-mask/README.md) 的完整 30-byte 比對證據。這項後續工作尚未納入該封存 caller 的 checker，不能據此擴大其通過範圍。

沒有產生新韌體 BIN，沒有執行 native、MMIO、CPU／ISA／ESIL 或硬體，也沒有網路操作。尚未成功將重建韌體刷入原硬體；VMA 0 與 entry offset 322 不代表可用 Flash 或 OTA 相容。
