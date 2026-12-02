本獨立審查確認：28 個 application-interval address UND 中，27 個有可追溯的 code consumer，足以支持下一步有界函式解碼；199FC 是明確的 copy-source data 反例，應繼續排除。這不是 27 個函式已重建、已執行或能在硬體呼叫的證明。`target_ready=false`。

`evidence.json` 逐項保存全部 54 個引用的原 PC、HI/LO bytes、獨立計算的 original target、caller 範圍、actual ELF relocation 與 own-anchor、最短不覆寫入口暫存器的 retained CFG 路徑，以及原 frontier 的 JSON pointer。27 個候選各有正向 consumer witness；53 個 code-address 引用分成 37 條正向 consumer 路徑與 16 條僅取消／比對路徑。取消查找本身沒有被當成 code 證據。

4 個入口經 106B8：106BA 把 incoming a0 移到 a5，106BC 把 incoming a1 移到 a0，106C2 `jalr a5`。另一組引用把相同入口放入 a3，通過 10642 的 10652 `jalr a3`；10A3A 是既有 109DC..10A9A 內的 shared tail block，不能另算一個函式。

其餘 23 個候選經 9102 的 callback 槽位。現有來源在 9144 或 91FA 寫入 slot+4；事件 runner 在 901E 讀同一 slot+4，9036 `jalr a3`。四個 actual HI23（9110、9166、9012、9090）都指向同一已定義 `__tsl9_scheduler_slots`，original numeric point=2000BE08，NOTYPE、size=0；此核對不證明物件配置大小。runner 的 mode byte=0 路徑會先清 slot+4/+8，再以已讀入 a3 的值呼叫；它沒有在清除後重新讀 callback。

下表列每個入口的一條正向 witness，所有其他引用與 caller 範圍在 JSON 中。地址均為十六進位；箭頭描述靜態 operand flow。

| 候選入口 | HI / LO | consumer 路徑 |
|---|---|---|
| 103EC | 1075C / 10760 | 10766→106B8→106C2 JALR |
| 10442 | 107C8 / 107CC | 107D2→106B8→106C2 JALR |
| 1044E | 10848 / 1084C | 10852→106B8→106C2 JALR |
| 1046A | 1089A / 1089E | 108A4→106B8→106C2 JALR |
| 1055C | 10724 / 10728 | 1072C→9102→slot+4→9036 JALR |
| 17AC6 | 180B2 / 180B6 | 180C2→9102→slot+4→9036 JALR |
| A20E | A02E / A032 | A036→9102→slot+4→9036 JALR |
| A2F2 | A55E / A562 | A572→A4AC→A4B4→9102→9036 |
| A3F4 | A4A4 / A4A8 | A4B4→9102→9036 |
| A400 | A4F2 / A4F6 | A4FA→A4AC→A4B4→9102→9036 |
| A9F4 | AC2A / AC2E | AC3A→9102→9036 |
| A9FE | AE22 / AE26 | AE42→AA6C；AAB8 a4→a0；AABA→9102→9036 |
| AA0E | ADF4 / ADF8 | AE14→AA6C；AAB8 a4→a0；AABA→9102→9036 |
| B072 | B434 / B438 | B43E→9102→9036 |
| B480 | BF30 / BF34 | BF38→9102→9036 |
| D3B2 | D4FC / D500 | D504→9102→9036 |
| D62E | DA8A / DA8E | DA9A→D798；D7C6 a1→a0；D7D2→9102→9036 |
| D63A | DADA / DADE | DAEA→D798；D7C6→D7D2→9102→9036 |
| D646 | DB18 / DB1C | DB28→D798；D7C6→D7D2→9102→9036 |
| D652 | DB5E / DB62 | DB6E→D798；D7C6→D7D2→9102→9036 |
| DF44 | E09E / E0A2 | E0A6→9102→9036 |
| ECEA | EE9A / EE9E | EEA4→9102→9036 |
| ED9A | EF04 / EF08 | EF0E→9102→9036 |
| F31C | F312 / F316 | F31A→F304→9102→9036 |
| F9D4 | FCF2 / FCF6 | FCFE→9102→9036 |
| FA14 | FD16 / FD1A | FD1E→FCFA→FCFE→9102→9036 |
| FBF6 | FB5C / FB60 | FB68→9102→9036 |

AA6C 的正向路徑有條件：AA72 的 byte comparison 必須不相等，AA88 的 incoming a2 必須為 0；其他分支可能取消排程或直接返回。AABA 是 **4-byte JAL、rd=1**，不是 tail，回來後 AABE 跳 AAA0。D798／D76C 則只在 `((LBU(GP+356)-7)&255)>1` 的靜態分支註冊；byte 7/8 走不註冊分支。四個 D6xx 入口的另一組引用也各通過 D76C→D788→9102，沒有把 helper 的原始返回值統一成成功。

199FC 的 HI/LO 是 1297E/12982，放入 a1；1297A 設 raw a2=110，12986 設 a0=SP+16，12988 呼叫 19944。既有 19944 在 1995C `lbu a3,0(a1)`、19962 增加 source pointer，再於 19964 寫 destination，另有 word-copy path。這是已重建指令的實際來源讀取證據，不是未知 ROM prototype 的推測。本次未選取任何 199FC 內容，亦未用 110 推造新的 payload 或配置。

已獨立核對 R75 memory ELF 的 70 個真 UND、4333 個 RELA；28 項目前都仍 UND、沒有 current code coverage。54 組 HI23/LO24 的符號／addend／own anchor 與 retained raw HI/ADDI 的 register、signed low immediate、uint32 target 方程全部相符。只讀 ELF header、名稱、symbols、RELA；未選取任何 ELF payload section。whole-artifact SHA 作身分 guard，沒有解讀其中的 opaque initializer。

來源為 R76 `unresolved-frontier.json`、R75 `code-final-capture.json`、`memory-c.json` 指定的 actual ET_REL，以及五份 R75 C source。`evidence.json/input_guards` 保存絕對路徑、長度與 SHA；`original_target_checks` 保留原 producer JSON pointers。本次不把舊 producer 的 equality 宣稱成新解碼。R76 SCOPE 開工時的前 2252B 以 append-only prefix guard 固定，SHA `d8b034119202f12e96d0e80f24f81ba077ba50e5e6e583b788ca11416cf5b8b3`；父方後續追加的 code admission／capture 不屬於此 consumer 契約。checker 曾誤把 10A3A 當獨立函式，其 StopIteration 在輸出證據前已修正為 retained 109DC 內部 block，沒有更改任何 producer。

下一步應對這 27 個精確入口各自證明 instruction boundary、完整 CFG、必要 direct closure 及 relocation。不能因為 consumer 證明就略過非法指令、重疊、computed jump-table 或不完整函式。scheduler 槽滿、取消、替換、沒有事件、ROM/provider 行為、pointer lifetime／同步、concurrent mutation、ABI、硬體時序與實體成功仍未證。無新的原 BIN/canonical/body/data/ROM 讀取，無編譯、執行／模擬 target、網路或硬體操作。

重現本機 metadata audit（只寫本目錄的 evidence，封存後請僅以匯入 `analyze()` 並比較既有 JSON 的唯讀方式核驗）：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B 'apk-analysis/tsl9-function-hardware/seventy-sixth-round/independent-code-reference-contract/analyze.py'
```

`final-audit.json` 列出其餘三檔的 bytes/SHA 與全部 input guards；自身 SHA 由封存回報提供，不進行自雜湊。成果共四檔，封存後停止修改。
