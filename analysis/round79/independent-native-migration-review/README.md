# R79 native migration：獨立 instruction-bit 與 relocation review

本包只審 final staged C/C++ producers，不重跑compiler／linker／parent auditor，不執行或模擬target。原始指令僅取自已准入的 `native-code-capture.json`；descriptor值只重用R9捕獲。沒有開原BIN／canonical／ROM／新未准入資料。parent r2 opcode與 `relocated_mask` 不作解碼oracle。

獨立bit decoder從RV32 JAL／BRANCH與RVC JUMP／BRANCH的實際位元位置還原signed immediate、rd／rs／condition bits；AUIPC＋下一個I或S instruction直接解20-bit upper、signed12-bit lower與register關係。13個手寫control encoding vectors、I/S signed vectors與bit mutation檢查分開驗證decoder，沒有用compiler輸出當預期值。其他instructions只宣稱width／完整bits保持，不推未解vendor指令或硬體行為。

每一原instruction與compiled section對應：只有自行算出的immediate mask可改，其餘register／opcode／width bits必須完全相同。每個reference site的實際RELA種類、target原VA與LO anchor都與bit decoder一致；明確拒絕absolute raw-PC providers。parent mask／target metadata只在獨立推導後做額外一致檢查。3323個instructions中應有319 BRANCH、264 JAL、156 RVC JUMP、66 RVC BRANCH及101 AUIPC pairs，合1007 code relocations；數量與結論以實際evidence為準。

23個physical emission regions只配置9868B一次，所有source PC唯一，41個entry aliases都指向真region內的原entry PC。entry是code view，不能把其大小等同所有跨shared-tail CFG bytes，也不能把41個alias另當41份physical allocation。舊707個FUNC的raw bytes／size/type/binding/visibility／原VA保持。16個新增舊code名稱必須是GLOBAL HIDDEN NOTYPE／size0的section-relative alias；原LOCAL FUNC不globalize、不改bytes、不變ABS。patched baseline的完整symbol multiset與all4591 relocation meanings均獨立比較。

兩個既有switch tables共96B，以24組ADD32/SUB32（48 relocations）保留原relative offsets與每個case target。四份12B descriptor以8個R_RISCV_32指向真FUNC，另4個source-observed null維持0且沒有假relocation；原pointer words在original-VA ledger解析後須與R9 hash相符。新增條件12B `19A6C..19A78`只核已准入capture hash，valid/nonwrapping stack前提與true object extent未知不被消除。

完整新relocations為1007 code＋48 switch-table＋8 callback＝1063，總5654。舊R78 logical RO包含96B由literal轉semantic的區段，須在original numeric VAs套用data reloc後比較，不能假稱placeholder bytes與舊literal table直接相同。metadata的coalesced parts應如實為1B prefix＋68B JT＋28B JT，舊97B LOCAL OBJECT view仍保持其原size/type/位址與logical值。

核對新舊 RO／NOBITS與全部allocation intervals，136B initializer仍只配置一次，35152B RAM與38個memory名字保持；37個late bindings與prebound load角色不混同。strict final實際拒絕D10、A2D0、ROM entry、stack top四個真UND。RO4633B／675 allocated sections及771 FUNC names都是staged artifact資訊，不能當實機功能、final VMA/LMA或OTA進度。

此包保留完整source／artifact guards及R78 source preimage identity；不覆寫舊sealed scopes，不宣稱目的地已更新。`target_ready=false`，physical ROM ABI／callability、IRQ／stack、BOOT／MCU與OTA相容仍未證。四檔封存後停止修改，`audit.py --verify`只做hash回讀。

初次host checker實際exit1：完成C指令／code RELA／舊LOCAL alias核對後，舊OBJECT迴圈誤將SHT_NOBITS當有檔案bytes送給R78 `mapped`，因此觸發`section type !=8` assertion。修正僅將NOBITS OBJECT改核同一原位址、size/type/binding/visibility及兩側皆NOBITS，不捏造零bytes；沒有修改native source或重跑native producer。
