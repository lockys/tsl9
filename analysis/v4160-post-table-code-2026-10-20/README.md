# ID2966 post-table code：實作與證據入口

本輪把前輪69個直接未提供入口及新增直接用途1069E捕獲成 C11／C++17 RV32 inline-assembly 元件；再依四張有限相對表續捕獲必要case。新增13446B code＋256B RO，85code與4RO配置；沒有整段填補holes、猜C ABI或重配共享storage。

實作說明及最新整合入口：`../../experiments/tsl9-v4160-startup/POST-TABLE-CODE.md`、`../../experiments/tsl9-v4160-startup/evidence/post-table-code-integration.json`。新spec須明示；verifier預設仍是前輪table-cases。

- `native/README.md`：四份sealed C／H／plan／CFG、standalone actual receipt與每語言17反例。
- `indirect-review/README.md`：四個guarded domains、64words／49unique targets及978B新增case CFG；保留六unknown indirect。
- `integration-review/`：actual ROOT與前層ELF的獨立symbol／RELA／原bytes保留核對。
- `REPLAY-NOTES.md`：D fresh入口與歷史取證路徑界限。
- `NEXT-WORK.md`：未完成的真依賴與原機相容性工作。

來源只用76800B ID2966（server V4.1.60），SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。ROOT fresh receipt `table-extension-2767800224b5423e908e515501c1a862`：34146B code、803B RO、315 allocations、3174 RELA、116 strict UND、86 relative32 expressions。C／C++ actual objects與原位numeric witnesses分別一致，後者不是韌體或缺失provider實作。

本scope交付D後位於 `analysis/v4160-post-table-code-2026-10-20/`；原W絕對路徑保留為歷史取證身份。最終D驗證看 `destination-verification.json`，不能只憑本README或producer報告宣稱交付成功。所有原檔hash保護，實驗README有明示備份更新。

未網路、未執行或模擬RV32、未接觸硬體、未刷寫、未產可燒錄BIN。完整原硬體／ROM／IRQ／memory／OTA契約仍未證；本輪保留原完整goal。
