# 原 Runtime 的 ROM 邊界：可見指令與尚缺 provider

本目錄只整理原 ID2966 的數值控制／暫存器／load 契約。權威 current640 receipt SHA 為 `be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29`；actual C11／C++17 object 同為 `65eb6581e6855ad15771fd3d0348c9d192de19253dbde46f94a7c3a962db03d7`，witness 同為 `06d6ebd4f3fd889d24248624ff6e7d7ab2927817dcc6e7c0730b8d768d196ed8`。640 配置／8107 RELA／31 UND 與先前獨立 sealed review 相符。沒有改 ROOT、D、舊 seal，沒有實作模型或 provider。

最重要的區分是三個不同地址：reset 在 `18730` 以 **JAL x0 → 40000** 交接；候選 SDK 的 function table base 是 **40034**；候選 `BLE_LibInit` 是 **JT28 → 400A4**。三者不能互換。若 reset 能走到 `1872C`，原指令先把 `9008` 寫到 CSR `341`；但 `JAL x0` 不建立新的 RA，也不能證明 resident 會 MRET、回到哪裡、使用何種 arguments，或完成低 RAM 安裝。clock 返回後沒有重新建立 `a0=bleConfig*` 的指令，不能把這次交接翻成 `BLE_LibInit(config)`。

| 原碼邊界 | 單憑原指令可證 | 仍未證明 |
|---|---|---|
| `818C / 8198 / 819C` | 初次由 8180 進入時，s2=20000000；LW a5,0(s2) 後 C.JALR a5，link continuation=819E | 該 pointer word 的原值／安裝來源、callee；再次迴圈是否保留 s2／其他 register、callback／IRQ 行為 |
| `A37C..A38E` | LUI40000 → LW t1,+48；a0=GP+172、a1=0、a2=5；A38C JR t1 不新增 link | 是否真清除五個 byte、是否改其他記憶體／CSR、返回值與 caller-saved／callee-saved 保留 |
| `82A8..82D2` | LW t1,+4C；index 作 low32(12×entrya1)，base=2000C1B8；entrya0 非零時 dst=entrya2／src=low32(base+index)，為零時反向；a2=12，兩路共用 82CA JR t1，82D0 是跳回該 JR | 沒有 index guard；RAM 有效性、對齊、overlap、真正 read/write footprint、error／return 都仍需要 callee 契約 |
| `11D62..11D7C` | LW a5,+3C；a0=1A600、a1=live s5、a2=6；11D76 C.JALR，11D78 以原 returned a0 的完整 word 測零 | 指標可讀性、原 ROM 是否讀六個 byte、比較語義、回傳寬度及 clobbers |
| `907A..90B0` | 第一個 nominal40048 呼叫後，重用 s0 讀 nominal40080；第二次回傳低 byte 會存到 GP+166 | s0 跨第一個未知 call 保留、第二個 slot 的實值／註冊 ABI、返回一定合法 task ID |

保存的 V1.40 header 對 `4003C` 是 `tmos_memcmp`／JT2，候選型別為 BOOL，註解是 TRUE=same、FALSE=different；它不是 libc `memcmp` 的負／零／正契約。原 caller 只測完整 returned a0 是否為零，沒有把它縮成 uint8。`40048`／JT5 與 `4004C`／JT6 分別對應候選 memset／memcpy，候選型別不能替原 ROM 證明 memory effects。

`40130`／JT63、`40174`／JT80、`401A4`／JT92 分別有候選 RegisterService／SetParameter／PeripheralStartDevice 解釋。三組 registration 的完整原碼契約沿用 `residual-image-2026-10-21/registration-contract/` 固定 SHA `58643b60e35a8f8d2af156c2d23e6c2484947fbac1b76312c943f213fcf8c5f9`，本輪只核其 seal／四個 materialization-call 對照，沒有重做或修改。`19DE0`、`19DEC`、`19DFC` 三 canonical 仍真 UND；候選 record shape、caller-declared length13，以及 slot register arguments 都不能關閉原 read extent 或 callback ABI。

`ledger.json` 的 selected load inventory 掃過 current640 全部已捕獲 instructions，列出立即數為 3C／48／4C／130／174／1A4 的 **LW 或 C.LW**：共 161 筆，分別 14／67／72／1／6／1。這是語法候選集，包含其他 base register 的 RAM access，**不是 161 次已證 ROM 呼叫，也不是全 image／全 ROM reference 清單**。每筆記錄 raw opcode、base／destination register、read width、section 與附近 14 指令內相同 register 的 LUI40000。即使 LUI 相鄰，也只描述從該局部順序執行的地址公式；遠處或跨未知 call 的 LUI 不自動構成 reaching-definition／dominance 或 ABI 保留證明。

六個獨立 r2 原碼視窗共 320B，逐 instruction boundary 與 actual current ELF／原 BIN 比對。四個 synthetic raw operand 反例會被同一個 critical predicate 拒絕：JAL x0 被改成建立 link、40048 load 改成4004C、tail 改成 linking call、callee register 改變。這些檢查直接核 opcode/register/immediate，沒有只靠整份 BIN hash 擋負例，也沒有 CPU stepper 或執行原指令。

最小的可讀 C/C++ 描述應先是 **numeric boundary event**：source PC、direct／indirect、link 或 tail、已證 nominal slot、若 provider 有供應才記 loaded target word，以及 a0..a7 的 raw uint32 值與 known-mask。pointer／length／mode 先按可見 register roles 表達；未知欄位、call effects、live memory overlap、partial failure 與 return 由明示的外部 provider 補上。不要把候選 header prototype cast 成目標 function pointer，或把未觀察到的暫存器自動補零／截成 uint8／uint16。

actual object 的 `__tsl9v4160_rom_entry` 是真 UND／NOTYPE／size0；numeric witness 同名符號是 ABS40000／NOTYPE／size0，且 current640 沒有 `[40000,70000)` 的 resident allocated storage。後者只是地址假設，沒有提供 pointer table 或 callee bytes。`official-source-manifest.json` 的 header origin 明寫官方參考、不是 TSL9 board proof；本輪只讀取本機保存資料，沒有向該 URL 發請求，也未把其他版本 candidate 當成本機 provider。

最終 APP BIN 可以攜帶這些原指令，卻仍需匹配的 resident entry、slot pointer words、callee bodies／ABI、低 RAM 安裝內容及硬體／IRQ 契約，才能推進到實際執行與 OTA 接受證明。這些缺口本輪沒有關閉，`provider_generated=false`、`target_ready=false`、`ota_verified=false`。

只讀重播（host 靜態分析，r2 僅 disassemble）：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B './apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/rom-abi/prove-rom.py' --check
```

此工具使用固定 W 快照與 tool paths；`--check` 重算 ledger 並逐 byte 比對 seal members，不產模型、BIN、ELF provider 或網路請求。
