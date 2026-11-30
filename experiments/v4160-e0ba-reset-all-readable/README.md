# v4.1.60 `0xE0BA..0xE220`：全域「全部關閉」序列與限速請求

`reset_all.c`（僅離線結構化描述；callee 以位址索引的呼叫表示，順序即原始順序）：

- `0xE0BA` `reset_all`：先無條件呼叫 `0xBD00(0)`、`0xFA3C`、`0xFD6A(0)`、`0xFA4A`、`0xFAFE`、`0xF838`、`0xB5C6`、`0xB242`；再依序 14 組「getter 為真才呼叫 setter」：`0x8440→0x17344(0,0)`、`0xA968→0xA6AA`、`0xD314→0xD2EE(0)`、`0x181C4→0x1811A(0,3,1)`、`0xC35A→0xBD6E(0)`、`0xCD44→0xCC8C(0,0)`、`0xF7D2→0xF796(0,0)`、`0xF6B0→0xF688(0,0)`、`0xF714→0xF6EC(0,0)`、`0xF78C→0xF750(0,0)`、`0xF6E2→0xF6BA(0,0)`、`0xF746→0xF71E(0,0)`、`0xCC82→0xCC78(0)`、`0xF67E→0xF672(0)`；最後尾呼叫 `0x13D48(0)`。
- `0xE1A6`：kind 為 1..4 才處理；`0xD052()!=4` 或 `0x8202()==0` → `0x9508(0)`；否則取 `now`，距 `GP+272` 超過 1999 時 `0xD05C(3,15,1)`、`0x9FC8()`，並更新 `GP+272=now`。
- `0xE20C`：`timer_start(0xE0BA, 0, 1000, 0)`。

`test.py`（`rv.py`；全部 callee 為邊界 stub）40,000 組隨機 getter 回傳／kind／時間：完整呼叫序列與引數、`GP+272` 最終值皆與預期一致（`verification.json`）。

限制：通過 clang riscv32 C11／C++17 編譯，未與原始位元碼比對；各 callee 的語意見各自批次或尚未還原。`0xE220` 起為含多張跳躍表的大型分派函式（至 `0xEBAA`），留待後續分批處理。僅離線靜態分析。

```sh
python -I experiments/v4160-e0ba-reset-all-readable/test.py
```
