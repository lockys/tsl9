# R66：code placement 的獨立 ELF 契約

R65 atlas 的 **278個physical code records** 全部可對到目前兩語平台ELF的function symbol／section／size。兩語ELF都是138,924B、SHA256=`b5ab804efb533b697e884eb9cc121c2bb42a093f96e8997bd6b073c18cdf1a6d`；有321個FUNC names＝278physical＋43hidden aliases。67個public exports實際為 **66 FUNC＋1 OBJECT（328B的vector table）**，不能把67全當code bodies。

主要blocker已獨立確認：**同一個 `.text` 含兩個相距甚遠的original functions，無法用同一section VMA同時放回原位址**。因此本輪audit通過，但目前input-section mapping仍標示blocked。父方需先拆這兩個source sections，再以新的native產物證明placement；本輪沒有編譯、連結或修改helper／產品／父stage／舊seal。

機器證據：[layout-evidence.json](layout-evidence.json)；具體277個section plans、278個symbol assertions、43個alias／67個export／221UND preservation constraints：[placement-constraints.json](placement-constraints.json)。[audit_layout.py](audit_layout.py) 使用自己的ELF32 parser，只讀atlas、retained receipts、目前native ELF與C/H/PS1 source identities；沒有原BIN、canonical、資料或ROM讀取。69項retained native guards中的 `.bin` 只保留expected metadata，明確不重hash／不讀。沒有network／hardware／target execution／emulation。

## 唯一 multi-body input section

| Input section | Symbol | st_value offset | bytes | Original VA | 所需section VMA |
|---|---|---:|---:|---:|---:|
| `.text`，1888B／align2 | `tsl9_dispatch_mode_8294` | 0 | 10 | `8294` | `8294` |
| 同上 | `tsl9_runtime_unported_14af8` | 10 | 1878 | `14AF8` | `14AEE` |

`8294 != 14AEE`，故單一input section無解。linker wildcard選的是section，不能只以不同output section名稱把同一input section中的兩個function拆開；不能丟掉10B前綴、複製整個section兩次或填fake code來掩蓋。

最小可行改動是父方為這兩個function加獨立section attributes，例如 `.text.tsl9_dispatch_mode_8294` 與 `.text.tsl9_runtime_unported_14af8`；未來物件必須各有正確10／1878B body、期望offset0及既有nonrelocated bytes／relocation semantics。這是**待驗的source split方案**，不是本輪已完成的native結果。R65 atlas保留原樣，新derive mapping要明示只有兩個section bindings換代。

其餘276個nonempty executable sections各含一個physical body，st_value均為0；全部277個code sections的alignment都是2，且沒有prefix、suffix或internal padding。雖然目前「一function一section」對這276個成立，仍不能將它當作未來通則。每個section計畫都保留實測offset與size，以免新padding、merge或alignment改變被忽略。

拆section還會讓14AF8內local case symbols由舊 `.text` 的offset10起點重新基準化。未來ADD32／SUB32表項、LO anchor及內部symbol的值不能用舊section raw offset盲比；必須按owner-relative offset／target identity比較。不要改動canonical或舊producer來使新section看起來吻合。

## Code 幾何與 reset四段

278個原code ranges合28,306B，位於 `[8000,199FA)`；code-vs-code overlap為0。其間有76個holes，共43,880B，**沒有讀取其內容，也不能當作zero-fill／padding／可配置free space**。atlas只描述納入的code，不代表完整原image或code／data全域layout。

reset四段在目前ELF各是獨立section、symbol offset0，可提出精確連續約束：

| Original範圍 | Symbol／section | bytes |
|---|---|---:|
| `183FE..18488` | `tsl9_reset_entry`／`.text.tsl9_reset_entry` | 138 |
| `18488..1848C` | `tsl9_reset_mret_18488`／同名text section | 4 |
| `1848C..18490` | `tsl9_default_irq_1848c`／同名text section | 4 |
| `18490..18492` | `tsl9_default_irq_18490`／同名text section | 2 |

其總和148B，各originalVA恰一owner。`183FE`只要求2-byte alignment；不能讓output `ALIGN(4)`或compiler新增align4把入口推到18400。對四段都驗symbol address、section address／offset、SIZEOF以及端點相接；只驗section名稱或總長148不夠。internal MRET雖可能沒有直接reference仍須KEEP，不能因GC而掉落；既有defaults與43aliases仍各自保留。

## Relocatable placement該證明與未證明的事

每個可行input section計畫可成為明確output section：指定所需VMA、KEEP精確input section，並加入size／symbol位置／alias等assertion；完整原code mapping以JSON為準。本輪沒有呼叫linker或產出`.ld`可執行流程。

對ET_REL而言，應依實際ELF語義驗 **`section.sh_addr + symbol.st_value == originalVA`**，st_value本身通常是section-relative offset。linker expression的symbol值與ELF欄位不能混淆。43hidden aliases必須維持與owner相同section／offset／size及GLOBAL/HIDDEN身分，並對應同一originalVA；67public names與OBJECT／FUNC型別也必須完整保存。

目前221個UND及1818個relocations是獨立從兩個ELF解析出的實測結果，type counts：

| type | count |
|---:|---:|
| 1 | 62 |
| 17 | 609 |
| 23 | 286 |
| 24 | 223 |
| 25 | 63 |
| 35 | 275 |
| 39 | 275 |
| 45 | 25 |

沒有RELAX relocation。未來partial-link不只驗總數，還要保留每項target／addend／type與owner-relative site；所有PC-relative LO仍須對自己的HI anchor，ADD32／SUB32須保留ordinal／target差值。新物件／section可能改index與st_value，因此用raw index或只比1818總數會漏掉錯綁。該proof尚未執行。

固定code section VMA的 `-r` stage仍是**partial ET_REL**，允許221個依賴未定；不等於JAL／HI/LO／table immediates最終已正確套用，也沒有處理所有RO／data／vector／RAM／ROM placement、內容、provider、physical ABI或可燒錄BIN。SOLE public OBJECT的vector table不是第279個code body；本輪只保留其symbol identity／size，不從code atlas偷做完整data placement。

## 身分與封存

基線為R65 live 367files／249inputs，manifest SHA256=`5de9d7a75fd8d18293eaff79809d02842aa0cf3a669ba507a48a2937abc7bdba`。R65 atlas SHA256=`82aa2818db9acdde2b94534ae551c8674b0a715995516a435e730ba304311f97`。source／ELF／receipt guard paths皆在JSON以**絕對來源路徑**保存，沒有新增會在發布後失效的跨歷史round相對連結；README只連本包成員。

[final-audit.json](final-audit.json) 核對143個實際輸入guards（不包含任何原BIN／canonical）與本包5個先決檔案，封存恰6個非build檔案後停止修改。這是before-R66-delivery的R65 input identity；父方後續source split／publication應保留此歷史身分，不把舊producer重標為新產品。
