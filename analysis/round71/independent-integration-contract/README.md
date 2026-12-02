# R71 AEEC callback：獨立整合契約

本包只由 R70 retained source／receipts 與限定的 `AEEC..AF18` capture 推導預期，不審查尚未收到的新實作，不讀 original BIN／canonical／資料，不編譯或執行 target。精確計數與拒絕條件見 [contract.json](contract.json)，來源 hash／原 site metadata 見 [evidence.json](evidence.json)。

新增本體是44B／14指令，無 call、PC pair、data operand relocation、ROM呼叫、heap操作或 stack frame。當 `a1&1==0`，`a0=0`；另一分支依序讀寫 GP+193／194／195 三個 byte，只有原 byte unsigned<=2 才加1並寫回，再回傳完整 raw `a1 XOR 1`。不把這個回傳收斂成布林，也不由名稱／mask推定是哪種車輛事件。GP+192 本身不由 callback 寫入；外部修改與 IRQ併發仍未知。

AF18 caller 的既有契約是：AF44 HI23／AF48 LO24 把 callback 地址放進a0，AF4C間接交付 resident slot40080；回來AF4E只保存a0低8位，後面tail交付另一個resident slot。新本體只關閉這個地址義務，不證明ROM有呼叫它、原型或事件意義。AF44不是新增 direct call，也不是新 relocation。LO仍指向同一個HI anchor。

| 層次 | R70 baseline | 加入此本體後預期 |
|---|---|---|
| feature unit |27 bodies／746B／241原指令／17UND／59relocs |28／790B／255／16UND／59；public1→2，既有3hidden不變 |
| platform |284physical／328FUNC names／70public／44hidden／218UND／1830relocs |285／329／71／44／217／1830 |
| code-only layout |287 output groups／RO1441B／218UND |288 groups／RO1441B／217UND；舊groups保持、新增44B獨立code group |
| memory layer |37storage bindings／181UND／RO1577B／NOBITS35152B |37／180／1577B／35152B；無新RAM／initializer |

這是沿用現行每個新完整本體獨立group、舊groups保留的契約；不是對 LLVM container 檔案大小的預測。新增 body 不帶 reloc，因此1830總數保持，只有既有AF44 HI23 target從U變D。AF48 LO24 anchor、其他所有site／type／addend與原 code／RO 保持。memory layer baseline平台hash必須綁實際新platform；不能拿R70舊SHA驗新產物，亦不能改少一個UND就視為通過。

source preservation 必須按完整bytes：舊 `target_feature_init.c` 27069B、SHA `1ec8976673abe9d7c85e23bc0f3955b180f3cc5d9f47db81f950f54f544d05b1`；H293B、SHA `3e423d5bd0e2ac3f710ef5c5629c7c1f473fcdc0b4ab736f3053cf2d5ab15b33`。C已有 extern-C `void tsl9_runtime_unported_aeec(void)`；可在完整prefix後附加同名 naked definition，毋須改舊宣告、指令、aliases或製造另一份alias/body。header可保持原樣；若新增public宣告，同樣只能在完整舊prefix後加明確C linkage區塊。C/C++須是同一個strong、default visibility的實際函式symbol。

新的 source guard 必須保留舊完整prefix證據，新增 current whole-source SHA，而不是把舊whole-source hash改寫為新檔身分。callback capture／scope、verifier、known-layout JSON／LD與巢狀include、memory plan、平台receipt與實際工具身分都要在新producer綁定。schema／count guards需承認新body，但檢查依據仍是完整44B與所有舊body，不可用放寬比對或成功stub換取綠燈。

GP+193..195皆在已表示的原BSS範圍內，故不新增storage symbol或heap配置；這不證明實體GP／RAM、初值生命週期或provider。R70的37個storage bindings、opaque136B initializer來源與35152B NOBITS必須逐項保持。`stack_top`、ROM handoff、其他opaque Flash／callback等真UND仍在，strict final應精確拒絕剩餘180個memory-layer UND。

有序init已知direct圖仍是120body／159sites；AEEC是地址傳遞，不因新增本體就被證成ordered direct execution。若沿用同一frontier query，地址義務8symbols／10sites減此單一AF44，預期7／9；這不是完整間接呼叫圖或實機callback證明。

有限 metadata 反例見 [validation.json](validation.json)。本包不代替後續新原生實作審查；封存見 [final-audit.json](final-audit.json)，封存後停止寫入。
