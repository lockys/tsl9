# R67 identity-reader caller and hardware-evidence limits

本包只核R66／R59已保存HAL source、header、unit verifier、native receipt／ELF relocation metadata，以及已保存公開WCH reference。另只guard父方admitted reader報告：18CAA..18CDC，50B／14ops。沒有重新開啟原BIN、canonical、新的原資料／ROM／受保護callee，沒有讀取任何實際identity值，也沒有編譯、執行／模擬target、連網或操作硬體。

基線R66為374files／253model inputs；retained manifest SHA `e3353091e572d32f8a0d13571cd3add5169e06dd465daae91c26b9299b2571c4`。這是固定server V4.1.00重建證據，不是實體模組dump。本worker核此manifest與所用來源，不把它冒認成目的地全產品重新驗證或R67 native產物認證。

## 實際caller、6B目的地與生命週期

[caller-evidence.json](caller-evidence.json)保存所需每個source operand的原PC與行號、堆疊區間、source guards及四份retained native證據。

- 1973C配置96B frame；S0存於SP+88..91，RA存於SP+92..95。
- 19800先設`a0=SP+8`；19808以4B JAL17呼叫18CAA。父方admitted reader契約是讀兩個數值來源地址1FFFF7E8／1FFFF7EC，寫目的地6B；本worker沒有讀這些地址的值。
- reader返回後，1980C設`a4=SP+16`，1980E設index0，19810設limit6。每次先fresh LBU `SP+8+index`，再將index與a4各加1，以`SB 23(a4)`寫出。因此實際目的地為**SP+40..45**，而不是SP+39..44。
- config base為SP+16，64B區間為SP+16..79；六個目的bytes正是config偏移24..29。來源SP+8..13與config、saved registers均不重疊。
- 1983E把`a0=SP+16`交給19840的ROM400A4間接呼叫。SP直到19866才加回96，所以本地buffers在該同步呼叫期間仍屬同一frame。

caller不檢查identity-reader的返回a0，也沒有製造成功旗標。reader返回後的a0直到1983E覆寫前都沒有被使用；19842測試的是稍後ROM400A4的結果。reader與六次copy之間沒有其他call；copy順序是ascending，未反轉。

這是local lifetime與範圍證據。是否存在有效實體stack、callee是否真的能讀這些register、resident ROM是否複製或留存local cfg指標，都不能單憑caller／公開ABI證明。

## 原檢查與順序保持

R59與R66的三個檔案byte-identical：

| 檔案 | SHA256 |
|---|---|
| target_ble_hal_init.c | e93712d1f00e0d7005f77aa9bf95dfe58b1eb57567ab05dde6c04f3d6efefba5 |
| target_ble_hal_init.h | b554c6d50098cb62cd4d6fa36617c8bdafaee32b3eb74eefd3a170c60e37f28c |
| verify-target-ble-hal-init-native.ps1 | 598703b5f7656e27a5c8d93d197541bcde389c130fde82d9b39f536a4c38085b |

兩輪／兩語native receipts與實際ELF metadata均保留19736本體308B、normalized SHA `56912644a4c5e6ede91c72f436b8434438a62e9f0997c8609ba0095c569f37fe`，目前對18CAA恰有一個未解析JAL17引用，offset210＝原19808。此normalized equality是已保存producer結果，本worker核其artifact identity與relocation，沒有重跑原碼或重新編譯。

順序是RAM8→GP384 cache、原version相關ROM呼叫／raw返回檢查、fresh register修改、ROM40048的64B config初始化operand、config／callback設定、6B reader／copy、heap條件、ROM400A4、CRC gate helper、IRQ register寫入與epilogue。三個錯誤迴圈不變：

| site | 必須保留的raw條件 |
|---|---|
| 1975A／1975C | ROM4003C之a0非零才繼續；零進self-loop。不能按標準memcmp零表示equal來改寫 |
| 19828／19830／19834 | config heap pointer非零且unsigned16長度至少4096才繼續；否則self-loop |
| 19842／19844 | ROM400A4返回a0為零才繼續；非零self-loop |

不得加dummy identity、強制非零／零結果、刪迴圈或繞過任何檢查。把18CAA真實50B語義接入只會閉合一個已知startup direct dependency，不能讓後面的ROM／硬體條件自動成立。

## 公開reference支持到哪裡

[reference-evidence.json](reference-evidence.json)保存offline來源commit、原公開檔hash、retained行與限制。公開MCU.c來自openwch/ch32v20x commit `64be9554615df522899579633530fd234d685682`，原公開檔SHA `744495aab7e11f1dbadcf423e0196276c7b69a78f6bc67c1aa63c687a67f21bd`；本輪沒有下載。

retained公開行139–143宣告local `MacAddr[6]`、`FLASH_GetMACAddress(MacAddr)`，再ascending寫入`cfg.MacAddr[i]`。132–136的另一個BLE_MAC分支是`MacAddr[5-i]`，與此原caller不同，不能誤套反轉。既有public bleConfig_t reference在RV32自然layout下的MacAddr[6]位於offset24..29，整個struct64B，與原stack operands相符；這些欄位名稱只是reference候選，並不建立物理ROM版本相同。

只對既有public `hardware/wchble_rom.h`做bounded ASCII search，未找到FLASH_GetMACAddress或兩個數值地址。這不排除其他未保存FLASH driver中的實作。初次以UTF-8讀此public header遇decode error，已改同一檔ASCII byte search；不是安全拒絕、沒有改工具權限、網路或target操作。既有R59結論仍是無完整local resident ROM image可證RAM0／4／8 population，reader code closure不改變此限制。

可以確認：六個來源bytes被送入一個與BLE MacAddr reference一致的local欄位。可以推論：保留的WCH BLE配置模式相符。不能確認：實體MCU／revision／PCB、factory identity值或唯一性、地址的實際register語義、有效BLE MAC、resident ROM內容／版本／ABI、最終OTA接受或原機燒錄能力。後續physical evidence應是授權的PCB／晶片標示、已確認型號的官方資料與獨立ROM／startup證據；不需要在本包公開裝置識別值。

## 封存

`analyze.py`只做source operand、identity／retained metadata核對；`seal.py`回讀22個input guards並跑有限host metadata countercases，再一次寫出第6檔`final-audit.json`。只使用本包JSON的相對連結，沒有跨歷史delivery的相對MD link。產品、helper、其他舊包均不改；seal後停止寫入。
