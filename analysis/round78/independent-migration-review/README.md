# R78 additive migration：獨立 stage review

本包只審核 `experiments/tsl9-lookup-domain-closure` 的 additive C/H/LD/JSON／verifier與保留的 C、C++ producer產物，不重跑parent producer、compiler或linker，不執行／模擬RV32。已封存的 overlap mechanism研究與產品不修改。本包不開原BIN／carrier／canonical；只核已明示准入的兩個1298B compiled RO windows及既有compiled bytes／metadata。

`evidence.json` 由獨立ELF解析與metadata計算產生。其 `passed` 需要實際producer檔案已存在且source／object hashes吻合；不把尚在running的producer或parent auditor的宣告當結果。所有結論以 evidence與finalseal為準；在 `final-audit.json` 出現前，本研究尚未封存。

checker核對舊R77 platform的662 allocated sections、618 physical functions／707 FUNC names之bytes、原VA、binding/type/size/visibility與所有OBJECT保持。3455B舊RO逐區間保持，4591 relocation逐site/type及**解析到原VA的target+addend**比較，包括LOCAL、GLOBAL、section、anonymous、absolute與LO anchor；只允許四個已明示HI20 UND→defined transitions及其後37個RAM alias綁定。無名null target不會被忽略。新 lookup unit只有15個真差集fragments／1118B、沒有relocation；兩個union parts必須無hole且不重疊，不能以padding補原資料。

實際兩語獨立回讀已 exit0／PASS，沒有blocking finding。使用的明確producer run為 C `a48ca4ca48b7479c8241d41c022958b1`、C++ `dae4e2d9876f40e2bf705fe3c9ec4530`。兩語 platform315808B／SHA256 `71370adb8d9a5c377d9bf75913b1c994450b13d28a43a906559a08794c174103`；memory302388B／SHA256 `f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8`。lookup／RAM unit的hash也兩語一致。先前wrapper對不存在的baseline欄位與LD ASSERT grammar的失敗由parent保留在舊build run；本包不把它們當成功，也沒有代為重跑。最終兩份producer重用成功R77 platform，對其source hashes與實際ELF重新核對。

四個GLOBAL DEFAULT OBJECT views包含三個finite lookup和 `__tsl9_data_load`，只在coalesced output後驗完整view bytes與extent；standalone fragment aliases可能超出input section，不能把那個中間unit當完整provider。views的數字大小表示所選read window，沒有恢復原始C type／object extent。

12個既有semantic ADD32/SUB32仍保留。對兩個已admitted compiled windows，checker只在記憶體中依original numeric target套用這些relocations，再與capture SHA比較；不重讀原carrier、不列印payload。136B initializer用其原已保留hash核對，同一numeric span只配置一次。最終RO4573B，相較舊memory3591B增加982B；這是配置結果，不能當實機功能進度。

memory source的完整R77 preimage必須與舊實際receipt identity相符，刪除的initializer文字需match專用hash；新source除明示新增comment與該刪除外，其餘statement逐byte保持，header亦保持。此處明確是source refactor，不能稱舊memory完整prefix未變。`data_load`仍RO OBJECT/136B，`data_start`仍NOBITS destination OBJECT/136B，37晚綁＋1預綁；RAM35152B保持，不能混成假resident provider或恢復pointer types。

strict最終link必須實際非零，且log恰有8個真remaining UND，包含ROM entry與stack top；沒有ignored UND、綁零或dummy provider。仍為ET_REL，未證finalVMA/LMA、實體RAM／ROM／IRQ／stack、MCU／PCB、BOOT或OTA。`target_ready=false`。本包是staged additive pipeline review，不宣稱目的地已發布或實機驗證。

有限host metadata countercases確認：把正常target改成匿名null+2、刪去semantic relocs、重複同一allocation span都會破壞比較。這些不是target執行測試。封存後 `audit.py --verify` 僅回讀member/input identities，停止修改四個non-build檔。
