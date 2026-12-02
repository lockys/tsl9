# Opaque entry 契約與條件式分派器

本輪從已交付的599配置／6672RELA／23UND基線繼續，保存原 registry-consumer 的
96-byte 原始控制流片段，同時保留未知 canonical 用途；不以候選 SDK 補原機 ROM。

- `body-triage/`：十個假定入口的 bounded 診斷；僅901A有本輪採用的既有回呼消費作用。
- `data-consumers/`：六個 opaque 資料參數及三個鄰近但獨立取址的 carrier，沒有擴大資料物件。
- `reconstruction-contract/`：為何可以保存條件指令、卻不能關閉原 ROM entry／ABI 的獨立裁定。
- `native/`：96B、38指令、7RELA、單一 NOTYPE0 storage label；canonical901A仍UND。
- `integration-review/`：舊內容保留、current ingress、canonical frontier 與目的地 helper 審查。

`parent-dispatcher-context.json` 是 parent 另以原始 BIN 進行 r2 byte-disassembly 的來源核對。
完整說明見 ROOT `experiments/tsl9-v4160-startup/CONDITIONAL-DISPATCHER.md`。
ROOT fresh verification 已通過：56004B code、3676B RO、600配置、6679RELA；
C11／C++17一致，23個真UND完整保留。ROOT receipt SHA-256：
`b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515`。
獨立審查及交付狀態另以最終independent／D receipts為準。
沒有原機執行、模擬、網路呼叫或燒錄；target／ABI／native-BIN／OTA readiness 仍為 false。
