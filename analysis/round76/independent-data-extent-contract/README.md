# R76 remaining data extent contract

這份獨立研究只分析保留的指令、producer JSON 與公開 header。沒有開啟原 BIN、任何 referenced payload、initializer、UID、ROM 內容或 ELF payload，沒有編譯或執行 target，也沒有修改產品。

基線是已交付 R75：421 files／273 inputs，manifest `d214a56aed5d75880384996cf83dcf03a6cc57a3a2e0ae7a8cadd7b45d8a554e`。本輪 frontier 的 40 個 data/untyped，加上另列 application interval 的 `199FC`，共 **41 名稱**。本包是資料選取提案，不是原資料的准入或讀取操作。

`contract.json` 逐名稱保留 numeric origin、HI/LO site、load/call PCs、條件、必要窗口、建議選取窗口與 overlap。`evidence.json` 保留 349 條相關指令與來源 hash；`validation.json` 保存 15 個有限 host 範圍／metadata 反例，以及三個早期 host checker 錯誤的精確 source preimage。它們是輸入版本、變長指令地址與 S-form immediate decoder 的修正，沒有為了通過檢查而修改原生實作。

| 分類 | 名稱數 | 必要／operand bytes | 證據限制 |
|---|---:|---:|---|
| 讀取前縮窄的 byte lookup | 9 | 124 | 直接讀取範圍，不證 C array 型別或原物件 extent |
| ROM 比較 operand | 15 | 130 | 14 個 BLE operand 共109B，version operand21B；ROM ABI／成功仍未證 |
| ROM copy operand | 2 | 7 | `19D70`3B、`1A334`4B；只證 a2 長度 |
| 已保留19944 copy source | 1 | 110 | `1297A a2=110`、`12988 call19944`；保留 wrap／alignment／overlap 限制 |
| producer 安裝的 U16 lookup | 3 | 174 | count17／17／53、LHU、讀取前 index<count；需穩定配對的 pointer/count |
| 小型表 extent 尚無證明 | 7 | 不選取 | raw U8 上界不能代替原陣列大小 |
| descriptor ABI 未定 | 4 | 不選取 | 指標 operand 或公開 SDK 候選不等於原物件 extent |

30 個有限窗口的最小聯集為 **545B**。Parent 指定另選 `1A7D8` 原始 base byte0，作 numeric origin carrier 前綴，所以建議 selected 聯集為 **546B**。這一 byte 沒有被該 lookup 讀取；實際指令的可用 offsets 只有1..7。若採用8B選取，必須另行准入並保留真實原 byte0，不能填零、從別處捏造、或宣稱已證8元素陣列。其終點恰為 `1A7E0`，不跨入既有 opaque initializer。所有 selected 窗口互不重疊；相接不代表相同 struct。

三個 U16 窗口分別是 `1A0C8..1A0EA`34B、`1A0EC..1A10E`34B、`1A110..1A17A`106B。Producer 在 `0xEE72` 或 `0xEEBE` 先 SW pointer，再在 `EE80` SH count、`EE88` SH0 index，最後 `EEA4` 交給 scheduler。Consumer `ECFA/ED02` fresh LHU index/count，`ED0E` guard index<count，`ED38` 讀 pointer，`ED3A` index乘2，`ED40` LHU，再把值作 `ED4E` scheduler 的 a2。這證明元素寬度為2，不是 count 本身代表 bytes。沒有證明安裝步驟原子化、排程單位、時間或外部 provider 不會改寫共享 RAM。

以下7項仍保留 UND。數值是局部 raw operand 的數學 overapprox，並非執行觀察，也不是已證存在那麼大的表：

| 原點 | 局部 raw-domain offset／寬度上界 | 無法直接採小表的原因 |
|---|---|---|
| `19B70` | byte offsets0..415 | row是0/10加另一 byte 的 low nibble0..15；沒有<=9 guard；320B不能由鄰址推得 |
| `19CB0` | byte offsets16..111 | top bits 非0路徑給 row1..6；不是 prefix0..95；與前項 raw bounds 有重疊 |
| `19D10` | byte offsets0..4095 | 地址 row 用 fresh U8，descriptor 的 `&7` 沒有縮窄地址 row；未證 row<=5 |
| `1A18C` | byte offsets0..273 | `GP328` 的 `AND15` 發生在讀取之後；34B需要入口 counter<=15 |
| `1A7C8` | halfword offsets0,2,..510 | fresh `GP184` 是 U8，沒有讀取前的小上界 |
| `1A76C` | word offsets0,4,..1020 | `GP370 REM7` 發生在 LW 之後；28B需要入口 counter<=6；結果是 scalar bitfields，未證 code pointer |
| `1A2D0` | 6B operand 起點 `6*(2*position+U8)`，position0..3；末端最高1572 | 四次 loop 不是 state<=1 guard；48B需要 GP332..335 的入口不變量及比較 ABI |

這些 consumer 沒有提供 bounded code-switch jump-table 證據。單靠 source 中的 masks、先前 BSS zero 或某個 writer，不能排除外部 provider／其他 writer／中斷時序，也不能證明全程維持小型表不變量。

本機 `hardware/wchble_rom.h` 的 SHA 是 `fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e`，公開 WCH commit 為 `baef0054588f4826548429ff4e7a9257d752ef2f`。它自述 V1.40／2024-01-02。L2714／2721／2725 給出 `0x40000+0x34+4*n` 模型；L2773 的 JT2 是 `BOOL tmos_memcmp(...,uint32 len)`，**TRUE=same**，不能換成 libc memcmp 的零相等語義。JT6/L2777 的 copy 模型對上 `0x4004C`。這是公開 library reference，不能把它當 TSL9 的實際 resident ROM 版本、物理 ROM 或可呼叫性證明。

4個 descriptor 點均不選取資料：`19A94→0x40130/JT63` 對應公開 `GATTServApp_RegisterService` 候選，其中 a2=16 是 encKeySize，非16B descriptor 長度；`19A78→0x401A4/JT92` 對應 PeripheralStartDevice；`1A300/1A30C→0x401B0/JT95` 對應 CentralStartDevice 的 a1/a2 pointer 候選。需版本匹配的實際 consumer ABI、欄位 load 與 pointer role 才能證 extent；不能用3-word猜測或兩原點相距12B代替。header 各行與官方來源 URL 均收在 evidence。

可重現的 checker 只讀保留 metadata 並產生本包 JSON，不解碼或模擬 firmware。封存後執行 `python -B audit.py --verify` 只驗本包5個 member 與 receipt；不重跑或重標已變動的 parent／產品 phase。

`target_ready=false`。資料保留提案不證完整連結、resident RAM providers、MCU／PCB／IRQ／stack、BOOT、OTA acceptance 或可燒錄 BIN。
