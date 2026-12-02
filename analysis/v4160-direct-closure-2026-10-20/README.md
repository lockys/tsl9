# ID2966 direct closure：真實本體與剩餘資料／間接依賴

本輪從actual direct-control UND選36個入口，捕獲2270B；新直接引用又證明191C6的程式用途，追加90B真body並保持原NOTYPE0地址身份。共2360B／37個物理sections／37FUNC＋1NOTYPE view，不能把38個providers當成38個已還原原始函式。

整合18732B code、459B RO、1293RELA、220個非空allocations。35160B NOBITS RAM及27個views不變。Strict link仍拒絕24個UND；ROM40000有直接控制引用，其餘23個身份目前只有materialized引用。其餘間接域、資料extent、原機與OTA條件仍未閉合。

- [native/README.md](native/README.md)：raw／r2 CFG、37個本體、relocations與實際負例。
- [materialization-review/README.md](materialization-review/README.md)：前層取址身份的有界consumer證據；不提供本輪native RO或table targets。
- [integration-review/README.md](integration-review/README.md)：獨立actual ELF、舊storage／符號／1191筆引用保留及新增102筆引用審閱。
- [REPLAY-NOTES.md](REPLAY-NOTES.md)：支援的D fresh入口與歷史W取證路徑界限。
- [NEXT-WORK.md](NEXT-WORK.md)：原始完整目標的未解項目與下一步。

目的地destination-verification.json會另外核對fresh D編譯與actual產物hash，不以W PASS代替D結果。C11／C++17加RV32 inline assembly靜態重建不代表原始C原型或原機行為全部已恢復；沒有RV32執行／模擬、網路、硬體或刷寫，尚無可燒錄重建BIN。
