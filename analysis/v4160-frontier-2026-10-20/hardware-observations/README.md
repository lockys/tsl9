# ID2966 高位入口離線觀察

固定原 BIN：`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，76800B，沿用原 VA base `0x8000`。本次獨立檢查十個入口，共762B。逐指令寬度與 bytes 對回原檔；自行解碼分支、記憶體 offset／register 與部分 PC-relative 算術。完整指令、CFG、raw-bit 欄位、caller 片段、來源與工具 SHA、可重播 r2 指令都在 [observations.json](observations.json)。

| 入口 | 可見指令範圍（end exclusive） | bytes | 數值行為 |
|---|---|---:|---|
| `0x18E1C` | `0x18E1C..0x18E86` | 106 | 0x40010400 加 caller 提供 offset，依 mask／條件做 ordered32-bit RMW；局部無 offset 上界。 |
| `0x1904A` | `0x1904A..0x19076` | 44 | 0x40010008+(a1&0xFC)，清除 nibble 後重新讀取並 OR a0 位移；a0 未限成4bit。 |
| `0x19124` | `0x19124..0x19142` | 30 | 0x40021018，a1 決定 set/clear a0 mask。 |
| `0x19142` | `0x19142..0x19160` | 30 | 0x4002101C，a1 決定 set/clear a0 mask。 |
| `0x19160` | `0x19160..0x1917E` | 30 | 0x4002100C，a1 決定 set/clear a0 mask。 |
| `0x1917E` | `0x1917E..0x1919C` | 30 | 0x40021010，a1 決定 set/clear a0 mask。 |
| `0x196C4` | `0x196C4..0x1971E` | 90 | 參數位址的16-bit欄位組合、bit clear、copy；實際 caller 目的0x40013000。 |
| `0x1971E` | `0x1971E..0x1973C` | 30 | 參數位址16-bit bit0x40 set/clear；caller 目的0x40013000。 |
| `0x199E2` | `0x199E2..0x19B16` | 308 | 三個 ROM slot 呼叫、三個 selfloop、stack fields／6B copy、MMIO寫入，最後返回。 |
| `0x19B16` | `0x19B16..0x19B56` | 64 | ROM slot 呼叫、回傳byte存入RAM、外部direct call，再經ROM slot尾跳。 |

`0x18E1C` 的第一個 RET 在 `0x18E72`，仍有可達尾段 `0x18E74`、`0x18E7E`；`0x1971E` 第一個 RET 在 `0x1972C`，另一路會從 `0x1972E` 回到 store。`0x19B16` 沒有本地 RET，以 `0x19B54: c.jr t1` 尾跳。這些尾段均已納入，沒有把第一個 RET 當函式結束。

`0x196C4` 本體只用參數位址：`dst[0] = (old_u16 & 0x3040) | OR(src_u16[0..7])`；清除 `dst+28` 的 `0x0800`，再把 `src+16` 的半字寫入 `dst+16`。caller `0x1718C/0x17196` 才把目的定為 `0x40013000`；`0x1719C/0x171A0` 對 `0x1971E` 也提供同一地址。這是 caller 可證的數值，不據此命名實體周邊。

`0x199E2` 的間接呼叫與停留條件：

- `0x19A04` 呼叫 `*(u32*)0x4003C`，參數為 `*(u32*)0x40034`、`0x1AB1C`、21；返回0就停在 `0x19A08`。
- `0x19A38` 呼叫 `*(u32*)0x40048`，呼叫前 a0=sp+16、a1=0、a2=64。ROM 本體與 ABI 未閉合，不能命名為 memset。
- `0x19A0E..0x19A32` 對 `0x4002202C` 依序 read/AND `0x8FFFFFFF`/write、read/OR `0x30000000`/write、read/OR `0x03000000`/write；保留三次讀寫順序。
- `0x19AB4 -> 0x18F56` 後，本地 loop 複製 sp+8..13 的6B至 sp+40..45。stack word16==0，或 unsigned16 field20<0x1000，會停在 `0x19AE0`。
- `0x19AEC` 呼叫 `*(u32*)0x400A4`，參數 a0=sp+16；返回非0就停在 `0x19AF0`。
- `0x19AF8 -> 0x19106` 的參數 a0=64、a1=1；之後向 `0xE000E104` 寫 `0x80000000`、向 `0xE000E108` 寫1，恢復後返回。

另外，`*(u32*)0x4007C` 在這個本體只是載入並存到 sp+52，沒有直接呼叫。`0x1AB1C` 與21作為呼叫參數，不證明21B物件界限或用途。sp 欄位內可見 materialized 地址 `0x2000418C`、`0x1979A`、`0x197BE`、`0x197F0`、`0x197B8`；原始數值不等於已恢復 callback ABI。

`0x19B16` 在 `0x19B2E` 經 `*(u32*)0x40080` 呼叫，a0 是 materialized `0x1995C`；將返回低8bit存到 gp+388，呼叫 `0x19B56` 後重讀 unsigned8 給 a0。最後以 `*(u32*)0x40058` 作 t1、a1=8192、a2=192000 尾跳。gp+384／388 只有在保留的 gp=0x20004000 設定下，才分別是 `0x20004180`／`0x20004184`；本筆記不重證整體 RAM 初始化。

這些是原始位元可支持的數值操作及局部流程。ROM provider、動態呼叫 ABI、外部 callee 副作用、周邊名稱、時鐘／時序、硬體實際接受度與完整程式閉包仍未知。沒有 PCB／晶片印字證據，不能判定 SKU。未生成 native、未執行或模擬韌體、未接觸硬體或網路；未修改 experiment、既有 scope 或 D。
