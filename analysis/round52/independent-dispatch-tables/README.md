# R52：兩張 branch-offset table 與 C544 alias 獨立查核

只讀取兩個明確 table 範圍 `[1A33C,1A358)` 的 28B 與 `[1A358,1A378)` 的 32B，未擴讀相鄰 opaque 1A334、初始化資料或其他 callback／lookup table。目標原碼與重建目標均未執行／模擬，無網路與硬體操作。

[靜態 checker](audit_static.py) 及 [收據](static-evidence.json) 以固定 Runtime SHA／base8000、fresh bounded r2、原始 code bytes 與完整 canonical 比對：mode8294 為 3 指令／10B，root14AF8 為 654 指令／1878B，既有 C544..C612 為 75 指令／206B。root 的 CFG 深層解讀由 peer 負責，本 worker 對 root 僅做 raw、位址、直接邊與 relocation binding 查核，不擴讀 67 個新 external callee。

## 已確認的 tables

每個小端 word 按 signed32 解讀，目的位址是 `tableBase + signedOffset`（modulo32），不是 entry 自身位址加 offset。兩個 root HI/LO 參照各指向真正 table base，原取 word 後再加 table base 並 JR。15 個結果均在 root 範圍且是完整指令起點。

| table base | ordinal | signed offset | target | root offset |
| --- | ---: | ---: | --- | ---: |
| 1A33C | 0 | -22560 | 14B1C | 36 |
| 1A33C | 1 | -22548 | 14B28 | 48 |
| 1A33C | 2 | -20954 | 15162 | 1642 |
| 1A33C | 3 | -20922 | 15182 | 1674 |
| 1A33C | 4 | -20890 | 151A2 | 1706 |
| 1A33C | 5 | -20826 | 151E2 | 1770 |
| 1A33C | 6 | -20762 | 15222 | 1834 |
| 1A358 | 0 | -21060 | 15114 | 1564 |
| 1A358 | 1 | -21052 | 1511C | 1572 |
| 1A358 | 2 | -21048 | 15120 | 1576 |
| 1A358 | 3 | -21020 | 1513C | 1604 |
| 1A358 | 4 | -20988 | 1515C | 1636 |
| 1A358 | 5 | -20988 | 1515C | 1636 |
| 1A358 | 6 | -20988 | 1515C | 1636 |
| 1A358 | 7 | -20992 | 15158 | 1632 |

table2 ordinals4／5／6 是三個獨立 slot，雖然同指 1515C，也不可合併或改序。這些數值只證明固定版本的控制流地址，不證明 route 的硬體／車輛效果。

## Alias 與 opaque address 邊界

新 `tsl9_internal_tx_apply_c544` 已驗證為既有 206B `tsl9_tx_apply_c544` 的 strong GLOBAL／FUNC／HIDDEN alias，section／value／size／bytes 全相同，沒有第二份本體。原 root 在 15084 將 s0 搬回 a0，15086／15088 restore s0／ra，1508A restore SP，1508C 為 4B JAL x0 尾呼叫 C544；沒有改成 JALra 或補猜測 host C prototype。missing-alias RED／GREEN 見 [原生驗證](verification.md)。

1051C 只有三個 a0 address operands 的證據，角色未知；**不宣稱 function 或 callback**，原內容／本體不讀。初始 plan 在 unknown／negative-coverage 名稱中使用 callback 一詞的歷史記錄保留，請依 [澄清收據](terminology-correction.json) 解讀；新 native symbol 僅用 `tsl9_dispatch_reference_1051c` 地址 carrier。

mode 位址為原 `2000BFB1`，共用既有 `__tsl9_state_bfb4-3`，不做新 allocation 或 struct 推斷。實際 native 每項皆為 literal0＋ADD32(type35) localCaseLabel－SUB32(type39) tableBase；C/C++ 的完整證據與 host negative probes 見 [原生驗證](verification.md)。[最後稽核](final-audit.json) 區分歷史 R51／290-file producers 與實際 R52／295-file current；目的地5runs由主方另行保存，這裡不以較早root verification宣稱R52已通過。最終位置、relocation range、GP／RAM、stack／IRQ、ROM ABI、下游實作與 OTA 仍未知。
