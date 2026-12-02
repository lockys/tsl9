# R49：功能初始化鏈的 C／C++ 重建

原 1524E 已接到 27 函式／241 指令／746B 的實作，整合為 20 物件 RV32 執行層。C11／C++17 編譯與原指令／重定位核對通過；函式使用明確 RV32 組語。仍沒有可在原機啟動或 BLE OTA 燒錄的 BIN。

[程式](../../experiments/tsl9-contract-model/src/target_feature_init.c)、[介面](../../experiments/tsl9-contract-model/src/target_feature_init.h)、[unit verifier](../../experiments/tsl9-contract-model/verify-target-feature-init-native.ps1)、[oracle](native-specs.json)、[staged native audit](parent-staged-native-audit.json)、[capture及checker修正記錄](capture-notes.md)。

## 範圍與來源

| 原範圍（右端不含） | 指令／bytes |
| --- | --- |
| A2A0..A2B2 | 6／18 |
| A936..A94C | 7／22 |
| AED6..AEEC | 7／22 |
| AF18..AF66 | 28／78 |
| B060..B072 | 6／18 |
| B46A..B480 | 7／22 |
| C25A..C270 | 7／22 |
| C516..C544 | 18／46 |
| CD08..CD1E | 7／22 |
| CF4C..CF62 | 7／22 |
| CFF4..D006 | 6／18 |
| D0CC..D0E2 | 7／22 |
| D39C..D3B2 | 7／22 |
| D514..D526 | 6／18 |
| D5E4..D5F6 | 6／18 |
| DF2E..DF44 | 7／22 |
| EF6A..EF80 | 7／22 |
| F6FE..F714 | 7／22 |
| F906..F918 | 6／18 |
| F9C2..F9D4 | 6／18 |
| FDFA..FE0C | 6／18 |
| FEE4..FEF6 | 6／18 |
| 1000A..10020 | 7／22 |
| 10128..1013A | 6／18 |
| 10A9A..10AB0 | 7／22 |
| 1524E..152D2 | 37／132 |
| 1836C..18384 | 7／24 |

全部 exact ranges 的 fresh r2、canonical 與固定 raw 逐條相符。簡單 wrapper 截止於 JR t1，不把後面的 RET 或鄰近函式當本體。最初探索 head 有讀到部分鄰近指令；最終 oracle 只包含上表 27 範圍。AEEC 保留地址引用，沒有重建其 callback 本體。MCU 型號、ROM 實現及實體記憶體尚不能由這些地址確認。

來源仍是 server V4.1.00 Runtime，原機畫面 V4.1.60 的 dump 尚缺。固定 Runtime／BOOT／canonical 身份不變。前輪 opaque 1A334 資料限制維持；本輪未另讀其內容、產生獨立 hash 或匯出 literal。

## 已確認契約

原 925A（entry initializer offset44）的 4B JAL 指向 1524E。root 先以 ROM40048 provider 清除 gp+352、operand5，再依序呼叫：
`10A9A,D0CC,A2A0,AF18,D5E4,CFF4,1000A,C634,FEE4,D39C,B060,B46A,DF2E,CD08,CF4C,F6FE,F9C2,F906,FDFA,AED6,A936,C25A,C516,D514,EF6A,10128,1836C`。
末個 1836C 是恢復 RA／SP 後的 rd0 tail，保留最後 raw a0；不合成成功碼。C634 由舊 TX 18B 本體 strong hidden alias 共用。

- 十個 GP wrapper 的清除位置／長度 operand 為 180/5、196/3、232/4、240/2、252/5、276/5、284/3、288/4、300/3、304/4。
- RAM wrappers 的原地址為 2000BED0、BEE0、BEEC、BEFC、BF18、BF24、BF34、BF44、BF58、BF64、BF80、BF8C、BFA4、BFB0、C91C（所列地址均使用 2000 前綴）。清除 operand 依 oracle；ROM 成功／byte 單位與結構型別仍未證。
- C516 先以第一個 fresh ROM40048 provider 清除 BF18 operand12，再重新讀同一 provider slot，恢復 s0／RA，tail 清除 gp+208 operand8；不快取 provider、不補回滾或成功判斷。
- AF18 先清除 gp+192 operand4，再 SB3 到+1、SH771 到+2；fresh ROM40080 註冊 AEEC 位址。回傳 a0 以 SB 存低8位，但後續仍保留完整 raw a0，fresh ROM4022C tail 使用 a1=1、a2=1600。不能把1600解讀為已證實體時間，或把byte回讀替代完整a0。callee-saved s0／s1 是原caller的 ABI 前提，尚非原機實證。
- BFB0 的 HI relocation 使用既有 `__tsl9_state_bfb4` addend−4；LO 綁真正 AUIPC anchor。只證原數值位址關係，不新增 RAM 物件或宣稱結構 alias 已證。

27 direct edges 全為4B JAL（26 rd1／1 rd0）；16 I pairs（15 data／1 callback）逐證 HI23／LO24、原目標與 anchor，合59 reloc。14個新RAM UND及 AEEC 地址 UND 保留未知；不猜配置或 callback 內容。

## 建置、回歸與證據

兩語 unit 均 8852B／SHA c98273f3c6ff5701d73fb4c72b1dae20f3489d881679144ae4b710a95c1b2e27，1 public／17 UND／59 reloc。真 RED 的27個 RET stub 各使 verifier exit1／27 mismatch；GREEN 全通過。

20-object platform C 74928B／SHA a44a818505c0ad946202f3092f1e07308b04f5f8f8ae424bc406833e5bf99354；C++ 75048B／SHA ca8e59986f0203cb093bd38fb901d1c1dfbda76bd53e515d00061aeb64f3acc7。40 public＋15 hidden／55 UND／610 reloc，227 physical／242 FUNC 名稱。新增 C634 alias 缺失 RED 各 exit1，原17 TX body 仍通過；GREEN6 alias 與17舊 body 通過。十九個舊 object 中十八 raw SHA 相同，僅 TX alias 容器改 hash，舊200 physical／214 names、14 aliases 的 body／metadata、353B RO、82 slots／62 pointer reloc 與原 IRQ／MEPC 不變。

主486 body checks、另68 alias unit body checks；不是整個 BIN 覆蓋率。[staging](verification-staging.json)、[目的地驗證](destination-verification.json)、[RAM獨立複核](independent-feature-state/final-audit.json)、[初始化鏈獨立複核](independent-feature-orchestrator/final-audit.json)。來源凍結見 [unit](native-freeze-unit.json)／[platform](native-freeze-platform.json)。plan 分工句在 static producer 後修正，由 RAM worker 保留 historical plan preimage 與 drift receipt，不改原 producer。

## 距離可燒錄目標

55 UND＝42 layout/data＋4 direct callee（82C8、14AF8、935C、19736）＋9 callback-address refs；最後兩個 direct callee 與既定敏感 callback 本體不在本輪範圍。閉合一個 callee 不等於完成一個產品功能。

[必要條件](native-target-status.md)：原機 V4.1.60、MCU／PCB／ROM／RAM／stack／IRQ／callback ABI、全功能依賴、final ET_EXEC／short-jump placement、image metadata／checksum／BOOT 相容性、BLE OTA 與啟動實證尚未具備。完整替代或混合原下層尚未決，不擅自選擇。沒有 target 執行／模擬、網路、硬體或燒錄。本輪是進展，目標仍 active。R48 歷史封存不改。
