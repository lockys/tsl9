# Portable callback與原機ABI界線

BL_API_VERSION=1、BR_API_VERSION=1。BR嵌入RTB／BL；同一runtime.core.context供應所有RAM／ROM effects，沒有第二份RAM。callback descriptor保存靜態readonly C函式指標表與machine context，reserved欄為NULL；不是把19A78等舊數字轉為函式指標。

ROM420被BR攔截：provider收到callsite／task／0及logical arg2={0,0}，另有真實typed binding；original_table_va=19A78只作來源身份。缺role_start不fallback至generic transport。其他ROM effects仍是明示provider。完整硬體provider尚未提供。

這個portable callback有context、flow、known metadata與bounded source view；它與尚未證明的原ROM prototypes不同。RV32表12B與兩個已定義R_RISCV_32只是新C表的layout與relocation證據，不能推成原struct extent或硬體ABI。真正ROM thunk、註冊及IRQ calling convention未閉合，不可cast此表傳ROM。

Table/context可以在caller machine與backend位址穩定、存活期間被保留，供後續非重入callback；role_start返回後實呼已在獨立合成測試驗證。RP borrowed frame、BL U8廣播旗與U16 MTU／known masks則只同步借用，providers不得留存。U8與U16必須是兩個不同且不重疊的caller物件，不捏原SP。

Event view descriptor在入口快照，指向的bytes保持live。callback後重新LHU來源會看到provider或先前RAM store造成的alias變更。BL preserves未知mask、partial prefix、rawscalar及HALT／TRANSFER；BR的TRANSFER會禁止後續不同子引擎activation。

[獨立state](independent-state/final-review.md)、[參數／BR審查](independent-registration/verification.md)及[原機條件](native-target-status.md)提供各層證據。27exports／0undefined不代表function-pointer providers、ROM或OTA已完成。
