# R23：TSL9 原機映像建置相容性審查

2026-10-18。結論：現有 `re-tsl9` 是可編譯的離線行為模型，尚不能直接產出可在原 TSL9 啟動、經原 BLE OTA 安裝的替代 BIN。已安裝的 Android NDK 可以產生通用 RV32 物件；缺口主要在原機啟動／記憶體／ROM／中斷／板級 runtime 與映像接受條件，不能只靠更換編譯器或 `objcopy` 補足。

本輪只讀本機檔案與編譯器資訊，另執行 r2 靜態反組譯。沒有執行或模擬原 BIN、網路請求、BLE／CAN／UART／Flash／硬體存取、依賴安裝、全機搜尋或產品程式修改。晶片及 PCB 完整型號未確認，不由候選 SDK 推定料號。下述範圍只對兩份固定 server payload；不將它們當成裝置已安裝版本的 dump。

## 問題與證據等級

| 問題 | 結果 | 證據界線 |
|---|---|---|
| 現有 C11／C++17 能否 host build？ | 既有建置使用 MSVC x64；本輪讀 source／歷史結果，未重跑 suite | 主機模型，不是 MCU image |
| 是否完全沒有 RV32 工具？ | 否：既有 NDK Clang18.0.2、LLD、objcopy 等存在；`--print-targets` 包含 riscv32 | 通用 ISA backend，不是本板 SDK 驗收 |
| 是否已有 RV32 產物？ | 早期 codec／ota 的4個 `.o` 為 ELF32/RISC-V/ET_REL，entry0；本輪重新讀 header/hash | 尚未連結，與 R19 完整模型分開 |
| 可否原封不動交叉編譯現有模型？ | 不應當成 native port：單一 `tf_model` 的 SRAM／known arrays 已131072B | 模型記錄機器狀態的用途不能直接搬成目標儲存方式 |
| 原啟動與 OTA 格式是否全未知？ | 已有入口、vector、ROM handoff、頁格式和界限等直接 bytes 證據 | root loader、實體 ROM、實際 flash／radio 等仍未閉合 |
| 現在能否聲稱替代 BIN 可 OTA／可啟動？ | 不能 | 本輪沒有 linked target ELF、候選 BIN或硬體驗證 |

## 固定映像及啟動鏈

本輪重新計算兩份 payload 的 SHA-256、大小與 selected vector LE32，並以靜態指令欄位方程核對啟動地址。詳見 [checks.json](checks.json) 與 [verify-audit.cjs](verify-audit.cjs)。VA 到 file offset：Runtime 減 `0x8000`，BOOT 減 `0x1000`。

| 欄位 | Runtime | BOOT |
|---|---|---|
| 路徑 | `apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin` | 同目錄 `TSL9-boot-api-payload.bin` |
| SHA-256 | `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc` | `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb` |
| bytes／映射 | 76800，`[0x8000,0x1AC00)` | 12288，`[0x1000,0x4000)` |
| 初始 JAL x0 | `0x8000 → 0x183FE` | `0x1000 → 0x2BD8` |
| gp／sp | `0x20004000`／`0x20010000` | 相同 |
| `.data` copy | source`0x1A7E0`，destination`0x20004000`，136B | source`0x3E90`，destination`0x20004000`，104B |
| 清零區間，末端不含 | `[0x20004088,0x2000C950)` | `[0x20004068,0x200099A0)` |
| CSR setup | `0x1844E`寫`0xBC0=31`、`0x18454`寫`0x804=3`；mstatus mask`0x1888` | `0x2C28`／`0x2C2E`，同值；mstatus同mask |
| mtvec | `0x18470`設`0x8038|3 = 0x803B` | `0x2C4A`設`0x1038|3 = 0x103B` |
| clock init call | `0x18474 → 0x1849E` | `0x2C4E → 0x2C78` |
| mepc／ROM handoff | mepc`0x8FE6`，`0x18484 → 0x40000` | mepc`0x1A52`，`0x2C5E → 0x40000` |

觀察是兩份 target 要求上述初始化和 ROM handoff；不能把標準 RISC-V reset template、Cortex-M vector layout 或 SDK 範例入口當作可替換版本。Runtime 的 `0x8FE6` 呼 `0x922E` 初始化再進 `0x8180` 主迴圈。主迴圈依序呼 RAM`[0x20000000]`、SPI queue drain`0x16D6E`、共用 CAN queue consumer`0x12A68`，再寫 IWDG refresh；單有功能 leaf 無法代替整體排程。

來源：[第三輪 startup 原bytes](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/third-round/platform/startup.asm.txt)、[平台流程](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/third-round/platform/findings.md:13)、[第十輪 target startup](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/tenth-round/rom/target-startup-evidence.json)。本輪 BOOT 用 `r2 -N -a riscv -b 32 -m 0x1000` 在`0x2BD8`重取44條指令。`tsl9-server-current/*-riscv-startup.txt` 的早期 listing 以 base0 顯示 file-relative 地址，不能直接當本表 VA。

## 記憶體及 ROM 相容限制

| 區域／介面 | 已知事實 | native 建置需要補足 |
|---|---|---|
| root`0x0000..0x0FFF` | 兩份 payload 都不包含 | 原機實際選擇映像、驗證／fallback／恢復及重置入口規格 |
| app`0x8000`、BOOT`0x1000` | 由 vector、AUIPC、JAL 與 OTA alias 互證的分析基址 | 符合實體映射的 linker sections／LMA/VMA／entry；未使用 gap 不等於可自由配置 |
| low SRAM | 固定公開候選在`0x20000000/04/08`裝 TMOS／BLE IRQ entry，搬 code/data、清至`0x200034C8` | 必須保留原機 ROM 工作區，不讓 `.bss`／heap／stack覆寫 |
| app SRAM | gp`0x20004000`，SP`0x20010000`；Runtime初始化保留heap P`0x2000418C`、L`0x7000`；BOOT P`0x200040A4`、L`0x5000` | map／stack／ROM heap／ISR worst-case 使用量及碰撞檢查；SP值不是完整容量或安全stack餘額證明 |
| ROM entry`0x40000` | 兩份 target都跳入；候選 WCH HEX入口到`0x6DD04`，最終mret用target mepc | 實體resident ROM身份／版本／ABI／保留區；不能把同版本前綴當完整hash一致 |
| 版本識別 | target literal為`CH32V20x_BLE_LIB_V1.3\0`，比較21B；公開候選V1.30通過該前綴 | exact board/ROM兼容資料仍須獨立確認 |
| ROM API | target按固定 slot 呼事件、timer、message、BLE等；`+60`候選是BOOL相等，`+76`是forward byte copy | 核對參數／返回／truncation／side effects；不能用一般libc慣例默換 |
| Xwchc | 固定公開候選有vendor compressed指令；一般r2可錯標成浮點load/store | 符合實際核心的assembler／decoder／庫；通用`rv32imac`產物只證通用編譯 |
| 儲存 alias | OTA `0x08008000`／`0x08001000`；metadata`0x08077B00`，config`0x08077A00`；record sources`0x08077600..0x08077900` | erase/program粒度、busy/error、SNV／metadata保留、掉電後重啟規則；高alias不等於可用code flash容量 |

公開候選 ROM 的局部靜態契約在[第十輪](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/tenth-round/rom/contracts.json)、[第十一輪](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/eleventh-round/rom/contracts.json)。它不是實體resident ROM dump。低 SRAM範圍、heap公式、ROM API語義只在明示候選模型中閉合的部分保留該前提。現有 `rom_candidate` 的 `rc_prepare` 明確不做完整BLE_LibInit、SNV、radio、Flash；`RC_PHYSICAL_UNKNOWN`不能被改成默認候選成功。[第十二輪 adapter界線](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/twelfth-round/rom-model/README.md:15)

## 中斷與時鐘不能由 host callback 代替

Runtime vectors已重新讀 LE32：CAN RX0 `0x80C8→0x12A34`、EXTI9_5 `0x80D4→0x16D22`、TIM3 `0x80EC→0x977C`、RTCAlarm `0x811C→0x19928`、BLE BB `0x8134→0x18492`、BLE LLE `0x8138→0x8490`。IRQ名是對固定候選header的對照；target地址是原bytes。SysTick `0x8068→0x1838E`為self-jump，不能自動改成標準OS tick。

LLE入口保留128B stack frame及廣泛register save/restore，再間接呼RAM provider、mret；BB也調RAM provider後mret。target還用CSR`0x800`、`0x804`、`0xBC0`與PFIC MMIO。裸C一般函式ABI或通用`interrupt` attribute並未證明等價，必須核對核心實際的中斷nesting、stack、prologue/epilogue、vector模式及ROM IRQ合作方式。[vectors](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/third-round/platform/selected-vectors.json)、[LLE重同步](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/third-round/platform/ble_lle_irq_resync.asm.txt)

RTC provider為`0x18F1A`，target給timer config F16000、accuracy1000；這是配置值，非實測。SysTick busy-wait、TIM3、SPI/CAN clock及IWDG是不同路徑。native port還需啟動時鐘、timer单位、IRQ優先權、主迴圈live性及watchdog界線；不能以host wall clock／合成event delivery替代後宣稱原機可用。[平台時鐘／reset](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/third-round/platform/findings.md:59)

## OTA 封裝與映像接受條件

已知 GATT frame：`55 7F command BE16(payload_length) payload sum8`；sum8加command、length兩bytes及payload。GATT RX上限1040B，頁命令W payload1026B，前2B是BE16頁碼、後1024B是頁內容。傳輸分段必須符合實際BLE negotiated MTU及原parser；不能把API transport載體直接當寫入image。

| 接收端 | native入口／寫入 | 觀察範圍 |
|---|---|---|
| BOOT GATT | `0x21BE`；S的target selector1；`0x2210..2240`算`0x08008000 + page*1024` | legal完整頁0..95，即handler的96頁／98304B範圍 |
| Runtime GATT | `0x9BAC`；S的target selector0；`0x9BFE..9C2C`算`0x08001000 + page*1024` | legal完整頁0..27，即handler的28頁／28672B範圍 |
| 每頁 | BOOT`0x2260..2290`、Runtime`0x9C4C..9C7C` | 4次256B program helper，再比較256個32-bit word；ACK不證明可執行 |

固定 runtime為75頁、BOOT為12頁；handler可接受的最大頁範圍不能當替代BIN已獲rootloader接受的證明。S／U還有既有認證gate；本輪不產生／取得／使用任何裝置身份或token。UART有獨立session／checksum／命令語義，不能共用同字母GATT命令假設。

End沒有完整頁數／順序／image hash測試的靜態branch證據；BOOT End排程handoff至Runtime，Runtime End排程reset。sum8／readback是完整性局部條件，不證明簽章政策、rootloader驗證、斷電安全或重啟成功。metadata`0x08077B00`有8B記錄、底層program256及248B未初始化caller stack tail的來源問題；不可把未知尾端補0/FF當成已知native行為。[R7 OTA詳細契約](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/seventh-round/boot/ota-contracts.json)、[OTA規格](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-function-hardware/seventh-round/reconstruction-spec.md:32)

目前所需的是離線image layout／封裝驗證器的規格：區分raw payload、API transport、OTA frames，檢查hash、長度、page count、entry/vector與section邊界。這種驗證器可以拒絕結構不符檔案；在rootloader及實體條件未確認前，它不能輸出「可刷入／可啟動」判定。

## 現有 source 的具體阻礙

交付專案：`C:/Users/locky/Documents/projects/re-tsl9`。本輪逐byte確認交付的 `feature.h`、`ram_bridge.h`、`boot_startup.h` 與workspace對應檔一致。

1. `experiments/tsl9-contract-model/src/feature.h:11,30-31`：`TF_RAM_SIZE=65536`，`ram`與`known`各65536B；尚未算其它欄位已131072B。`ram_bridge.h:27`內嵌整份tf_model。這是host分析器設計，並非原生SRAM布局。
2. `verify-observer-integration.ps1:16..27`選MSVC `Hostx64/x64/cl.exe`，`/std:c11`／`/std:c++17`，輸出EXE；無target linker選項。文件中的source VA是證據定位常數，不會令編譯器把函式連到該地址。
3. `boot_startup.h`明示只覆蓋startup policy尾端，排除完整`0x2542`周邊／config／image-check初始化；HAL是synthetic provider，missing/unknown會停在boundary。`rom_candidate`也只做候選切片。
4. 模型目錄只有C/header、host scripts／tests；有界檔名搜尋未找到target `.ld/.sct/.icf`、assembly startup、Make/CMake target、native linked ELF或BIN生成規則。這不是全機負向結論。
5. 既有R19功能模型與R20–22靜態分析交付不能自動合成完整runtime。mode1／helper／radio等未移植closure仍須保留；本審查不改它們的覆蓋狀態。

應保留host模型作行為oracle／證據邊界，另建立target-specific runtime。是否重用純函式需逐一分類；不能直接刪除known mask與unknown結果、接上硬體HAL後把整套source標成已移植。

## 本機工具的有界盤點

| 工具 | 本輪確認 |
|---|---|
| MSVC | `C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/cl.exe`存在；host scripts使用此工具 |
| Android NDK LLVM | `C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/`存在`clang.exe`、`clang++.exe`、`ld.lld.exe`、`llvm-objcopy.exe`、`llvm-readelf.exe`、`llvm-objdump.exe` |
| Clang資訊 | 18.0.2，NDK build12285214/r522817b；`--print-targets`含riscv32/riscv64；本輪只查詢資訊，未新編譯 |
| 早期RV32 probe | `experiments/tsl9-c-probe/build/rv32-{c,cpp}/{codec,ota}.o`重新驗header與hash；4個都是ET_REL、e_machine243、e_entry0；compile flags為rv32imac/ilp32 |
| WCH專用工具／完整SDK | PATH未命中RISC-V GCC、Clang、objcopy、cmake/ninja/make；`C:/Users/locky/Tools`僅radare2；`C:/MounRiver`、兩個Program Files/MounRiver根與`C:/Program Files/LLVM/bin`不存在；VS LLVM目錄只見format/tidy。未做全C盤搜尋，不據此宣稱系統絕無其它SDK |
| 官方參考資料 | 此workspace留存header／部分peripheral source與ROM候選json等靜態證據；未找到可直接建本板image的完整native工程。既有candidate-rom.py含public download流程，本輪沒有執行它 |

早期probe不是當前模型：它只編譯codec／ota，還採用比原廠更嚴格的頁序／End策略。新鮮讀出的4個object hash見checks；ELF REL成功不等於link成功、boot成功、radio成功、OTA成功。[probe界線](C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/experiments/tsl9-c-probe/README.md:5)

## 缺少條件與安全可做的下一階段

| gate | 必要輸入／完成條件 | 現狀 |
|---|---|---|
| 板身份 | 同顆裝置PCB版次、MCU完整絲印、相關controller／transceiver、clock／供電及pin對照 | 未確認，已由主代理詢問使用者 |
| 啟動契約 | rootloader選擇／驗證／recovery，installed BOOT/runtime差異，exact ROM／SDK兼容資料 | 固定server bytes以外仍缺 |
| target runtime | 自己的startup/vector/linker／記憶體map／ISR ABI／ROM bindings，與host oracle分離 | 尚無 |
| 功能closure | 完整初始化、BLE GATT callbacks／radio、TMOS scheduler、CAN/SPI、Flash/SNV／metadata／watchdog等必要鏈 | 局部契約，未完成原機port |
| structural build | linked ELF entry/sections/relocations及map、reserved區／stack檢查、可重現raw BIN與manifest | 只存在早期ET_REL |
| OTA封裝 | 以合成身份及Mock頁儲存驗證正常／中斷／重試、raw payload與wire frame分離 | host局部模型可供規格，不能替代硬體條件 |
| 原機接受 | 明確範圍下的獨立台架、供電／恢復路徑、更新後readback／reset／BLE回復與功能證據 | 本輪未做；不由任何offline pass代替 |

可以立即、全離線進行：

1. 建立machine-readable target契約與image structural validator，欄位未知就拒絕完整ready判定。從已知兩份原始payload做positive fixture，合成截短／entry越界／vector越界／保留區重疊做negative fixture；不創建可寫回裝置的替代image。
2. 將source分成純轉換、host-only evidence／known tracking、target runtime依賴三類，列出每個外部provider與未閉合call。先設計最小可重用接口，保留所有frozen證據。
3. 用既有NDK做沒有MMIO／Flash／BLE實作的freestanding code／link能力實驗，輸出明確標示不可刷寫的dummy ELF、map與ISA attributes；要聲稱本板ABI可用，仍須實際核心／SDK證據。此為下一階段建議，本輪未執行或新增dummy firmware。
4. 晶片／PCB資料到位後，核對對應官方版本的startup、linker、ROM保留、IRQ ABI，再制定target port範圍。未取得身份前不選MCU宏、不填pinmap、不寫硬體控制／刷寫程式。

完成本輪審查的意思是已列出可追溯的相容性條件與缺口；並非完成TSL9 native firmware或BLE OTA。

## 本輪重做

在workspace執行 `node apk-analysis/tsl9-function-hardware/twenty-third-round/hardware-build/verify-audit.cjs`。此核對器只讀本機bytes／source／object／工具檔案，不執行原BIN、compiler、r2、硬體或網路，也不寫檔。它核對本輪聲稱的固定identity、入口與向量、startup地址方程、host-only記憶體下限、source一致及4個ET_REL的身份；不覆蓋整體程式語義或硬體相容性。
