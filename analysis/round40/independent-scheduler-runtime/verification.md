# R40 獨立scheduler執行body原生驗證

檢查通過，沒有發現runner／init的指令或整合阻斷錯誤。「執行body」是研究範圍名稱；沒有執行原BIN、新target、ROM、callback或硬體。

## 來源與重現

[static evidence](static-evidence.json)固定Runtime SHA32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc、base8000及canonical SHA82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8。runner38條／96B與init19條／54B均fresh r2／raw／canonical逐條一致，RET後10B tail包含。

[RED](red-baseline-manifest.json)與[GREEN](green-baseline-manifest.json)各3檔，[platform](platform-baseline-manifest.json)26檔，來源／副本SHA前後相符。RED兩語各四個body只有4B MRET、四個失敗／0reloc，但13B AD正確，見[stub-red](stub-red.json)。未放寬oracle。

[unit auditor](audit_native.py)自行從固定raw／canonical建立四body、六direct edges與十PC pairs；[platform auditor](audit_platform.py)另編11個物件，特別檢兩層call、callback pointer與四組shared slots refs。R33 ELF parser／primitive checker與R36 MEPC checker先驗封存SHA，只AST載入函式定義，不執行舊主流程。

NDK Clang18／ld.lld，RV32IMAC+Zicsr、ILP32、freestanding、no-relax，C11／C++17。收據保留精確工具／source／object SHA、flags、commands與stack-usage，只做`ld.lld -r --no-relax`。

| 產物 | bytes | SHA256 |
|---|---:|---|
| unit C／C++ | 3468 | 990393cb672619c3f5e8731a299643beb878762f523ccf35884f1c8fe7aaccbc |
| 11物件C | 30860 | 62ed0d99625f574ecbf3f0d5d0858bd49502abb7e1d3684ce778c616cb158000 |
| 11物件C++ | 30980 | 2f4f0dadb9545095defea3a41c54d2bc009fb9ea5fc01732daa67e53e606205d |

## 具體證明

unit四body186條／540B，本scope150B，其他390B只作raw與binding檢查。只遮罩必須重定位的direct JAL／C.JAL與HI／LO立即數，每個site同時要求唯一reloc、type、width／rd／register、actual target或明確UND及own HI anchor。其餘byte精確相同，三個opaque JALR、SRA／bit loop、clear-before-callback、SB GP174與restore順序沒有mask。

兩個slots pairs各指`__tsl9_scheduler_slots` UND；第三個scheduler pair是code address，解析到實際96B runner STT_FUNC。全unit十pairs亦區分true function、opaque code-address、unbounded data與13B readonly AD，不把所有指標當同一種data。

AD為local STT_OBJECT、size13、SHF_ALLOC且無WRITE／EXEC，內容只和原19A84..19A91這13B比對，保留SHA。19A94只作unbounded `__tsl9_ble_service_callbacks`參照，未複製或檢視table內容。19736／1986A／12388／173BC／87C4／85E2均維持undefined；後兩者在本module是code-address pairs，不假稱直接call或已實作。

平台22 definitions／33UND／218relocs，無RELAX或非空SHF_ALLOC|SHF_WRITE。R36原9246的2B C.JAL解析到實際356B8E82，後者8EAE的2B C.JAL解析到實際54B9058，兩者皆implicit ra／type45，沒有dummy或絕對alias。

R38 producer的9110／9166，以及新runner9012、init906A，共四組actual HI23／LO24，全部name同一個`__tsl9_scheduler_slots` UND、addend0，low回各自own HI。這證明同一symbolic data identity，沒有另配detached array；不證明新physical layout或Timer鄰接。

原110個函式body及10個raw object SHA保留。MEPC仍HI23／LO24指向實際18B Runtime entry、t0接CSRW mepc,t0；328B table、20個zero／62個pointer、53個default primitive及imageentry JAL維持。新call／pair／sharedrefs與vector證據逐項列在[platform receipt](platform-evidence.json)，所有218relocations均解析檢查並保存canonical records SHA；完整ELF路徑與artifact SHA可重現，避免重複輸出過大。

## 未完成與界線

- ROM40048／40080 units、effect、event ABI與retention未知；a2=180恰等陣列bytes不等於已證明清零180B。第二call只重設a0，a1／a2不能沿用假定值。
- Callback prototype、callee-saved contract與並行修改未知；僅說明原body在正常callback返回之後的控制流，不把static推論當執行紀錄。
- GP174寫低8但raw return a0不mask；與R38 producer同byte identity已確認，新GP／storage alias及lifetime仍未知。原180B end與Timer原base均BEBC只為coverage／boundary證據。
- 六個新增unknown及原其他callee未展開；總21個callee、12個layout/data義務、最終range／stack／IRQ、residentROM、MCU與完整開機仍未閉合。
- 無final可燒錄BIN、OTA、target執行／模擬、BLE／CAN／Flash I/O或實體硬體驗證。

[最後live audit](final-audit.json)核對64個source guard、32個object SHA與fresh ELF、三份snapshot及Markdown links。所有producer保存實際R39／229files／94c790…before／after identity，對照封存prior-product；現行R40／234files／a1d57d91ec8772141c70d4cb030bbf7694fa7ac01437a9e024fb4ae296cb62e4單獨驗證。沒有重寫producer、重編native或放寬其他source／tool／artifact guard。

全程離線無網路／安裝／API，未讀19736／18CAA UID、935C身分鏈、13E6A／13EFC／13F00排除body，未處理UID／VIN。
