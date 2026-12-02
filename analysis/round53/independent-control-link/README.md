# R53：control 函式的 ELF／build 契約獨立審查

範圍限定為 8282..8294、829E..82C8、10564..10586、1063C..10642、10642..10692、10692..106B8、106B8..106EC、107B2..107C0，八個完整函式／104 指令／284B。[靜態 checker](audit_static.py) 與 [收據](static-evidence.json) 已以固定 carrier SHA、bounded fresh r2、raw code bytes 及 canonical 逐筆比對。沒有執行／模擬目標、網路、硬體或新的資料內容分析；控制邏輯深查由 peer 負責。

## 已獨立推導的 relocation inventory

| HI / LO 位點 | 原 identity | 型式 | symbolic expression |
| --- | --- | --- | --- |
| 8282 / 8286 | 2000BFB0 | I，LBU | `__tsl9_state_bfb4-4` |
| 82AC / 82B0 | 2000C1B4 | I，ADDI | `__tsl9_state_bfb4+512` |
| 1056E / 10572 | 2000BFB0 | I，LBU | `__tsl9_state_bfb4-4` |
| 10578 / 1057C | 2000BFB0 | S，SB | `__tsl9_state_bfb4-4` |
| 106A0 / 106A4 | 2000BFB4 | S，SB | `__tsl9_state_bfb4` |
| 106AC / 106B0 | 1049A | I，ADDI | existing RF-cancel body 的新 hidden alias |
| 106D6 / 106DA | 1063C | I，ADDI | 本 cohort 的 private definition |
| 107B4 / 107B8 | 1041A | I，ADDI | opaque address carrier，角色未知 |

共有 8 組 PC pairs（6I、2S）＋8 個 4B JAL，因此期待 24 個 relocation。HI 必須是 type23，I-LO type24／S-LO type25，LO 必須指自己的 HI anchor。HI mask `0x00000fff`；I mask `0x000fffff`；S mask `0x01fff07f` 僅排除 split immediate，保留 rs2／base／funct3／opcode。

JALra 位點為 10568→8282、1067A→8202、106CA→8202、106DE→9102；JALx0 位點為 1063E→105C8、10688→105C8、106B4→9102、107BC→106B8。全部保留 rd／width／type17，不能把 tail 改為 call。local defined JAL 若被 assembler 預先 resolve，需顯式 fixup 保留真實 symbolic binding，不能為湊 relocation 數而捏造另一條指令。

第一次 inventory 的 planned whitelist 在新發現的 0-addend store／1049A／1063C refs 停止，並非 raw mismatch；[初始 checker](diagnostic-first-inventory.py) 與 [發現紀錄](inventory-discovery.json) 已保留。完成分類後八個 code span 仍全部相符。

## Alias 與未證明事項

1049A 是既有 R46 private `tsl9_rf_cancel_1049a` 的已重建 20B 本體。本 worker 只核對其舊符號／原生物件 metadata，不另讀原下游 body。已獨立驗證 strong hidden `tsl9_internal_rf_cancel_1049a` 共用同 section／value／size／bytes，而非重複本體，見 [原生驗證](verification.md)。

8202 沿用 existing public definition，9102 沿用既有 hidden alias；105C8 繼續 UND。1041A 僅位址，沒有內容／角色／ABI 的推定。共用 BFB4 加減法不證明 struct、extent、allocation、physical RAM 或 ownership。預期平台計數須等真實 ELF 核對，不能從 plan 當成完成證據。

單元與23物件平台結果及原 RED 收據見 [原生驗證](verification.md)；[最後稽核](final-audit.json) 區分歷史 R52 295-file producer 與完成實際複製後的 current。原始 GP／ROM、IRQ／stack、最終配置、BOOT／OTA 接受、V4.1.60 硬體行為及完整替代／hybrid 策略仍未知；這輪不產生可燒錄 BIN。
