# R29：BLE生命週期、參數回呼與portable綁定

新增 [ble_lifecycle.c](../../experiments/tsl9-contract-model/src/ble_lifecycle.c) 及 [ble_role.c](../../experiments/tsl9-contract-model/src/ble_role.c)。仍追求原硬體可接受的藍牙OTA BIN；**本輪是原生C來源、host證據與ET_REL，沒有可燒錄BIN**。實際交付完成另存analysis/round29-delivery.json。

## 本體移植與獨立證據

BL移植8A3C state callback83條、8778 parameter callback26條、85C0 typed-byte helper12條、13C22 registration helper47條，共168條原本體指令。API名稱描述推論角色，並非已知的ROM正式原型。

[state獨立審查](independent-state/final-review.md)核對state及兩callee共142條，另明列ROM420 caller8條、總150；[參數／註冊研究](independent-registration/README.md)核對8778及完整初始化／相關函式的較廣靜態範圍。額外只讀研究不能算成已移植startup。

state連線先寫GP transport handle，post後重新讀task／handle交ROM216；247使用真正U16物件，廣播開關是另一個U8物件。ROM216返回後重新查容量決定廣播。斷線先SH FFFE、廣播，再從原source live重讀handle交13C22清App auth表；不沿用舊handle、不混淆GP transport與C790 app slots。不添加原碼沒有的FFFE有效性gate。

8778保留raw32 handle／latency／timeout，interval只使用low16(interval-12)，12..24範圍且latency0／timeout200才不排程；其餘fresh讀task，tail ROM88(task,4,4800)。回傳保留rawhandle或provider scalar；未知資料到實際branch才消耗。

## 實際C指標與明確未證部分

BR讓ROM420走typed role_start；logical arg2清為value0／known0，原19A78僅作binding身份。generic transport收不到420，缺provider就停止。portable descriptor內兩個真實C callback與reservedNULL，可在穩定machine存活時保留，接回同一RAM的BL／RTB。主host測試實呼callback、建立連線／App slot、產生A0、提交mock分塊、排程參數事件及斷線清理。

這個帶context、flow與known metadata的portable型別**不是resident-ROM table／callback ABI**，不可直接cast傳ROM。原19A78目前只讀到12bytes={8A3C,0,8778}；完整extent、prototypes、無context target thunk及IRQ呼叫規則仍未知。[binding合約](callback-binding.md)與[獨立參數／BR驗證](independent-registration/verification.md)分開記錄。

## 驗證範圍

[主host結果](test-results.json)：BL／BR新測試及BT／RTB／DR回歸共5 suites／10 runs，每語言23組1,633 checks、0失敗。沒有重跑所有歷史suite；目的目錄只重跑根目錄verification-local.json所列範圍。

[native結果](native-build-results.json)：BL C／C++4,268／4,560 bytes、5exports、0relocs；DA＋RP＋DR＋BT＋RTB＋BL＋BR部分連結27,236／29,460 bytes、27exports、67defined relocs、0undefined／writable allocated section。新portable table的readonly12B含兩R_RISCV_32函式relocs及NULL保留欄；這只證明C指標連結關係，未證明原ROM相容。providers是function pointers，零undefined不代表它們已實作。

[BL RED](lifecycle-red.json)與[BR RED](role-red.json)保留實際compiled stub失敗；RED revision hash不當作現行實作。[範圍與限制](issues-and-limits.json)保留本體／額外研究界線，沒有放寬warnings／undefined guard或安全限制。

## 初始化與原機缺口

8E82原init註冊87C4三次：先GP165，再GP156／160；GP165的event8在slot比對前觸發ROM420。其後還註冊85E2到GP152。完整init另有19736、1986A、9058、12388、173BC等callee，不能用三次註冊片段稱為完整startup。ROM304另用19A94={0,8B2E,0}的GATT table，與role table不同。

這些startup／GATT native binding仍未移植；精確MCU／PCB／ROM、memory placement／IRQ／linker、外設runtime及OTA接受／恢復也未證明，見[原機條件](native-target-status.md)與[目標進度](goal-progress.md)。舊host models／RTB單獨入口仍保留，不等於本輪BR portable path。

固定server V4.1.00非使用者V4.1.60 dump。沒有網路、私有上傳、原BIN執行／模擬、硬體連線或刷寫；R23–R28封存及固定輸入保持。
