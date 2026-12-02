# 11 個 opaque address 的獨立用途審查

固定 ID2966 原 BIN SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，76800B，沿用 VA base `0x8000`。唯讀核對當前 `frontier-integration.json`：11 個地址、12 個 materialization。59 個已捕獲 code sections 共7068B，原始指令對齊掃描與 plan 中12筆完全一致；此 baseline 的直接 branch/JAL 沒有命中11址。這只描述固定 captured snapshot，不代表全 BIN 沒有其他引用。

| 地址 | 已捕獲 caller／reference | 可證角色／界限 |
|---|---|---|
| `17666` | `1772C/17730`，由`17740 -> 1753A`接收a5 | 原本僅傳值；新`178EA`直接尾跳提供入口證據，可捕獲58B。 |
| `1979A` | `19A76/19A7A -> sp+72` | 保存數值；未知ROM record用途，未證entry/ABI/extent。 |
| `197B8` | `19AA4/19AA8 -> sp+64` | 新`19BA8`直接JAL提供入口證據，6B本體尾跳`1929A`。 |
| `197BE` | `19A80/19A84 -> sp+76` | 保存數值；未證callback ABI／本體界限。 |
| `197F0` | `19A92/19A96 -> sp+60` | 同上。 |
| `1995C` | `19B26/19B2A`，`19B2E`間接呼叫 | a0參數交給`*(0x40080)`；未知ROM用途。 |
| `19DE0` | `887A/887E`，`8884`間接呼叫 | a2參數交給`*(0x401A4)`，a1=0；未知讀取範圍。 |
| `19DEC` | `8DB4/8DB8`與`8EE8/8EEC` | a2參數交給`*(0x40174)`，a0=774、a1=13；13未證是長度。 |
| `19DFC` | `8FBC/8FC0`，`8FCC`間接呼叫 | a3參數交給`*(0x40130)`，a0=gp、a1=4、a2=16；未證16或4是長度。 |
| `1AAE8` | `1783A/1783E`，`17844`直接LW | indexed u32讀取用途可證；首次index上界與完整提供範圍未證。 |
| `1AB1C` | `199FC/19A00`，`19A04`間接呼叫 | a1參數交給`*(0x4003C)`，a2=21；原始library label不證ROM消費長度或SKU。 |

新 direct-expansion CFG 提供兩個額外 incoming control，已自行核 raw bits：`178EA: 6ff0dfd7 = jal x0,17666`，`19BA8: eff01fc1 = jal ra,197B8`。因此另取 `17666..176A0`58B與`197B8..197BE`6B，完整本地CFG均可達；沒有產生native。前者經`*(0x40058)`間接呼叫、直接呼叫`90B0`並materialize`176A0`，仍有未知依賴。後者是`li a0,3`接`jal x0,1929A`，尾端沒有本地RET。兩者的直接入口證據不恢復原C ABI，也不把原NOTYPE address symbol升為完整功能。

`1AAE8`的關鍵次序：`17832`讀`u8[gp+370]`為i，`17836`算4*i，`17842`加到table base，`17844`讀word。`17856/17858/1785A`之後才算`(i+1)%7`，`17868`寫回。分支`177DE`比較的是先前資料word的bits，沒有檢查這個新讀取的i。保守局部域i=0..255需要`1AAE8..1AEE8`的1024B讀視窗；原檔終點`1AC00`，該base後僅280B。只有i<=69時整個word尚在提供的image內。當前不能把七筆看似規則的數值當成已閉合table，不能補原檔外bytes。這是分析未閉合，不是實機越界已發生的證明。

`19DE0/19DEC/19DFC/1AB1C`的raw視窗僅作顯示證據，不宣告原始完整object。`1AB1C`可見`CH32V20x_BLE_LIB_V1.3`文字，但library標籤不是PCB／silicon識別。其餘四個code-looking值（1979A/197BE/197F0/1995C）也維持地址角色；僅有可反組譯前綴不足證明incoming control或callback ABI。

完整 raw bytes、context、分支、地址算術、source/tool SHA、固定plan快照及 r2重播指令見 [review.json](review.json)。後續可先把兩個已證入口做獨立本體候選；data需要index全writer／alias／ROM或直接消費界限的證據。未知ROM參數、動態ABI與完整功能閉包仍未解。未生成native，未動experiment、D、publication或舊sealed scope；未聯網、執行／模擬目標或操作硬體。
