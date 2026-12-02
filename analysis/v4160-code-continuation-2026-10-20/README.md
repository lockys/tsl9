# ID2966 code continuation：離線整合證據

本輪新增47個ordinary direct-use入口的4372B真實指令，保留三個原address身份為NOTYPE0 view，另用同section的FUNC helper表示捕獲本體。50個新providers不等於50個原始函式。C11／C++17與原位bytes核對通過；嚴格link仍拒絕61個UND，尚無可燒錄BIN。

- [native/README.md](native/README.md)：47-root選取、raw／r2 CFG、實際型別與負例。
- [index-writer-review/README.md](index-writer-review/README.md)：正常reset與writer的條件式證據；實際lifetime invariant仍false。
- [integration-review/README.md](integration-review/README.md)：獨立actual ELF、舊配置／符號／RELA保留審查。
- [REPLAY-NOTES.md](REPLAY-NOTES.md)：目的地支援的fresh驗證入口與取證路徑界限。
- [NEXT-WORK.md](NEXT-WORK.md)：完整原目標尚缺的證據與後續順序。

目前16372B code、459B RO、1191RELA、183個非空allocations，含不變的35160B NOBITS carrier與27個RAM views。新module standalone73UND包含舊實作引用，不能當成composite剩餘數量；composite有36個ordinary direct-control UND、24個materialized身份與ROM40000。

目的地analysis最後會以destination-verification.json證明fresh D編譯及hash readback；W審查receipt不單獨替代D結果。原硬體、BOOT／ROM、IRQ、stack、全部間接目標與OTA相容性保持未證實，沒有RV32執行／模擬或刷寫。
