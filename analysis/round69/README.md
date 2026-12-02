# R69：C/C++ ROM callback 本體與原機 gate

目標仍是原硬體可啟動、相容原藍牙OTA的BIN，目前未完成。本輪實作的是已知BLE初始化8E82傳給ROM40080服務的85E2入口：新可執行本體406B／140指令，消除一個真實callback-address UND。它不是已觀察到的ROM呼叫或硬體連線結果。

[必要scope](scope-admission.md)與[原始code比對](callback85e2-code.json)只讀85E2..8778；原先硬上界87C4，8778..87C4的76B gap沒有讀取或填補，87C4及callback table仍opaque。fresh r2、canonical與code bytes逐指令相符。固定來源仍server V4.1.00，非實機V4.1.60 dump。

原[BLE平台來源](../../experiments/tsl9-contract-model/src/target_ble_platform.c)完整R68前綴16524B保持；只追加11136B來源文字，編譯為406B原指令。本輪沒有新增C/H檔或重複helper；四個2B C.JAL共用既有private85C0，8714／8718的AUIPC/ADDI共用既有private13B資料19A84。C11／C++17使用RV32/RVC naked basic inline assembly保存暫存器與機器碼，並非完整恢復高階C原始碼。

| 原位址／範圍 | 已確認指令契約 | 未確認 |
|---|---|---|
| 85E2..85F4 | 原48B frame、保存RA/S0/S1/S2，a0/a1原值不先截位 | ROM呼叫端prototype／實際事件寬度 |
| 85F4、861C、86C0、86EC、870A、8756 | 依序檢查1/2/4/8/16/32，原branch及first-handled返回保持 | 實際事件產生者／排程時序 |
| 各處理分支與860C epilogue | 原XOR回值及未處理時0回值保持，無固定成功／自動clear替代 | ROM如何解讀回值 |
| 85F8、86C4、86F0、8770 | 四個C.JAL／RVC_JUMP45指向85C0 | ROM內部效果 |
| 8714／8718 | HI23／LO24指向已保留19A84資料 | 資料對真實radio的效果 |
| 原LUI40000後各LW/JALR | 保留十一個間接呼叫，數值slot40058／40154／40174及raw參數 | ROM版本、函式語意、長度／時間單位、GP／ABI |
| GP+148／153／154／158／162 | 原存取寬度、順序、條件及counter write保持 | 實體資料建立者與取值 |

[單元verifier](../../experiments/tsl9-contract-model/verify-target-ble-platform-native.ps1)沿用原四個body核對，增加callback與地址契約。新入口在RED時只有RET，C/C++均被同一406B oracle拒絕；換成完整原指令後兩語都通過，沒有改動oracle讓stub成功。

| 驗證 | 結果 | 限制 |
|---|---|---|
| [RED C](native-red-c.json)／[C++](native-red-cpp.json) | 2B callback shape被拒絕；原prefix保存 | 負面測試，非實機執行 |
| [unit C](native-green-c.json)／[C++](native-green-cpp.json) | 同SHA，4168B ET_REL；五本體（四舊一新）、8UND、32reloc | whole component不是最終image |
| [platform C](platform-c.json)／[C++](platform-cpp.json) | 同SHA，141336B ET_REL；284physical／328FUNC names | 仍有218UND |
| [layout C](layout-green-c.json)／[C++](layout-green-cpp.json) | 同SHA，136092B ET_REL；290input／287output ALLOC | sh_addr=0，不證最終VMA/LMA |
| [host C](host-c.json)／[C++](host-cpp.json) | 各2540／0，83native／92總guard | 原R56 fixture語意覆蓋未增加 |
| [原生父審](native-parent-audit.json) | 578主cohort、568layout保存核對，舊283body／327名稱／1441B RO不變 | cohort不是整個BIN完成率 |
| [strict final link](strict-final-link-gate.json) | 218真UND全數致命拒絕，未產executable | 沒有可燒錄BIN |

578是每語unit5＋platform284的總和；unit含四個保留body與一個新增body，不是新增五個函式。34個component中僅BLE原生容器改變，其餘33個raw SHA保持。53個frozen來源改以46whole＋7exact-prefix保留；六個alias append容器加上一個新增callback append容器。兩個完整前版container-prefix守衛保留原R67 config及完整R68 BLE來源；歷史opaque註解保留作前綴證據，當前狀態以ELF與本報告為準。

[R68獨立frontier](independent-startup-priority/README.md)證明15個有序initializer均defined、direct closure120body／159sites，沒有真UND direct callee；其phase固定為R69複製product前的R68。新[R69當前frontier](current-init-frontier.json)重新核對相同直接閉包，地址義務由42／81降為41symbols／80sites。最早仍是第5個initializer9242→12FDC，涉及settings C298等資料provider；85E2閉合不能替代它們，更不能把ROM callback位址等同已執行邊。

[獨立硬體／ROM／IRQ／OTA gate](independent-hardware-gates/README.md)引用14份已保存報告、23處來源，十二項host metadata核對通過。CH32V208/D8W仍是候選，沒有本顆PCB／晶片／晶振實物對照。RAM0/4/8在copy/zero外，RAM8→GP384只是consumer/cache；root0000..0FFF與完整resident ROM證據仍缺。原BOOT有限範圍的首byte6F存在檢查，不證明無簽章或完整更新接受。

| 原目標條件 | 當前證據 | 狀態 |
|---|---|---|
| C/C++必要程式 | 新callback與既有片段機器碼／reloc一致 | 部分完成 |
| 來源版本與硬體 | 固定V4.1.00保存；實機V4.1.60 dump、板／chip／clock未綁定 | 未證明 |
| resident ROM／RAM provider | 原slots與consumer保存；內容、建立者、ABI未知 | 未證明 |
| 最終memory/link | 已知相對layout保存；218UND拒絕final link | 未完成 |
| stack／IRQ／啟動 | 原frame、reset148B及vectors保存；物理ABI／時序未知 | 未證明 |
| 原BOOT／BLE OTA | 舊離線格式／有限BOOT分析保存，root與完整接受鏈不全 | 未證明 |
| 可安全燒錄BIN | 沒有executable、BIN或實體OTA結果 | 未達成 |

目的目錄完整性、新BLE單元、平台、layout、host共九項實際驗證全部通過，見[destination-verification](destination-verification.json)與[目的目錄原生父審](native-destination-audit.json)。389檔產品manifest SHA256為 `b504527664d4b119d5559c8b619a43fd91a408624dd6d7bd5e8587348eac6c03`，實際驗證SHA256為 `57d5ec96452a1233dddc581bdfdcc5684725401e368a8dbd4f54692a4a145ea5`。11份本輪前版備份、46個舊sealed package（4960 members／92 identities）及R64三個導航檔保持。全部工作離線；沒有執行／模擬原始或重建target，沒有網路、BLE／CAN／UART／SPI／Flash或硬體操作。[下一步](next-work.json)先處理真正provider／BOOT契約；已向使用者詢問文字hardware標示，未將等待當作授權或實體證明。
