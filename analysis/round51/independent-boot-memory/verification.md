# R51 獨立驗證結果

本輪 [host fixture](test_reset_layout_independent.c) 由本 worker 自行設計，[host driver](audit_host.ps1) 編譯並執行的只有這個靜態 parser 測試程式；沒有 CPU emulator 或目標 firmware 執行。父方測試檔保存 exact snapshot，但沒有複製其測試作 oracle。

[host 收據](host-evidence.json) 的 C11／C++17 各 434 checks。RET／stub parser 的實際 RED 各 exit1／188 failures；GREEN 各 exit0／零 failures。範例包含兩個真實 148-byte code span、所有 `n<148` 截斷與 n149、40 個指令控制欄位變異、NULL／清零失敗輸出、未對齊與範圍錯誤、vector328B／data image 端點、負 AUIPC／JAL 位移、32 位 high-bit unsigned 地址與合法重編碼的不同 PC，以及 BOOT／Runtime 分類差異、跨界／empty／wrap。這些 synthetic fixture 只證明 decoder／classifier 的數值行為，沒有配置實體記憶體。

## 原生 C790 符號修正

[原生單元 checker](audit_native.py) 對 C11／C++17 交叉編譯及 `ld.lld -r --no-relax`，不執行目標。兩語 [GREEN](unit-evidence.json) 都為 1968B，SHA `be85b94b579602a1c3c8ad225ffeccfc0c3eb1e446a7c2f667957ffae220c5d1`，1 public／2 UND／5 relocations；兩個完整函式仍為 470B，沒有新增本體。

[RED](red-evidence.json) 是 exact 舊 R50 full-body object（1972B，SHA `fbcb2bc44df15cdd63ecbd91f425103dabb477cba380679d35c3e453f64a573f`），不是 RET stub。兩語各 exit1，只拒絕第一個函式使用 obsolete duplicate symbol；8CFA helper 仍 PASS。最初 pinned generic harness 對缺失的 mandatory symbol 直接 assertion exit1，未產生結構化結果；其 [preimage](diagnostic-native-red-preimage.py)、[診斷](diagnostic-native-red-harness.json) 與 [先前 GREEN 收據](diagnostic-pre-harness-fix-unit-evidence.json) 保存。後續 negative-only adapter 明確記錄 missing required symbol，並核對 exact 舊 object SHA 與 helper，沒有新增虛構 ELF symbol，也沒有放寬 GREEN oracle。

## 21 物件平台與保護範圍

[平台 checker](audit_platform.py) 及 [完整收據](platform-evidence.json) 記錄本 worker prefix 的實際編譯：

| 語言 | bytes | SHA256 |
| --- | ---: | --- |
| C | 75992 | `2b764a6b71d31a68d5df59d5d449fb01afc8731b752a114b9542f36b09a61bd4` |
| C++ | 76112 | `ab45d05e101d23e8c8efb377ee209619c9fc88189d35bbecdaa2c93db5d635bc` |

兩語與主方一致；41 public＋15 hidden aliases／54 UND／615 relocations。20 個舊 raw object SHA 一樣，只有 bridge symbol container 改變。全部 229 physical bodies／244 FUNC names、15 aliases、353B RO、82-word vector／62 references、reset MEPC preserved。將所有 relocation 的 section 名稱／offset／type／target／defined／value／addend 正規化逐項比較：**614 個完全一樣，僅 82E8 的 HI target 從 `__tsl9_bridge_slots_c790` 改為 `__tsl9_config_records`**；LO anchor 保留，14A5E 原有 ref 使用同一既有 UND。

原 12AC0→82C8 與 835E→private8CFA 的 JALra 仍真正綁定。沒有新增 alias object、RAM／RO、dummy callee 或 relocation mask。此輪平台不重新讀原 vector／callback／lookup 或初始化資料內容；vector 原始地址 metadata 沿用已封存 R50 收據，對當前 ELF 的 literal、relocations 與原 body 做獨立保存檢查。

原始 bounds、候選 parser 匹配或同值地址均不證明 linker 最終配置、physical RAM／ROM、ABI／stack／IRQ、BOOT compatibility、實體初始化或 BLE OTA。仍有明確 UND；本輪沒有完整或可燒錄 BIN。
