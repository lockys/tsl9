# R80 independent native migration review

本審查通過，`findings=[]`、`target_ready=false`。比較基準是 `R80/prior-product/verification-r79.json` 記錄的兩語**實際R79目的地artifacts**，不是以stage冒充已交付成果。新成果只審核frozen R80 stage；沒有執行compiler／linker／r2、native producer、父auditor、target／emulator、網路或硬體，沒有讀新原BIN／ROM／BOOT／identity payload，也沒有修改產品／D／舊seal。

獨立從實際ELF與來源核對：

- 原771個FUNC的name／type／binding／visibility／size／original VA以及完整bytes全部保存；所有原executable output sections的整段bytes與metadata也相同。兩份code input objects的whole SHA與實際R79相同，沒有重做opcode bitdecoder或原生build。
- 全5654個RELA的place、type與有效`S+A`／target意義保存。唯一UND→defined變化是11EB8 HI23對`__tsl9_ble_event_ro_1a2d0`，其LO24 own-anchor保留。原target symbol的LOCAL／GLOBAL／type／visibility／size亦逐項核對，沒有globalize LOCAL、刪除reloc、absolute-PC假provider或吞掉真正UND。
- 原4633B RO在original VA套用保留的R32／ADD32／SUB32後逐section logical bytes相等。新RO合4685B，僅增加48＋4＝52B；compare unit正好兩個readonly fragments、0FUNC、0RELA，hash與明示capture相符，沒有print raw values。
- `[1A2D0,1AB6C)`2204B carrier只由**13個原始input leaves＋2個新gaps**直接coalesce一次。每leaf於LD恰出現一次，所有葉子raw bytes依source VA串接後，與platform／memory carrier bytes相同；沒有把上一層coalesced carrier再當leaf重疊配置。
- 1572B view `[1A2D0,1A8F4)`及完整2204B union的logical hashes均符合capture；既有632B suffix保留。全memory共668個allocated sections，原136B initializer只有一份實際allocation；`__tsl9_data_load`仍為GLOBAL OBJECT136B／original VA1A7E0。只有37個late RAM symbols由原NOBITS unit提供，與已prebound的data_load角色分開核對。

有一項**預期且精確限制的container metadata變更**：原匿名LOCAL/STT_SECTION於1A300、1A30C、1A318、1A334、1A33C、1A358、1A378、1A76C這8個生成容器，合為1A2D0的1個生成容器。因此**STT_SECTION multiset並非不變**。父方已確認這是明示8→1 coalescence契約；checker只允許這8個變化，原named／mapping／FUNC／OBJECT metadata及所有relocation的original VA／P／type／`S+A`／actual target均保存。SECTION referent如需rebase，只允許上述原container→1A2D0，並核addend補償後target完全相同。

Compare unit新增的普通linker metadata也逐一對表：兩個LOCAL fragment OBJECT、其新mapping／FILE symbols及A2D0 GLOBAL OBJECT view。新非allocated attributes mapping symbol`$d.3`經partial link成ABS0是該新unit的工具生成metadata，沒有原symbol被改成absolute provider。原有mapped／section symbol的保存與這些新增symbol分開檢查。

兩語最終stage artifacts相同：

| Artifact | Bytes | SHA256 |
|---|---:|---|
| Compare unit | 1080 | `f72b91a340b54941276016eb4125a04f81cb634173a3b38a7d3ec4c6c3a4e32f` |
| Platform | 349336 | `7471787af802e76ae5aa9e92fcfc80a275e599fafc30539ee7fb40a40d17aab0` |
| Memory | 335640 | `32f5a12ed33ecae7068b816d3363dd3ff92e26f908df13b0ab326ccd40e4e96e` |

Strict-link收據兩語均明確失敗，剩3個fatal UND：19D10、ROM entry、stack top；沒有產生可燒錄BIN。1572B是**條件source view**，仍以前提「正常ROM return、所需callee-saved regs、candidate byte-count／no-overread、valid pointer／stack」為限。原header未證byte units或no-overread，實體ROM identity／ABI／extent、RAM／IRQ／stack／final VMA/LMA與OTA兼容性均未建立。

Current17個input guards及工具／artifacts逐一核hash。R79歷史producer／baseline source guards凡指向D下的source，均改綁R80 `prior-product`的exact preimages，保留原path、resolved preimage、SHA；沒有假稱D舊source仍current。Binary source guards只記錄parent原hash、不打開payload。保留的reader只載入metadata helpers；沒有重跑任何舊producer／auditor。

Reviewer checker在完成前曾停於schema／projection假設：兩份sealed契約的欄位不同、reset一個output group含多個input pieces、FUNCTION API回傳dictionary、新provider被重計及新attributes mapping的ABS0、37late RAM＋1prebound data_load。實際診斷先保存在本worker evidence，再修正checker；最後兩語全部通過，沒有因這些checker錯誤改native input或重跑producer。`evidence.json`保存診斷與精確8→1契約澄清，不改舊seal歷史。

`checker.py`可重現只讀比對，`evidence.json`保存各層ELF／source provenance／RELA／RO／leaf與symbol規格化證據；`final-audit.json`列其餘三檔bytes／SHA與checker exit0，自己不自我hash。四檔封存後停止修改，phase仍為R80 stage-only。
