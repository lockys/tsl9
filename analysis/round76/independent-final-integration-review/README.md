# R76 staged native integration review

本包只審核已凍結的 workspace stage 與保留的 R75 artifacts，沒有改 parent source、D 產品、舊封存或資料界限契約，也沒有重跑 compiler／linker／native producer。Parent 另外執行的 D 驗證不冒認為本包的結果。此包沒有開原 carrier、ROM、實際 UID／VIN；沒有執行或模擬 RV32，沒有網路或硬體操作。

`evidence.json.complete=true` 來自獨立 Python checker 的實際 exit0；它讀取 ELF section／symbol／relocation metadata，對允許的 code／RO 作 byte 比對。新增資料只在 parent 已追加精確 scope 之後從保留 ELF 讀取，不列印 literals、字串或解碼內容。

| 實際 stage 層 | 獨立核對結果 |
|---|---|
| C／C++ dependency unit | 各147372B，whole SHA `4255775174e9b5bdbc10eb710a1f925da1d45a0099535251acd1ab87da5d3c4f`；236 physical／263 FUNC names，其中27 strong hidden same-body callback aliases |
| 新資料 | 全部546B、27 readonly groups、30 GLOBAL／DEFAULT／STT_OBJECT providers，精確 offsets／selected-window sizes；所有 group 與 slice hash 匹配 capture；資料 section 0 relocation |
| Unit 保存 | R75 原199 body／1036B RO 保留；pre-data R76 的263 FUNC／2369 reloc 保留；unit 的115→103 UND 只消耗12個，其他 provider 供別的 TU 引用 |
| C／C++ platform | 618 physical／707 FUNC names／89 hidden；434 public＝403 FUNC＋31 OBJECT；4591 reloc、3023B RO、51 UND |
| 舊 platform 保存 | 原642 FUNC names、2477B RO、4333 reloc 全部保留；57個舊 UND 精確變 defined，沒有新增 UND；37個 component 中35個 raw SHA 不變 |
| 唯二變動容器 | dependency_closure 與 feature_init；兩份既有 C 完整 prefix 均逐 byte 保留；額外 `tsl9_internal_r76_b060` 是原18B B060 的 strong hidden 共體 alias |
| C／C++ layout | 同一組 code／RO／reloc／UND；27新 data output groups 的 original-VA plan 逐項對上 scope，實際 ET_REL sh_addr 仍為0；沒有 synthetic allocated padding |
| C／C++ memory | 13 UND、38 RAM aliases 完全未改、35152B NOBITS、136B data destination／35016B BSS；新546B RO逐 byte／hash核對；沒有新 function 或 fake provider |
| strict final | 實際 exit1，13個 fatal undefined 名稱精確吻合 memory ELF；沒有忽略 unresolved 或產生 BIN |
| host metadata utility | 兩語各2540 checks／0 failure；108 native source guards、117 host inputs、53 frozen（41 whole＋12 prefix）、18個歷史完整 container prefix |

兩語 platform 的獨立 whole SHA 均為 `d7fb74f3b9208dbc746beb6d859af479c569fd669b461f5b79243fe5c56a97cb`。可用各 receipt 的 object path 與本包 guard 核對。Memory ELF 含未准入讀取的舊136B opaque initializer，因此不做獨立 whole-file hash；final-audit 以 metadata 與排除該精確區間的 length-prefixed byte-span digest 綁定 artifact，明確保留原 initializer 的 parent claim。這沒有把未讀內容當作已驗 bytes。其 memory unit parent SHA 與 R75 相同，38 bindings、原 initializer claim 及來源均保持。

30個 provider 的 size 僅代表選取窗口，不是 recovered C types、原 struct／object extent 或 ROM pointer ABI。`1A7D8` 選8B，其中原 base byte0只是獨立准入的 numeric origin carrier 前綴；實際 lookup 只讀 offsets1..7。其餘七項 state-bound lookup、四項 descriptor ABI、resident ROM entry 與 stack 仍構成13個 memory UND。

保留三種歷史差異：

1. Capture／data-window-scope 使用較早 proposal 的三項 U16 table condition 文字。後來封存契約更明確補上 completed installation／atomicity 未證。Bounds、category、origin 與 PC sets 完全相同；各自原始 selected-record SHA 保持，不互相改標。
2. Pre-data unit 的 PS path 後來被 final PS 更新。已用 `prior-code-phase/verify-target-dependency-closure-native.ps1` 的203642B exact preimage，以及 final C 前1063997B 的 exact prefix，重新綁定舊 producer；沒有把 current PS 冒認為舊來源。
3. Parent 的早期 layout／memory renderer 曾誤改 ELF magic byte70為13，在連結前失敗。`VALIDATION-CORRECTION.md` 記錄修復；本包只接受後來十個 terminal PASS receipts，且獨立解析真實 ELF。此錯誤沒有改 target body 或546B資料。

本包有限 host metadata mutation checks 有6項，拒絕錯誤 binding／type／visibility／offset／size 與 writable data。早期本包 checker 的歷史 input／source 假設錯誤及 exact source preimages 留在 evidence，不冒認 native failure。完成 `--complete` 的實際 checker preimage也保留；其 stdout checkpoint 曾硬寫 complete:false，但保存的 report.complete=true 且 exit0，最後只修 summary 與封存讀回程式，沒有重跑 native producer。

`target_ready=false`。已保留原始 operand bytes不等於確認 MCU／PCB、原機 resident ROM 版本／callability、RAM0/4/8 providers、IRQ／stack、完整 BOOT、final VMA／LMA 或 OTA acceptance。本包封存後停止寫入；原始 6檔 data-extent-contract 保持不變。
