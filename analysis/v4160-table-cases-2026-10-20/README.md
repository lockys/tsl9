# ID2966：table cases與relative32整合證據

三張有界表的28／28／32B讀取聯集、computed targets與nested dispatch已追到本輪case-family界限，新增1968B／683條指令與88B RO，shared bytes各配置一次。13個FUNC helpers只是captured entry fragments，三個OBJECT carriers只是已證有限讀窗，原address views保持NOTYPE0。

- [triage/README.md](triage/README.md)：raw／r2 CFG、nested有限域、物理聯集、外出義務與舊tail界限。
- [native/README.md](native/README.md)：真C／C++表示、22個relative32表項、same-site RELA及16個實際負例。
- [integration-review/README.md](integration-review/README.md)：獨立actual ELF與舊220配置／1293筆引用保留審閱。
- [REPLAY-NOTES.md](REPLAY-NOTES.md)：支援的fresh D入口、歷史W路徑與numeric witness界限。
- [NEXT-WORK.md](NEXT-WORK.md)：真實code義務、其他指標／資料與原機目標。

最新20700B code＋547B RO、1559RELA、226非空allocations、27個RAM views與原35160B NOBITS。92個真UND分為69個ordinary direct、22個materialized與ROM1；不能用新增分支的callee地址當作實作。沒有RV32執行／模擬、網路、硬體或刷寫；沒有可燒錄BIN。

W審閱收據與目的地destination-verification.json分開；目的地fresh compile與actual object／witness hash讀回通過才代表交付驗證完成。有限原始碼／指令表示與完整原機功能／OTA相容性是不同證據範圍。
