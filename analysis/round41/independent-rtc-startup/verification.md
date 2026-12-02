# R41 獨立 RTC 啟動原生驗證

沒有阻斷發現。固定 Runtime、canonical、fresh r2 的 14 個新函式共 515 指令／1,602B 全相符；校正大函式保留 329 指令、signed DIV、fresh MMIO、無界內層等待及 RET 後兩條 tail。

| 檢查 | C11 | C++17 |
|---|---:|---:|
| RET stub RED | 15 預期不符、exit1 | 15 預期不符、exit1 |
| 完整 unit | 6,612B、15 本體全符 | 6,612B、15 本體全符 |
| unit globals／UND／relocs | 2／8／39 | 2／8／39 |
| shared alias 舊物件 RED | 缺少2 alias、exit1 | 缺少2 alias、exit1 |
| 新 board/events 各7舊函式 | 全保存、hidden alias 同本體 | 全保存、hidden alias 同本體 |
| 十二物件平台 | 36,604B | 36,724B |
| 平台 public／hidden／UND／relocs | 24／2／37／257 | 24／2／37／257 |
| 舊函式逐 bytes 保存 | 114 | 114 |
| 舊11個 raw object 容器 | 9 SHA 相同、2 alias 容器有意變更 | 9 SHA 相同、2 alias 容器有意變更 |

unit SHA256：`74f90e1a5082483f65c4c86b37ffa77cc251b4b08a95b9f341edf64eee2abbc8`。

C 平台 SHA256：`36f86f5a1fbab2e5c55bf19a85efce463a413872f8b325ecd521cd054fe08011`。

C++ 平台 SHA256：`2189dc99c70f7cf5691ac0554ec18af399da755ed00f1b94b99c895ed24ea23f`。

兩語物件與父流程實際 stage 物件 SHA 一致。所有編譯／解析均只做離線 ET_REL，沒有原碼或重建 target 執行。完整來源、compiler、linker、指令與產物 SHA，flags、命令／recipe 及 sidecar 路徑保留在收據。

證據：[RED](stub-red.json)、[GREEN unit](unit-evidence.json)、[alias RED](alias-red.json)、[alias GREEN](alias-green.json)、[平台](platform-evidence.json)、[原生 verifier](audit_native.py)、[alias verifier](audit_alias.py)、[平台 verifier](audit_platform.py)。static 與校正細約見 [README](README.md)、[static-evidence.json](static-evidence.json)、[calibration-contract.json](calibration-contract.json)。

## 真正綁定與共享

原 BLE initializer 0x8E82 的 0x8EAA 與 0x8FB4 兩個32-bit JAL 現在分別解析到完整64B RTC entry 與328B service initializer。RTC entry 的0x1988C保留2B C.JAL→完整126B hardware initializer。25個 RTC direct edges 全部依 rd、寬度、symbol、section/value/addend 驗證；三個tail保留JALx0，不能改成一般call。

五個 shared call refs 解析到兩個 STB_GLOBAL/STT_FUNC/STV_HIDDEN alias，alias 與原 private body 完全同 section/value/size，沒有重複 body。舊 board/events 七函式各自全保存；兩個容器 SHA 確實不同，報告沒有稱其不變。

PC pair 0x1990E/0x19912 綁定完整90B 0x18F1A counter callback；0x1987A/0x1987E只保留196B0不透明 callback 地址。service 的112BE／11844也僅作地址依賴，沒有讀取 callback 本體。三個 service RAM symbol 均保持 UND，沒有配置猜測 RAM。

82-word向量表、20zero、62pointer refs、53 default primitives、BB/LLE及imageentry JAL保存；reset MEPC pair 仍解析到實際18B Runtime entry。既有 scheduler slots 四個 HI/LO pair 持續共用同一 UND symbol，原始 adjacency 不代表新配置。既有13B AD／所有原唯讀物件相同；沒有新增 RAM/RO data 配置。

## 獨立 verifier 與證據限制

獨立 verifier 以 raw/canonical 推導 site，逐非 relocation byte 比較；每個被遮蔽的 JAL／AUIPC／ADDI immediate 都另驗唯一 relocation、類型、rd／opcode／register、target 及 LO anchor。沒有只比較函式大小、parser 成功或父流程 passed 欄位。它沿用已封存且 SHA pinned 的 ELF parser／byte normalization 小函式，並對新範圍建立獨立 metadata；因此不是另一個反組譯引擎，schema／工具共因限制仍在。

首個額外 service mapping oracle 錯誤及真實失敗有完整保留：[oracle-correction.md](oracle-correction.md)。平台首次編譯與查核 exit0，但完整stdout被工具裁切，該預覽不作證據。正式平台收據對原來保存的兩語物件做明確 --reuse 唯讀重查，沒有重編或重新連結：[platform-output-recovery.md](platform-output-recovery.md)。sidecar全文仍在原檔，收據列 path/SHA。裸函式 compiler stack-usage 為0不代表實際沒有手工frame，也不證明總stack／IRQ budget。

ROM prototype、callback retention、196B0、實際 MCU／resident ROM／MMIO 身分、clock單位／物理校正結果、硬體等待會否完成、新版 RAM/GP 配置、最終 link/BIN/OTA 仍未確認。所有 ROM 仍是 opaque provider，沒有以猜測 C prototype、dummy函式／RAM／linker 地址補齊。這輪成果是原生可重定位組件，不能稱為可藍牙燒錄韌體。
