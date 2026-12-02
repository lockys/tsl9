# R72實際原生實作：獨立唯讀審查

**未發現阻斷問題；`target_ready=false`。** 審查的是workspace stage的實際ET_REL物件，不是再次編譯或執行韌體。原六檔`independent-callback-contract`封存的member hashes已回讀保持不變；本審查另封四檔。

## 獨立核對結果

- callback的unit／platform／layout／memory四層，632B完整本體均與既有capture在**僅遮蔽五組HI／LO immediate欄位**後相同。opcode、暫存器欄位、local branches、frame與全部其他bytes保持；沒有把ROM status改成一致布林。
- 285個舊physical bodies／329個FUNC names的body與type／size／binding／visibility全保留；新層為286physical／330FUNC。unit的6個本體也與aggregate一致。34個舊components中33個raw SHA保持，變更容器符合BLE source append。
- 8ED0／8F5A／8F6C三個incoming HI，恰由87C4 UND改成同一真FUNC；五組新增own-HI／LO恰為10筆，總relocations1840。完整normalized ledger與舊圖翻譯＋新增項精確一致，未增補其他直接呼叫或假地址。
- 舊37個RAM symbols的value／size／type／binding／visibility保持；總38bindings。新BDF8是原35152B NOBITS同section內offset32248的**NOTYPE、size0** point，不是新的typed buffer或extent。
- platform218UND；memory180UND。memory集合精確等於舊memory移除87C4、加入opaque19A78；BDF8只有真正section-relative定義。180個名稱與已存在strict final-link診斷完全相符，19A78仍列為未定義，沒有silent dummy／zero／success binding。stack-top仍未由此層綁定。
- 舊已知RO1441B逐section獨立相等。136B initializer另核PROGBITS／ALLOC／size136／alignment4的section metadata；RAM則是NOBITS／ALLOC+WRITE／35152B。**不另選取、解碼或個別hash initializer payload**。

兩語實際物件hash一致：

| 產物 | Bytes | SHA256 |
|---|---:|---|
| unit | 5348 | e4894fed449824fac334ad1ccce25280abb99080d4d2e5734b2a3e2607286344 |
| platform | 142676 | 36b5fb0ca0f4efcb23329b9387fcec253bbde4eccde515e221b2e732f8ffcbe0 |
| layout | 137392 | 92e7d5a7500ff8ab9fa6b94c926c6dae3c8e36b94f5eb591344bf71e2e20b369 |
| memory | 137808 | 7f958cfed441e50a5427e31c1325f022ac9823223999d69e759a0868cf73489b |

[機器審查結果](review.json)保存每個實際來源、物件及診斷的hash；[auditor](auditor.py)採小型ELF metadata reader，明確禁止選取initializer section payload。整個產物的opaque SHA會涵蓋檔案身分，但不是個別初始化內容分析。

## 保留producer證據與本次限制

BLE舊source prefix27660B與memory舊source prefix6778B，均以完整來源prefix SHA核對一致；分別只append15960B／245B。memory prefix作為opaque整份來源保存，沒有解析其中initializer bytes。這個prefix保存與whole-artifact身分，再加上保留producer的`opaque_initializer_preserved`結果，是本報告對136B內容保存的證據來源；**未冒稱獨立選取payload後做byte equality**。

host C／C++各2540checks／0failures是既有producer結果。本審查核對receipt與exe身分，沒有啟動exe、compiler或linker；沒有重新執行target，也沒有讀新原BIN／canonical／descriptor／ROM／初始化內容。原有ROM與caller契約保持opaque，地址綁定不能證明實際callback invocation、buffer ownership、physical provider、BLE／OTA或硬體相容。

歷史baseline固定R71／400files／264inputs，manifest699cfc16…59854，改動來源與舊layout均綁R72的`prior-product`，不用已更新D冒充舊來源。父方已通知D完成R72 product-copy／403files；本包最後snapshot只記錄當時實際manifest身分，不承接或認證目的地11項jobs，也不把尚待發布的analysis／verification當成已完成。

原六檔不改，父stage、產品、helpers與舊seal均不寫入。四檔最終收據含`sealed=true`、`findings=[]`、`target_ready=false`及每個member的file／path／bytes／SHA，見[final-audit](final-audit.json)。
