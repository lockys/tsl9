# R81 independent initial-SP address migration

審查通過，`findings=[]`、`target_ready=false`。比較基準是R81 `prior-product/verification-r80.json`列出的**實際R80目的地artifacts**，新成果只稱為frozen R81 stage。沒有執行compiler／linker／r2、native producer、父或舊auditor、target／emulator、網路／硬體；沒有讀新原BIN／canonical file／body／payload／ROM／BOOT／identity，沒有改D／產品／舊seal。

唯一新增的provider是**已恢復的address-only literal**：`__tsl9_stack_top`為GLOBAL／default visibility／NOTYPE／ABS／size0／value`0x20010000`。不是OBJECT、FUNC、ROM code provider或已配置storage。

獨立從hash-pinned reset契約中僅選已准入的18406／1840A兩row共8B，再由raw bits檢查opcode、rd／rs1均為SP(x2)、AUIPC upper與signed12 ADDI。結果為`(18406 + upper -1030) mod2^32 = 20010000`，8B hash為`1ecb4c7f798777dedf69f8e52cc4dfb255ab8d1bfc282267b4daed710b55d860`。這是原V4.1.00 code的數值契約，不證明該point有實體RAM、stack容量／lifetime／對齊使用安全，也沒有分配numeric gap14000B。

| 實際ELF／source獨立比對 | 結果 |
|---|---|
| 原771個FUNC | name／binding／type／visibility／size／original VA及完整code bytes均相同 |
| 全部allocated code／RO／RAM | sections、metadata、原始compiled bytes與數值範圍均保持；memory668／platform670，不新增code／data／RAM／stack bytes |
| 原4685B RO | 套用保留R32／ADD32／SUB32後逐區logical bytes相同；條件BLE view及既有initializer沒有改值或重複配置 |
| 原5654個RELA | place／type／有效target全部保存，只18406 HI23從U(stack_top,0)變A(20010000)；其餘逐reference symbol metadata與addend相同 |
| LO／ROM | 1840A LO24仍指own code anchor18406；18484 JAL x0仍保留真正`__tsl9_rom_entry` UND，沒有改成ABS40000 |
| 原symbols | 除stack_top有明示UND→ABS變化外，原named／mapping／STT_SECTION／FUNC／OBJECT metadata全部保存，沒有globalize LOCAL或更換code provider |
| 原input objects／active reset | baseline_aliases、callbacks、lookup、ram、tables、compare whole SHA與actual R80相同；active `target_reset_fidelity.c`與exact prior preimage逐byte相同 |
| Memory角色 | 37個late RAM aliases保持；prebound `__tsl9_data_load`仍GLOBAL OBJECT136B／VA1A7E0，initializer實際source allocation仍只有一份136B |

新800B ELF unit本身是0 allocated bytes、0 RELA、0 FUNC。它的非null symbol集合被精確列舉，只包括stack_top ABS literal、一個FILE metadata、`$d.0`非allocated `.comment+0` mapping及`$d.1`非allocated `.riscv.attributes+0` mapping。最後一個經partial link成ABS0；checker只允許這個**新unit marker**的精確投影，沒有以泛化attrs／ABS例外忽略任何原symbol，也不把它當provider。

兩語最終artifacts相同：

| Artifact | Bytes | SHA256 |
|---|---:|---|
| Stack literal unit | 800 | `482288bd63387960752dff51fe49c21788ab1f4fda28c5cdb53fbf520865e131` |
| Platform | 349420 | `b03e558f5779283a68030cb9ee9a98935f71355f478e309aa7701caf0af67ef4` |
| Memory | 335728 | `e60e2df377b398c564e18203de2669da62cb8745309eeb29061aa1c17ff04eab` |

Current19項input guards、compiler／linker／objcopy工具與actual artifacts均核SHA；歷史R80 source guards凡指D路徑，都解析至R81 `prior-product` exact preimages，沒有假稱D的舊source仍current。原BIN／HEX source guards只保留producer已記錄hash，未打開內容。只載入sealed reader的metadata definitions，不重跑其review或producer。

兩語strict link仍實際失敗，fatal UND精確剩19D10與ROM entry。19D10完整raw域仍缺272B；ROM已觀察數值40000仍沒有真實resident executable provider證據。原R77 legacy main verifier與active experiment不同，不能把其11 UND或舊收據當本輪成果。

`checker.py`重現只讀比對；`evidence.json`保留source／preimage bindings、raw-bit整數推導、兩語ELF／RELA／symbol／完整section guards；`final-audit.json`列其餘三檔bytes／SHA與checker exit0，自己不自我hash。四檔一次封存後停止修改，phase是R81 stage-only。

Physical MCU／RAM／stack／IRQ／ROM identity／ABI／callability、最終VMA／LMA及原機Bluetooth OTA兼容性仍未證。沒有產生可燒錄BIN。
