# R50 獨立原生物件驗證

[單元 checker](audit_native.py) 與 [平台 checker](audit_platform.py) 以本 worker prefix 的 exact source snapshot 實際編譯 C11／C++17 freestanding RV32IMAC/Zicsr，再 `ld.lld -r --no-relax`。所有原始來源、編譯器、linker、命令、flags、物件及 stack-usage sidecar SHA 都在 JSON 收據；未執行原始或重建目標。

## 實際 RED／GREEN

[RED 收據](red-evidence.json)：原樣複製父方已凍結的兩個 RET-only stub；兩語皆實際 exit1，各兩個 body mismatch。各 1160B，SHA `c47eaec3222f5cd8a9038cf0845b8b75044be3db064837435ba9c05e023641e9`，零 UND／relocation。這證明 checker 能拒絕缺本體的 stub；不把這個失敗記成 GREEN。

[GREEN 收據](unit-evidence.json)：兩語皆實際 exit0，1972B，SHA `fbcb2bc44df15cdd63ecbd91f425103dabb477cba380679d35c3e453f64a573f`。兩個完整本體 470B／165 指令；本 worker 深層的 8CFA 為 280B／96 指令，82C8 的 190B 僅 raw／relocation／binding 核對。單元 1 public export、2 data UND、5 relocations：835E 的一個 JALra type17，以及 82E8／82EC→`__tsl9_bridge_slots_c790`、8D7A／8D7E→既有 `__tsl9_ble_state` 的兩組 HI23／I-LO24。

每個 call 的 opcode／rd／width、symbol target／defined 狀態／addend，以及每組 HI/LO 的原位址計算、register、zero addend、LO 指向自己的 HI anchor 都另行核對；只有 relocation 的即時位元被 mask，其他完整 bytes（含內部分支、早 RET 與 8DF6 迴圈尾）必須逐 byte 相等。沒有 RELAX、額外 writable／allocated non-executable data 或猜測實作。

## 21 物件平台

[完整平台收據](platform-evidence.json) 保存獨立實編：

| 語言 | bytes | SHA256 |
| --- | ---: | --- |
| C | 76032 | `72f6141ec85d38e105c879fabf2eed72f9d061744f1f00e54bb2e53679480670` |
| C++ | 76152 | `2ab34fdfb910cdfa8b80064d8db8fff4c0b198b7f2c62d462540a8b871905415` |

兩語皆與父方實際 staged object 一致；41 public＋15 hidden aliases、55 UND、615 relocations。55 UND 仍是明確 linker／data／外部函式／callback 缺口，不由 dummy body 補齊。新兩個函式加入後共 229 physical bodies／244 FUNC names。

- R49 舊 227 physical bodies、15 aliases 的 bytes、大小與身分全保存；20 個舊 raw object SHA 完全不變，沒有本輪 alias 修改。
- 所有 353-byte RO、82-word 向量表、62 個 pointer relocations、default／IRQ 本體、reset MEPC→原 runtime entry 維持。
- 原 CAN consumer 的 12AC0 JALra，從 UND `tsl9_runtime_unported_82c8` 轉為真正 FUNC definition；835E 再真正連到私有 `tsl9_ble_frame_8cfa`。
- 既有 `__tsl9_ble_state` 保持同一 symbolic data identity；只有 C790 是本輪新 data identity，兩者均不代表已證明 allocation 或 final layout。

## Coverage 與限制

固定 canonical 實際是完整 96／96 相符，早期 83 筆 claim 的 [失敗診斷](diagnostic-coverage-failure.json) 與 exact preimage 保存。父方已另修正報告；本 worker 原收據不重寫成新的 producer 身分，native bytes／relocation oracle 沒因 coverage 修正而放寬。

本結果不證明 resident ROM 的 ABI／clobber／query buffer extent、payload validity／queue 並行所有權、GP／SRAM allocation、stack／IRQ budget、最終位置及 range、BOOT／OTA 或實體 BLE。partial ET_REL 尚有 UND，並非完整 firmware 或可直接燒錄 BIN。opaque 1A334 只保留舊 UND reference，沒有讀取內容或計算其單獨 SHA；未擴讀任何禁止 callback／敏感函式。
