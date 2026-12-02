# 8520 computed dispatch：靜態原始位元證明

原 ID2966 SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，VA base `0x8000`。獨立 raw operand／指令分區與 r2 對回，固定本地 span `8520..85C8` 為168B。

`855A..8598` 的62B可證為可達指令：15個4B `SB a1,offset(a4)`，offset依序14..0，接 `8596` 的2B `RET ra`。這些是 computed control 可以進入的指令；沒有用 raw carrier 猜補 hole。

| dispatch | 原始位元推導 | 有限域 | 合法目標 |
|---|---|---|---|
| `8556: JR 10(a3)` | `a3=(15-a2)<<2`；`8550 AUIPC t0,0`再加到a3；JALR清除bit0 | a2為unsigned0..15 | `855A+4*(15-a2)`，16個指令起點，含RET `8596` |
| `85B6: JALR -88(a3)` | `a3=a5<<2`；`85AE AUIPC t0,0`再加到a3；`85B4`於算完地址後保存ra到t0 | a5為1..15 | `8556+4*a5`，15個SB起點 `855A..8592` |

第一個 dispatch 的全部本地 incoming paths已由 raw direct-edge inventory核對：`8524`是unsigned `t1>=a2`，`85C2`也是unsigned `t1>=a2`，兩條 taken edge都建立a2<=15；第三條 `8546`來自 `8534 C.ANDI a2,15`，中間bulk loop不寫a2/t1。`8520`是168B內唯一寫t1的指令，常數15。沒有以signed comparison或不受限整數替代unsigned guard。

第二個 dispatch 的唯一本地 incoming是 `852C BNEZ a5`；之前 `8528`將a4&15存到a5，所以a5為1..15。`85B6`寫link RA=`85BA`，表內只有SB與RET，不改a1/a4/t0/t1/a5/ra。故此local-call context下，`8596 RET`回到`85BA`，再把t0保存的舊RA恢復。第一個JR不設link，表尾RET則用其原有RA。兩種RET context不可混為所有RET都回`85BA`。

首dispatch輸入n會執行n筆byte store，offset n-1..0；n=0直接到RET。第二dispatch輸入m會執行16-m筆store，offset15-m..0，之後local return。`85BC/85BE/85C0`將a5改為m-16，a4前進16-m，a2減少16-m，再由unsigned guard決定後續。這些是原始暫存器與位址算術，不推定周邊、SDK名稱或安全的destination範圍。

[hostchecker.py](hostchecker.py) 是靜態證明檢查器：解碼 raw opcode/register/immediate、全部direct incoming、t1定義、table指令與bitvector位址公式，再列舉已證域。它沒有CPU stepper，也不執行原指令或硬體模擬。9項out-of-domain index負例被拒；另5項raw mutation由同一證明核心拒絕，刻意不靠source SHA擋掉：unsigned guard改signed、mask15改31、JALR -88改-86造成落在SB中間、RET ra改t0、t1常數15改14。

完整原bytes、r2指令、分區、31條有限computed edges及條件式local-return edge、來源／checker／工具SHA和負例原因在 [proof.json](proof.json)。重播：

```powershell
python .\hostchecker.py <ID-2966-V4.1.60-decoded.bin>
```

結果為table62B、首dispatch16目標、第二dispatch15目標、9個index拒絕及5個raw mutation拒絕。本地單一entry語義未涵蓋任意外部跳入、自修改、記憶體fault、中斷／非同步效果；不證硬體接受、MMIO副作用、完整功能、ABI、部署或OTA。本scope只新增此報告及checker，未產native，未改其他scope、experiment、D或publication；未聯網、執行目標或操作硬體。
