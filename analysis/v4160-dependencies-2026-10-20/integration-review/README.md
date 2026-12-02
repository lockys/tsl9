# Main／callee 原生整合獨立審閱

**PASS：沒有 native artifact 或 verifier blocking bug。** 固定 receipt 為 `build/dependencies-38c2437f62de4add89e8cc4a99cd9a58/verification.json`。原始 source／tool／baseline hashes 已逐項核對，實際 C11／C++17 ELF／symbol／RELA 與原 BIN 另由 reviewer 自己的 parser 檢查；沒有執行 parent producer／compiler／linker／RV32、模擬、網路、硬體或修改 D/source。

## 實際產物核對

- 九個新增 provider：main18B 加八個 callees366B，均是正確 section-backed STT_FUNC、原 section/value/size；無 ABS 實作替代，沒有 dummy body。
- 26 個非空 allocated sections，1706B code +456B RO =2162B file-backed source bytes；全部在固定原 VA 對回 ID2966 BIN，且所有原始區間互不重疊。只有一個35160B NOBITS carrier。
- 八個 RAM views 皆為同 carrier section、NOTYPE／size0；新增C038恰為carrier+0x8038，沒有新storage或假資料值。
- 223 semantic relocations：舊211全數維持原角色，加main2與callee10。新 direct branch／jump 全部以原bits獨立解 immediate，核對精確relocation位置／type／target。
- 新C038 PCREL pair 的原bytes `9798ff1f93886846`，highPC12BD2／lowPC12BD6，重新以AUIPC+ADDI計得2000C038；LO12_I anchor真指向同section的high指令，沒有把資料base當callback provider。
- 原reset／clock／initializer／vector／handler storage及舊211relocation角色保持；clock仍是真FUNC234，vector_base仍是指向328B captured object的size0 NOTYPE，沒有被新numeric witness覆蓋。
- Merged恰三具名UND：`__tsl9v4160_call_8180`、`__tsl9v4160_call_9250`、`__tsl9v4160_rom_entry`。兩個strict log只報這三項、exit非零，沒有strict ELF。
- ADDRESS-WITNESS-ONLY只給這三項ABS數字以對原bytes；沒有提供其程式。Witness不是候選韌體、可執行／可燒錄成品；沒有BIN。
- 保存的真實COUNTERCASE-ABS-main.o與正常merged只有symbol shndx的2B差異；獨立使用相同provider條件確實拒絕其ABS main，不是只採信producer的rejected欄位。
- C11／C++17的merged與witness各自逐byte相同。

## 九個新真實provider

| symbol | 原VA | FUNC bytes | 實際section |
|---|---|---:|---|
| `__tsl9v4160_call_81b0` | `0x81B0` | 26 | `.text.tsl9v4160.callee_81b0` |
| `__tsl9v4160_main` | `0x9008` | 18 | `.text.tsl9v4160.main` |
| `__tsl9v4160_call_93ee` | `0x93EE` | 34 | `.text.tsl9v4160.callee_93ee` |
| `__tsl9v4160_call_12bc8` | `0x12BC8` | 92 | `.text.tsl9v4160.callee_12bc8` |
| `__tsl9v4160_call_18d78` | `0x18D78` | 164 | `.text.tsl9v4160.callee_18d78` |
| `__tsl9v4160_call_18e86` | `0x18E86` | 10 | `.text.tsl9v4160.callee_18e86` |
| `__tsl9v4160_call_19272` | `0x19272` | 16 | `.text.tsl9v4160.callee_19272` |
| `__tsl9v4160_call_19282` | `0x19282` | 20 | `.text.tsl9v4160.callee_19282` |
| `__tsl9v4160_call_19296` | `0x19296` | 4 | `.text.tsl9v4160.callee_19296` |

`12BC8` 保留first RET12C1A後的12C1C..12C24可達loop／epilogue跳轉；`18D78`保留RET18E06後的18E08冷尾及18E12路徑，直到18E1C。`19296`保持JAL x0尾跳19282，20B leaf另供一次，未虛構RET／prologue。`19272`保留原polling branch，沒有改成bounded success。上述native byte一致性不是原始高階C型別或可攜ABI重建證明。

## 兩個新增動態ROM呼叫與證據澄清

| site | 原始來源指令 | pointer slot | 未知條件 |
|---|---|---|---|
| `0x81BA` C.JALR a5 | `81B0 b7070400` LUI40000；`81B4 fc5f` C.LW offset124 | `0x4007C` | slot內容、target body與ABI未知 |
| `0x12C0C` C.JALR a5 | `12BFE b7070400` LUI40000；`12C02 fc47` C.LW offset76 | `0x4004C` | slot內容、target body與ABI未知 |

原封存callee-plan的單一`ROM_call_table_slot_numeric_address=0x4007C`欄位只描述81BA；不能套用至12C0C。已回報並由封存的`callees/pointer-provenance.json`及最新文件明示兩者範圍；本審閱再次獨立解C.LW offset並核對原始slice hashes，澄清已完成。這不改變原始code／ELF／relocation結果，原plan／receipt保持不變。

C038是另一個資料base；本地32×12B的條件存取模式不表示其runtime型別／內容已證明，亦不是12C0C的function pointer來源。

前輪四個動態sites84DA／98F8／994C／18744仍未知；本輪增加上述兩處，因此已捕獲元件至少六處。未納入body的8180另有819C讀RAM0的動態call。三UND只是局部明示直接引用，不能說整份firmware僅剩三個gap。

## 仍保留的界限

main的RET回到entry時保存的ra，ROM handoff／實際return契約未知。8180 loop與9250 call chain／tail17BF6尚未以真body供應；ROM、callback、initializer raw pointers、RAM0/4/8、IRQ ABI、BOOT/root、MCU／PCB／實體RAM／stack／MMIO與OTA均未閉合。ID2966硬體適用性未證實。

## 封存索引

| 產物 | SHA256 |
|---|---|
| dependency receipt | `9ef70567b6416463830963954f09dcb7a3ec7406644a59f2b46a6c668228c51a` |
| vector baseline receipt | `fd5fbe3900b03bb40d95e215f60f08a052ce0bcdc0edc1c6c2748a3c56302bd5` |
| merged ET_REL（兩語言） | `67155a956a7f58cb96169caa0402a307444216dbb0412d922596a5e685716126` |
| numeric witness（兩語言） | `f0b0eb035858373b3564f99ddabe31062b1a65a3e4bed4daf1e21d33ec7cdf86` |
| actual ABS-main countercase | `8f5fea07ed70110f68677387e01fa0f766dca227a94f1b7ebdcc47f67c8923bf` |
| 本review.json | `01245829f6164ad18b1727a36e35045e822849e6f1db2cfc371c7cbdc6ad88ee` |

`inspect.py`是可重做的唯讀review工具，接收此build目錄。`review.json`另保存providers、全部allocations、8 RAM views核對結果、新module各relocation／direct-control inventory與strict log hashes。`gate-review.md`保留建置前gate閱讀筆記；artifact結論以本報告與review.json為準。

補充sidecar SHA256：`e0d506e6f744e855ed0c494f8fb44084d54fd8e5deb22536d5ccd04262026630`。README／DEPENDENCIES.md／analysis README／callee README已讀回並封存hash於review.json；最新入口及歷史各階段、兩個ROM slots、C038 caller-local view與動態未知界限均清楚。
