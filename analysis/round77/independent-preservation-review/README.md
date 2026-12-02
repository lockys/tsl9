# R77 finite lookup data — independent preservation review

審查結果通過，`findings=[]`、`target_ready=false`。本次只審核 frozen R77 stage，沒有執行 compiler／linker／native producer、原始或重建韌體、emulator、網路或硬體，也沒有操作目的地產品或既有封存。實際 parent producer 的 PASS 收據與本審查獨立讀取 ELF／來源所得的結果分別記錄；不將 stage 稱為目的地或原機驗證。

唯一新增的資料是已明示准入的 `[0x19B70,0x19D20)` 432B 一個 readonly carrier，以及兩個 strong／default-visibility `OBJECT` views：`__tsl9_opaque_address_19b70` 416B／offset0、`__tsl9_opaque_address_19cb0` 112B／offset320。CB0 的實際 first-read 範圍為相對 offset16..111；其前16B已在B70的已證明讀取聯集內。compiled ELF 的 carrier／兩個 views 各自 hash 都與 capture metadata 一致；沒有新 relocation 落入此純資料 carrier，沒有新增可執行 section 或函式。審查未從原 BIN 重新選取任何資料，也沒有輸出 payload 值。

| 獨立檢查 | 結果 |
|---|---|
| 原618個實體 code bodies／707個 FUNC names | 每個名稱的 size／type／binding／visibility、完整 code bytes、original VA 均相同；unit內原236 bodies／263 names亦相同 |
| 原89個 hidden FUNC aliases | 名稱、metadata、same-body bytes／original VA 全保留；unit內27個entry aliases保留 |
| 原174份 C/H | 173份 whole-file 完全相同；`target_dependency_closure.c` 的完整 R76 1082150B prefix 保留，僅在 EOF 追加3453B |
| 原37個 component objects | 36個 whole SHA 相同；只有 dependency-closure 資料容器改變 |
| 原3023B RO | 各 section metadata／SHA 全相同；新432B使不含 opaque initializer 的 RO 合計3455B |
| Vector／IRQ／reset／入口／GP相關 code | 包含於完整618-body bytes／original-VA核對；vector另證82 words／328B完全相同，62個 `R_RISCV_32` pointer references保留 |
| 原4591個 relocation | 數量與原site/type/target全部保留，只有 C992 HI23 對19B70、CAB6 HI23對19CB0，由舊UND變成同原數值VA的defined OBJECT；兩個LO24 own-anchor不變 |
| Memory層 | 38個zero-size RAM aliases與35152B NOBITS metadata保留；opaque136B initializer不選內容，整個既有memory-unit SHA及initializer receipt hash保留 |
| 嚴格連結 | platform／layout剩49 UND，memory剩11 UND且strict link仍拒絕；沒有假provider或dummy |

`__tsl9_opaque_address_19d10` 仍為真正 UND。新增carrier偶然含其前16B，並不能供應已知row5所需的offset80..95。剩餘 memory UND 是19A78、1A2D0、1A300、1A30C、BLE service callbacks、19D10、1A18C、1A7C8、RF queue lookup、ROM entry與stack top；不改寫這些必要義務。

兩語 stage 的 actual artifacts 相同：

| Artifact | Bytes | SHA256 |
|---|---:|---|
| Unit | 147948 | `87b9f9f4d437bd27df7398a210af9182a207d2a0e0753649245ba35e4059a22d` |
| Platform | 314808 | `a484f81cfda535ecf01b55e271da243b100f750be8ea28768db86fd3cf830f59` |
| Layout | 301060 | `3050ed6bd65853dac013c2754f7ab245e2613a55d264d693dd4975ec5cd612b7` |
| Memory | 301476 | `04c9415abb98e8f61cb888ecd21fcf3ee6dcb1a3691cfafcbc2f00691e120d58` |

Parent host C／C++ 收據各記2540 checks／0 failures；本審查只核其收據、exe hash及source guards，沒有執行它。public exports為403 FUNC＋33 OBJECT＝436，hidden FUNC aliases為89；FUNCTION／OBJECT類型分開計數。

`auditor.py --final` 可重現此只讀檢查。它使用已封存R76的純ELF讀取 helpers，按各原始section／function mapping計算VA，逐一比較code與metadata，將全部section／body證據規格化為contract hashes，並列明兩個U→D變化。原RO只做hash比較，initializer section選取由reader明確拒絕。`review.json` 保存完整來源ledger、兩語各層artifact identities、實際UND／provider／RO hashes及input guards。`final-audit.json` 列其餘三檔bytes／SHA、read-only checker exit0與stage-only phase，自己不自我hash；封存後此四檔停止修改。

有限view／code保存與static link不證明原物件分配邊界、實體ROM／RAM／provider ABI、MCU／PCB、實際初值、ROM可呼叫性、stack／IRQ安全、BOOT／OTA兼容性或原機執行成功。本次沒有產生可燒錄BIN。
