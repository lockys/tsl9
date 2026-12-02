# R79 BF35 / 19D10 invariant contract

**不能無條件縮小完整raw讀域，也沒有新增provider准入。** 已保留native source可支持「row在0..5」的條件歸納，但其closed-entry、實體ROM memory effects及pointer ownership前提尚未證明。19D10仍須保留真正UND；完整U8讀域4096B對本artifact仍缺272B，不能補零、補dummy、增加guard或把後置mask移到讀取前。

本審查只讀R78實際experimental memory ELF、已保留layout／source／R75 CFG metadata及sealed receipt。該ELF SHA `f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8` 有8 UND、4591 relocation。37個actual native C檔逐一與不可變R77 baseline source guards相符。高層model／host fixture沒有被當作native writer證據；尤其model裡固定row3不等於CEBA完整入口契約。沒有讀新原BIN／canonical／opaque data／identity／ROM／BOOT，沒有編譯、重跑producer、執行／模擬target、網路／硬體或修改產品／舊seal。

BF35的數值identity是`__tsl9_feature_state_bf34 +1`。該symbol是既有35152B NOBITS中的zero-size NOTYPE address point，不是已證的16B物件或型別。實際relocation枚舉出BF34..BF3B的12個HI23：BF34七處、BF35一處、BF36兩處、BF37一處、BF38一處。BF35唯一直接HI引用是CD64／CD68的LBU；這個陰性結果不能排除computed/input pointer alias或ROM的global writes。

| 已觀察writer／來源 | 精確結果與限制 |
|---|---|
| 原reset zero loop | 18442 `SW zero,0(a0)`按numeric BSS `[20004088,2000C950)`清零，包含BF34整word，故正常完成該路徑時row初值0；不是physical reset／RAM成功證明 |
| CEBA..CEDA setter | CEBA／CEBE建立BF34 pointer，CECC `SB a0,1(a5)`直接截取raw a0低8；本體沒有`<=5`檢查，所以獨立入口契約仍為0..255 |
| CEBA五個actual direct callers | A148→3；AB90→1或3；D3D0→5；E074→3；E572→3。`AB32 li a0,1 →AB34→AB36→AB8E→AB90`不能漏算。retained CFG固定點常數分析逐分支join並把call結果視為unknown，仍得上述有限集合 |
| CF26 whole-word store | 從CEDA標準entry的所有到達store路徑，a5為`01000201／01000401／01000501`；little-endian BF35取bits8..15，故寫2／4／5。這是唯一直接relocation-addressed store覆蓋BF35，另有CECC的base+offset store |
| CF4C clear-wrapper | CF50 fresh載入ROM40048 pointer，CF60 tail傳`a0=BF34,a1=0,a2=16`。真正寫入extent／units／zero-fill語意與額外alias effects仍依實體provider，不能直接把raw16當已證memset |

上述已觀察native constant stores加正常zero path的值域聯集恰為0..5。若另外證明：只有標準入口與所枚舉caller能呼叫setter、所有callee／ROM遵守所需register／memory-effect契約、沒有外部／IRQ／DMA／未見alias改寫row、clear-wrapper確實只作正確zero-fill，便可歸納row≤5，對D10只需96B。但**這些是假設，不是本機靜態分析新建立的事實**；不能用此條件96B去綁完整provider。其他integer read域與272B反例不變。

已具體識別的alias／ownership缺口包括：

- CEBA在CED8 RET時仍保留`a5=BF34`；A148、AB90、D3D0為tail callers。CF26→CF30 RET亦保留`a4=BF34`。caller-saved慣例不會抹除值，也不能當作resident-ROM／未知consumer不會用它的證據。這只確認live return-register值，不宣稱已觀察到後續非法使用。
- CF4C明確把BF34 pointer傳入opaque ROM40048。原reset在zero loop後亦有18484→ROM40000 handoff；正常清零並不封閉往後所有memory effects。
- CD22／CD26建立interior pointer BF38，CD36 tail傳給EA36。該helper在保存的s0／a2基址下明確存取offset0／1／2／4，最大width4，不直接碰BF35；但其E0AA／clock calls與未知ABI effects不能因此被排除。這個局部排除不等於全程alias closure。
- 所有numeric HI aliases被枚舉不代表全部write來源都可解析。input／computed pointers、跨呼叫memory effects、未見internal entry與hardware writes仍無closed-world證據；沒有以不存在matching symbol當作排除證明。

具體logical countermodel可保留原控制路徑：已觀察D3D0傳(5,10,1)，CEBA產生`enable=1,row=5,phase=255,countdown=10`。目前opaque-provider契約尚未排除某個外部effect只把BF35寫成255；若如此，下一次CD3A將countdown減成9而非0，row255仍到CDB8。record4低位14便需位址1AD0F。這是**目前弱契約容許的反模型**，不是聲稱實際ROM／硬體會破壞狀態。

保留原raw公式`16*LBU(row)+((record4+1)&15)`：offset0..4095，所需`[19D10,1AD10)`；來源只有`[8000,1AC00)`，可供3824B／缺272B。CDDA的`andi a3,a4,7`只改a3，沒有截小作為row的a4；不能拿它當上界。來源外read是否實際fault、是否有另一份缺失Flash內容也未知。

實際下一步應取得／驗證resident provider的entry與RAM ownership／memory-effect契約，或取得原artifact缺失範圍的合法證據；繼續任意補command bodies不會自動關閉這個義務。此回沒有選取96B或任何其他payload，也沒有把條件caller集合宣稱為無條件valid-program invariant。

`analyze.py`可重現純source／ELF靜態引用、caller有限常數流、SW byte拆解與input guards。所有branch都join；call回傳視為unknown，E0AA computed switch沿用已保留且完整的CFG，不執行目標指令／具體machine state。`evidence.json`列PC、source line、12個aliases、5個calls與明確限制。SCOPE只綁初始2977B prefix／SHA `f7d0802c8c18720944d50d008a86264a86c41ccd7cc93e8266b79959298c498d`；後續append不回填本提案phase。`final-audit.json`保存其餘三檔bytes／SHA、actualchecker exit0、`target_ready=false`，自己不自我hash；四檔封存後停止修改。
