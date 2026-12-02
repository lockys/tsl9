# R59 獨立 callback／ADC helper 靜態契約

已核對 14 個指定完整範圍，共 **978 bytes／366 instructions**；fresh r2、固定 Runtime raw bytes、原 canonical 的 `addr/size/bytes/opcode` 全部一致，canonical 未修改。完整逐指令證據、工具命令與 input hashes 在 [static-evidence.json](static-evidence.json)，機器可讀的參數／副作用契約在 [contract.json](contract.json)。沒有編譯、執行或模擬 target，也沒有連網、碰硬體或修改父 staging／產品。

目前產品身分為 sealed **R58，325 files／228 C/H/PS inputs**，manifest `f34d813aca3ef6226fca87542d2b46dffae5534c829179e9da123872c7e3fa45`。原 Runtime SHA 為 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；canonical SHA 為 `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。只對核准 code spans 解讀指令；整檔 hash 不代表解讀其他 body/data。

## 三個 callback 與 delay

**194EE..1950C（30B）** 先 fresh-load ROM slot `4004C`，把 incoming `(a0,a1,a2)` 搬成 `(a0=old a2, a1=old a0, a2=(old a1<<2) mod 2^32)` 再呼叫。回來後明確 `a0=0`。可確認參數方向與乘四的 wrapping；ROM ABI、參數單位、複製效果與成功不能從這個固定 return 判定。

**19512..19544（50B）** 保存 old a0／old a2，完全沒有使用 incoming a1。順序為 `18BEC unlock → 18C18 erase(old a0) → 18C46 program(old a0,old a2) → 18C0A lock → 194B8(1)`，最後也強制 `a0=0`，沒有按 callee status 分支。既有 `18C46` 來源會將目的地址以 `&FFFFFF00` 對齊，從 a1 指標固定讀取 256B（word offsets 0..252）；不能依 incoming a1 擅自縮短，也不能以 return0 宣稱 Flash 成功。底層 polling 可無限等待；這個 callback 沒有另外執行 page wrapper `9B6C` 的 CSR interrupt masking。

**194B8..194EE（54B）** 使用 `E000F000`：先清 base+4 bit0，將 `R8[GP+382] * raw a0` 的低 32 位寫 base+16、0 寫 base+20，再依序 fresh RMW base+0 OR16、fresh RMW OR33。重讀 base+4，直到 bit0 非零；最後 fresh RMW base+0 清 bit0。沒有 timeout、a0 本身不被修改，不能宣稱實體時間單位、零輸入立即完成或一定終止。

**19544..196B0（364B）** 使用 128B frame，先由既有 `8518` 將 SP+32..63 的 32B buffer 清零。保存 RCC `40021018/40021004` 兩個 W32，以及 `40012400` 外設 offsets `4,8,44,48,52,12,16,20,24,28,32,36,40,56` 共十四個 W32。這是十六個選定 word，不是整個 ADC 狀態；status+0、data+76 沒有被保存還原。

設定依原順序呼叫 enable/reset/config helpers；通道配置 raw `(a1=16,a2=1,a3=7)`。`1961E` 透過 `187E2(base,2)` 讀取狀態，`1962A` 在回傳0時回到 `1961A`，沒有 timeout。`187BA` 實際是 **LW32 base+76 再截低16**，不是硬體半字讀。取值後先再次 reset，然後先還原兩個 RCC word，再照原次序還原十四個外設 word；不能為了推測硬體需求重排。正常返回是 SP+28 保留的零延伸低16 sample；沒有證明實體 ADC 精度或硬體 callability。

## 其餘 helper 與邊界

| 完整範圍 | 可確認的寄存器契約 |
|---|---|
| `18636..18682`（76B） | 只識別 base `40012400/40012800`，對既有 `18EB4` 用 masks512/1024 先 set 再 clear。`1865A` 是 **4-byte JAL x0** 的 tail；其他 base 不呼叫 reset。 |
| `18682..186DA`（88B） | 按 raw config words／byte 對 base+4、+8、+44 做 RMW；沒有額外驗證欄位值。 |
| `186DA..186EA`（16B） | base+8 bit0，依 a1 非零／零 set／clear。 |
| `186EA..18702`（24B） | base+8 mask`00500000`，依 a1 set／clear。 |
| `18702..187BA`（184B） | channel/sample/rank 欄位 RMW；只有原 unsigned 分支，沒有完整 channel／rank 合法性檢查，raw a1/a3 也沒有先截位。動態 shift 採 RV32 低5位；不可修成另一套驗證過的輸入模型。 |
| `187BA..187C2`（8B） | LW32 base+76，回傳零延伸 low16。 |
| `187C2..187E2`（32B） | 固定 `40012408` mask`00800000`，依 raw a0 set／clear。 |
| `187E2..187EC`（10B） | 回傳 `bool(R32[base] & raw a1)`。 |
| `187EC..18804`（24B） | base+4 mask`04000000`，依 a1 set／clear。 |
| `18DE0..18DF2`（18B） | `W32[40021004]=(freshR32 & FFFF3FFF) | raw a0`；raw a0 未再 mask，19544 caller 給 `C000`。 |

共有 **21 個 4-byte JAL：20 個 rd1 call＋1 個 rd0 external tail**。所有 conditional branch 都留在自己的完整函式範圍；沒有新 AUIPC／初始化資料依賴。七個 shared targets `8518,18E78,18EB4,18BEC,18C0A,18C18,18C46` 均在目前產品來源中有實際 definition；證據記錄來源行與 definition hash，沒有讀取它們的新 original body。沒有進入 `18CAA`／identity／version／opaque payload。

## 限制與修正紀錄

本包證明 static code／寄存器搬移與已觀察存取順序，不證明 ROM slot 的實體實作、stack/GP 正確、硬體時序、Flash 成功、peripheral side effects 或 callable ABI。回傳值、輪詢完成與硬體效果必須分開。

兩次早期進度訊息的手工用語已更正：總長誤加成1078，正確為978；external tail 曾誤寫 C.J，實際為4B JAL x0。十四個個別長度、raw／decoder／machine evidence 都沒有因此改變；這些不是 producer 或原始 canonical 的修正。

最後 [final-audit.json](final-audit.json) 只核對 source/tool/input hashes、指定 evidence、產品 manifest 與這六個 non-generated files，不重跑成功 producer、不編譯、不觸碰 destination build。封存後停止修改。
