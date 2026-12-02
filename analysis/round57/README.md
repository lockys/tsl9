# R57：C/C++ 記憶體與 provider witness

本輪依「可由原藍牙 OTA 寫入原硬體的 BIN」目標，優先補記憶體／GP／provider 證據，延伸現有 C11／C++17 host 解析器。原生執行層與 26 物件仍為 R56；沒有輸出 ET_EXEC 或重建 BIN，目標維持 active。

## 實作與可重現驗證

- [C 來源](../../experiments/tsl9-contract-model/src/runtime_memory_layout.c)、[介面](../../experiments/tsl9-contract-model/src/runtime_memory_layout.h)、[測試](../../experiments/tsl9-contract-model/tests/test_runtime_memory_layout.c)、[130-row fixture](../../experiments/tsl9-contract-model/tests/fixtures/memory_witnesses_r57.h)、[凍結輸入](../../evidence/round57-memory-witness.json)。
- rml_observe_witness 檢查 signed GP offset 與 RV32 模數／wrap、已觀察存取寬度、point/window 分類、copy/zero 覆蓋。只有明確 pointer-load 設 provider-required；false 不代表其他用途完全不需 provider。
- address-only bytes=0，不推論長度；SPAN 只是明確給定的幾何窗口。RML_OK 僅為 metadata 一致，不產生配置、重定位、linker 綁定或任何硬體動作。
- 沿用既有保守 range 政策：one-past endpoint 必須能放入 uint32；最高位址的 1-byte point 仍回 WRAP。此契約有明確邊界測試。

~~~powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
~~~

[目的地驗證](destination-verification.json)從實際交付位置執行 integrity 與兩語 host suite；每語 2,540 checks、0 failure＝262 legacy＋68 hand witness＋130×17 fixture checks。54 個原生 C/H/整合腳本與全部 62 個 suite 輸入受 hash guard。host 只讀原先已允許的兩段 reset 各 148B 並核完整固定輸入 hash，不執行／模擬任何 target。

## 證據與已確認事實

| 項目 | Runtime 原 reset | BOOT 原 reset |
|---|---|---|
| GP / SP | 20004000 / 20010000 | 相同 |
| data load | 1A7E0，136B | 3E90，104B |
| data [start,end) | 20004000..20004088 | 20004000..20004068 |
| BSS [start,end) | 20004088..2000C950，35016B | 20004068..200099A0，22840B |
| ROM handoff | 40000 | 40000 |

這是原始 reset 數值，不是新版配置或實體 RAM/ROM 證明。130 個 GP 引用包含 41 read、33 write、56 address-only；14 個 point 與 5 個 observed window 的 Runtime／BOOT 分類不同，不能互換初始化模型。

[獨立 memory witness](independent-memory-witness/README.md)核對 36 numeric identities、6 linker contracts、152 個實際 ELF own-anchor HI/LO，另列 21 個立即 derived fixed windows。三十三個 SRAM numeric bases 在 Runtime 原 BSS，卻在 BOOT 原初始化範圍外。BFB4+512 與 CAN aux base C1B4 同數值，不等於獨立 allocation 或共享 ownership。

[獨立 provider/GP witness](independent-provider-witness/README.md)核對兩份既有 R56 ELF 各 20,252 executable bytes／7,050 instructions，有限解碼沒有未知 encoding 或 FUNC coverage gap，唯一 GP write 位於 reset。六個 decoder 反例另驗證。這不證明 ROM／未重建函式保持 GP，也不執行其指令。30 個 ROM slot 的 178 個 load sites 與局部來源鏈只證明數值關係；188 個間接轉移是本次 parser scope，與舊 186 的差異不代表新增 native 功能。

## 必須保留的未知與更正

- GP+384 在原 BSS，84CC／84D0 局部鏈讀 4-byte callback 後間接呼叫；zero 覆蓋不能證明有有效 callable pointer。
- RAM0／RAM4 分別由 8198／18496 讀 callback，兩者都在原 copy/zero 外。實際 writer、provider 值、建立時序、呼叫 ABI 尚無證據。
- RAM8 只在歷史 host 合成負向測試出現，沒有 native 存取 PC；不宣稱 provider 或決定 reservation。
- C91C 原 1836C..18384 只將 a2=52、a1=0、C91C 地址傳給 ROM40048，HI addend=0。C91C+52=C950 為數值事實；引數單位／寫入副作用未知。52／53 的 host SPAN 僅為合成幾何反例。
- 本輪沒有讀 initialized data、RF lookup、opaque payload 或新的原始函式；保護邊界與歷史 canonical preview 的限制保持。

## 驗證層級與封存

[最初 RED](host-red-c.json)與 [C++ RED](host-red-cpp.json)各 325 checks／43 failures，stub 使新契約失敗；[初始 GREEN](host-green-initial-c.json)／[C++](host-green-initial-cpp.json)各 325／0。加入凍結130-row fixture、ROM pointer 與 endpoint 邊界後，[最終 C](host-green-c.json)／[C++](host-green-cpp.json)各 2,540／0，沒有把最終完整 fixture 冒充原始 RED 範圍。

[驗證器整合錯誤](host-verifier-integration-failure.json)保留兩次 PowerShell parse failure：JavaScript replacement string 將 dollar-apostrophe 當特殊替換符，已改 callback 保留字面文字；此錯誤發生在編譯前。最終來源通過 PowerShell parse 及兩語實際套件執行。

[未變動原生稽核](unchanged-native-audit.json)重新核 hash 與既有 R56 native producer 收據、函式／別名／RO／reloc，沒有重跑 native producer或增加 native body coverage。26 物件仍 258 physical／285 names／55 public／27 hidden／118 UND／886 reloc／441B RO。C／C++物件 hash 仍 db5b38dd…095f0／a8123165…19ffb。

[輸入與範圍](candidate-evidence.json)、[階段驗證](staged-verification.json)、[唯讀稽核](destination-readonly-audit.json)、[兩個獨立封存身分](independent-seals.json)保留。本輪 8 個 preimage、R23..R56 共34個封存套件及4,230個舊 package members逐項保持；新 manifest 是319個產品檔案／225個 C/H/PS inputs。兩個 worker 都在產品仍為 R56 時封存，之後未改寫；這個階段身分不等於 R57 最終產品身分。

下一步見[原機/BIN 條件](native-target-status.md)。未連網/API、未上傳、未接觸 BLE/CAN/UART/SPI/Flash、未執行或模擬任何韌體。固定資料仍是 server V4.1.00，原機 V4.1.60／MCU／PCB／resident ROM 未取得。
