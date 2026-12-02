本輪可獨立支持的第一個有限准入 proposal 是 `[19B70,19D20)`、432B，且只提供 `__tsl9_opaque_address_19b70` 與 `__tsl9_opaque_address_19cb0` 兩個 view。這是資料選取前的 source-backed 邊界提案；本 worker 沒有選取、解讀或保存任何新 original data payload，`target_ready=false`。

目前 actual R76 memory ELF 的 13 個真 UND／4591 relocation 中，兩項所有 symbolic UND references 分別只有 C992/LO C996 與 CAB6/LO CABA，HI23、addend0、LO24 指向自己的 HI anchor。對 R77 frontier、retained R75 code 與 actual ELF 獨立交叉核對，沒有拿位址區間或附近 symbol 當成物件大小。

兩者在既有 C7C0..CAC0（768B／237 instructions）內共用 C99E 的單一 byte load。所有從標準 entry 到該 load 的 retained CFG 都先經 C966 的 `LBU record[4]`、C96A 加1、C96E `&15`、C970/C972 的 packed byte 重組、C978/C97C mask、C980 branch；沒有 intervening call 破壞新建的 index。這裡的 mask 與支配條件都在 lookup **之前**，不依賴讀取後的修補。

令 `c=(uint32(record[4])+1)&15`、`p=(record[4]&240)|c`。原 `LBU` 與這組運算使 `p` 仍是 0..255。

| source-backed branch | lookup 前的實際 offset | 局部整數域 |
|---|---|---|
| C980 的 top bits 為0，C992 指19B70 | `16*((record[5]&15)+((p&48)!=0?10:0))+c` | 0..415，416 個連續 byte offsets |
| C980 的 top bits 非0，CAB6 指19CB0 | `16*((p>>6)+((p&48)!=0?3:0))+c` | 16..111，96 個連續 byte offsets |

C992 路徑的 C988/C98C 重新 `LBU record[5]` 並在 lookup 前 `&15`；C984/986 只使 row bias 為0或10。另一條 CAAA..CABE 路徑在 C980 的非零 top-bit guard 下，`p>>6` 為1..3，bias為0或3，row為1..6。兩條支配路徑及共同 join C99A/C99C 均由 retained CFG 機器核對。

`analyze.py` 另外只對這兩條明寫整數公式窮舉 uint8×uint8 的 65536 個數值組合，不執行／模擬 RV32。它確認局部整數域恰覆蓋上述連續 offsets；這不代表所有組合在真實韌體環境都可達，更不是實際執行 trace。

19B70 的 local-domain address view 是 `[19B70,19D10)`、416B。19CB0 的實際 read domain 是 `[19CC0,19D20)`、96B；為保留其原 numeric origin，provider view 為 `[19CB0,19D20)`、112B。CB0 的前16B numeric-origin prefix 已在 B70 的 source-backed domain 內，因此聯集恰為連續432B、extra=0。這是聯合 carrier 的覆蓋規則，不證明兩個原物件的 allocation、struct layout 或語意上獨立邊界。

只允許這兩個 view：B70 在 carrier offset0／size416，CB0 在 offset320／size112。**不要**因 carrier 含19D10的前16B便順便 define `__tsl9_opaque_address_19d10`。原 CD7C/7E 的 a4==5 路徑在 CDB8 讀 D10 offsets80..95，明確超過這16B；它必須保持未解，直到有完整的個別 consumer extent 證據。

其餘5項依父方優先順序保留為條件性 leads，沒有以本 proposal 准入 payload，也沒有宣稱完成 alias-aware writer closure：

| remaining lookup | 目前可確認的缺口／條件 |
|---|---|
| 19D10 | CD64 fresh LBU 的 a4 在 CD9C 先乘16；CDDA 的 `&7` 寫的是 a3／record 位元，沒有縮窄實際 a4。state255／counter15 的局部算式會到 offset4095。若要6×16B view，須另證 read 前 a4<=5。 |
| 1A18C | 104C6 boolean 選0／17 row；104F4 的 GP328 index 在104FA read前沒有 `&15`，10504/1050E 是 read 後才更新。entry index255、row17 會使用 byte273；34B view 需要 entry index<=15。 |
| 1A7C8 | A06C fresh GP184 byte 在 A07E 之前未縮窄，raw255會使用 halfword offset510。已知 A01E、A268 writer 都寫 `(old+1)&3`，但 A11A/A106 可在當次 invocation 跳過 A01E；全域 invariant 仍須排除其他 aliases／opaque effects。8B view 需要 entry index<=3。 |
| 1A2D0 | 11EC8 使用 GP332..335 counters，outer index0..3，ROM compare 的 raw count6；counter 在 provider use後才 increment／clear。counter<=1 的 quiescent invariant 才可支持48B requested view，且 ROM count 的 byte units 仍未知。中間曾 store2 再clear，IRQ／reentry效果未證。 |
| 1A76C RF lookup | 17606 fresh GP370 byte 在17618的 word read前沒有 `%7`，1762E/1763C 才更新。raw255會讀 offset1020。28B view 需要 entry index<=6 與 closed-writer／啟動前置條件。 |

原 reset 的 numeric BSS zero-loop 範圍覆蓋 GP184／328／332..335／370，但 coverage 不是已觀察的實體初值；它也不能獨自排除未知 provider、傳入 pointer alias、IRQ／reentry 或不完整啟動造成的 writes。上表反例是未加前置條件的整數／來源狀態反例，不宣稱那些狀態在硬體上必然可達。

純 host C11／C++17 可使用的局部整數契約是：輸入必須先以 uint8 定義，轉成 uint32 再加1；shift／乘法在此域無 overflow；先按 `p&192` 選原 branch，再用上表公式計算，不新增 channel/state 合法性 guard，不把其他5項的後置 mask／modulo搬到 first-read 前。這是 metadata lemma，不能替代保留原 register／call／memory 次序的 native reconstruction。

`proposal.json` 保存 exact critical PCs／原始 instruction bytes／來源行號、支配條件、actual symbolic reference 列表、數值域與有限 view 提案。來源使用 R76 已封存的 ELF／C／reset metadata、R75 retained code capture、R77 frontier，沒有新原 BIN／canonical／ROM 讀取、compiler／native producer／target 執行或網路／硬體操作。

讀後 pointer lifetime 另以 retained source 確認：C99E 將 B70 的 a5 pointer 覆寫為 byte 結果；C9A2→CAA4 先把該 byte 寫至 record+3，CAA8→C810／C812 再以 a0=s0 呼叫12864。CB0 base 雖仍在 a4，12864..1286E prefix 並未讀它，接著8214／8218先建立另一個 a5，821A 的 LBU 在任何分支／call／舊 a4 使用前覆寫 a4。因此這條直接 callee prefix 不會以殘留 a4 額外讀 CB0。這仍以 record／output／stack／provider pointers 有效且不干擾為一般 memory-validity 前提；不排除任意 alias、異步寫入、不同 internal entry 或未知 provider。

本契約只綁 R77 最初2241B SCOPE 的 exact append-only prefix，SHA `84057995263b799d5b34362c7cb50c66b94e42d130ea5f42d92bb47ddefe97fa`。父方後續准入或 data capture 不屬於此 initial proposal phase。`final-audit.json` 列其餘三檔 bytes/SHA 與 input guards，自己不作自雜湊；成果四檔，封存後停止修改。

Frontier 的初版68104B／SHA `7bd2d28aa890653155162fea7d8f75bd02cea271e1ac98ae492914215044d1af` 曾因父方補 `scope_prefix_bytes`、`scope_binding` 兩個 metadata 欄位改成 current SHA `ac0a2be8f780b331fb95c111322dc4332574ce6c8bc4acc108097e46ca5db87e`。checker 先在 hash guard 停下；之後核對 `prior-metadata/frontier-before-prefix-fields.json` exact preimage，確認移除這兩欄後所有 JSON 物件完全相同，再分別保存兩個 phase guards，沒有弱化或替換原身分。

首次 seal 在 JSON round-trip 比對停下，原因是記憶體中的 tuple／整數 keys 與 JSON 的 list／字串 keys 型別不同，並非來源內容改變；尚未寫出 final receipt。checker 現在先以 JSON normalize 再作相等比對，self guard 路徑也固定為 absolute，重新產生 proposal 後才封存。公式、來源 guards 與 payload 限制不變。
