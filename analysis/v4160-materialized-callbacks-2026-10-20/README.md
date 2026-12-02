# Materialized callbacks：35 個有證據的條件入口

本輪新增2,658B code、229B RO、48個實體配置與370筆 RELA。35個原取址身份以真消費端證明為條件 callable，另捕8個必要直接入口；43個入口所需程式以44段配置，共用 cold fragment 不重配、span holes 不填。原 canonical NOTYPE0 保留，分名 FUNC helpers 不代表已恢復原 C ABI。

`consumer-proof/` 完整盤點59個舊 materialized 義務／93組 HI-ownLOW，提供35個 callable seeds、剩餘24個分類、10630首次 unmasked-u8 讀域及新2658B程式的影響證明。`native/` 提供 C/C++ source、raw CFG、plan、source pins、實際 ELF 反例與 seal。`integration-review/` 的 final review／seal 與唯讀重播是最終合併審查；baseline preparation 本身不能當整合通過。

1A4F4是新本體揭露的取址義務，原本不在60 UND內。保守本地讀域274B＝舊三段15B共45B＋新四段36／1／1／191共229B。新 canonical 在首段 OBJECT36 起點是 NOTYPE0，不配 OBJECT274、不覆蓋原45B；兩個1B原資料也不是可省略的 linker padding。raw counter 在讀取之後才 AND15，不得以較小的34B範圍替代證據。

主專案 fresh receipt：`experiments/tsl9-v4160-startup/build/data-anchor-extension-de76ad7bf40a4255b34fffe96032ec85/verification.json`，SHA256 `acb8df0bcef0e3d104c9c2b79735811d664fa6a8c44d0e7742b23127f77c8865`。55908B code／3244B RO／598 allocations／6672 RELA，25個真 UND仍 fatal。module providers623、code views2、零 storage data anchor1、relative32 expressions534與RAM views27分列。C11／C++17 object及診斷 witness各自一致。

主入口及舊 spec／source／seal保持。frozen engine只證明舊 baseline549 的data-anchor入邊；本輪獨立 `current_anchor_ingress` 必須重掃全部新增程式，另證274B讀域前提及原storage union。D交付先核sealed W證據，檢查舊檔及README備份，再fresh建置並比對W/D實際object／witness，不能把standalone或W結果冒充D交付。

Standalone canonical receipt `native/build/b42f6ce3796e433c896c9eaac22d18b0/verification.json` 的 SHA256是 `09f3d31209b83b76d68f5fc147b497d7b50d73dcf097197b809b15d849d7a136`；每語言49個真 ELF反例，合計98，不能稱每語言98。完整目標與缺口見 `NEXT-WORK.md`，重播邊界見 `REPLAY-NOTES.md`。沒有網路、RV32執行／模擬、硬體連線或刷寫，沒有可燒錄重建BIN。
