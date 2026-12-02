# R27：A0 回報尾端、同步來源與 BLE 傳送 frontier

這份獨立查核只讀固定 Runtime、canonical listing 與目前交付的 host model。使用本機 r2 重新解碼六個完整範圍共 **597 條指令**，逐條核對 VA、size、bytes、opcode 與原 BIN；九個輸入檔前後 SHA 相同。[evidence.json](evidence.json) 記錄範圍 digest、來源 hash、結論與限制。沒有執行或 emulate 原 BIN，沒有網路或硬體操作，也未改產品來源。

## 已確認：13160 的來源可由同步 builder 消費

`13160` 配置 144-byte stack。在 `133BC` 呼叫 `8CFA` 前，a0 為當次報告 slot 的 U16 handle，a1=160，a2=sp+20，a3=76。報告來源是這次 activation 的 76-byte stack 區，不是持久化 heap buffer。caller 返回發生於 `133D8`，在同步呼叫返回之後。

`8CFA..8E12` 共 96 條指令。它先檢查 unsigned length<=1039；失敗直接返回。合法長度先將 handle／length／source／command 保存在 s2／s0／s1／s3。它優先查 GP+158，再 GP+162；handle 要相符且不等 FFFE，ROM316 查詢結果必須**恰等1**，才選擇該槽。

|項目|原碼位置與值|
|---|---|
|兩次查詢|ROM table +316，呼叫 VA `8D32/8D58`；明確準備 a0=handle、a1=GP+136|
|固定 SRAM slot|`2000B18C + 1062*index`，frame=slot+6|
|frame|`55 7F command length-high length-low payload sum8`；sum8=command+兩個長度 byte+payload，mod256|
|metadata|`8DD6` 寫總長=payload+6 到 slot+2；`8DDA` 寫 cursor0 到 slot+4|
|post|`8DF4` tailcall ROM80；明確 a0=GP+156+4*index 的 task byte、a1=1|

`8D90/8D94/8D9E/8DA4` 的 header store 先於 `8DFA/8E06` 的 source LBU／payload SB；複製為逐 byte forward 讀寫，重疊來源不能換成不具同樣順序的 snapshot 或 memmove。length0 不讀來源。這個 wrapper 沒有 heap allocate/free、沒有 slot busy gate，也沒有顯式保存 source pointer。到 ROM80 tailcall 之前，來源 bytes 已全部讀入固定 SRAM。因而在**這個 wrapper 本地資料流範圍**，不需要把 13160 的 stack 保留到之後的分塊送出。

## ROM316 的 ABI 與指標限制

上表是 caller 明確準備的 operands，不是已證明的 resident-ROM C prototype。第一個 query 時 a2/a3 尚留著 source／length；第一個 ROM 呼叫返回後可 clobber 這些 caller-saved registers，而第二次 query 只重新準備 a0/a1。這強烈支持二參數同步 table-query 解讀，但仍屬**推論**。不能把未重新準備的寄存器提升成額外 API 參數，也不能僅憑 wrapper 證明 ROM 的存取範圍、實際型別、result width 或 pointer retention。

GP+136 是固定 SRAM 查詢表位址，不是報告 stack 指標；它在離線 model 中被稱為 CCCD／connection query。ROM316=1 的含義在本地只是 gate 接受，不能單憑這裡證明整體實體連線健康、radio 設定、通知成功或 App 收到。實體 ROM 是否留存 table pointer、是否改寫內容、是否為純讀取，需 ROM／官方 ABI 或經授權板上證據。

## 已確認：後續 87C4 分塊流程仍是另一層

`87C4..8A3C` 的 217 條指令包含多種共用事件。本次核對 event1/event2 對固定 slot 的傳送流程：

- event1 先取 slot total/cursor，再查 ROM316，必須恰等1。remaining 是 low16(total-cursor)，再以 int16>0 判斷；非正或 gate 拒絕會清 slot total。
- chunk 上限為 low16(ROM184(handle)-3)，再與正 remaining 取小值；原碼沒有 MTU<3 或 chunk0 的額外拒絕。它設 retry byte=10，post event2。
- event2 在 retry byte 非零時準備固定 descriptor `2000BDF8+8*slot`：U16 attribute handle@0、U16 chunk length@2、U32 allocated pointer@4。
- ROM296 明確 operands 為 `(connection,27,chunk,0,0)`，回傳 pointer 先寫 descriptor+4，再以 ROM76 複製固定 slot frame 的當前 cursor 範圍。cursor 與 chunk 在配置返回後重新讀取。
- 複製後 ROM316 result **bit0** 決定是否 submission，與 builder/event1 的精確等1不同。ROM212 明確 operands 為 `(connection,&descriptor,0)`；attribute handle 先由 GP+42 填入 descriptor+0。
- ROM212 return!=0 或 query bit0=0 都呼 ROM300(`&descriptor,27`)，retry byte--，再 ROM88(task,2,2)。配置失敗也 retry--／排程，但不呼 ROM300。
- ROM212 return==0 時重新讀 cursor 與 descriptor length，前進 cursor，再 post event1。此 success 路徑沒有顯式 free；它不能單獨證明 buffer ownership 何時交給 ROM、descriptor 是否被留存、何時完成發送。

這些是 caller 指令的確認事實；ROM296/300 內部 allocation/free 深度、ROM212 所有權與回收時機、排程交錯與 over-air delivery 仍未確認。將 ROM212 稱作 notification-submit 是依路徑作出的合理推論，不是已驗證的 ROM 符號。

## Copy wrappers 與直接回報必須分開

`13960..139BA` 有 42 條：ROM112 allocate(length)，非零 pointer 才 ROM76 copy，再 `8CFA`，正常返回後 tail ROM104 free(pointer)。`13CAC..13CC8` 有12條：source==0 或 length==0 直接 tail8CFA，否則 tail13960。`13D7A..13D92` 有9條：把低 byte 放本地 stack，再以 length1 進13960。直接 `13160→8CFA` 不進這些配置 wrapper，不應因為統一 host API 而平白加入 heap gate。

## 目前 host 契約的涵蓋範圍

現行 `model.c:49-112` 的 tc_gatt_reply 先生成 diagnostic copied frame；未設完整 hook 時，alloc_ok/link_ok 是明示 scalar 條件。`ram_bridge.c:116-194,520-547` 的 candidate direct8CFA 會保留 mapped／borrowed live source、在選槽與 header 寫入後才讀來源，並跳過 heap；其他 copy wrapper 走另一路配置／複製／釋放。reply_view 在同步 callback 返回時還原 borrowed descriptor。

`ram_bridge.c:160-167` 的 replies_committed 是 SRAM commit／post request 計數。它沒有執行原 `87C4` event1/event2 分塊 consumer，也沒有證明 radio 傳送。`ram_bridge.h:20-24` 的 connection_status 仍是以邏輯 query address 提供的 host callback，不能當成實體 ROM316 prototype。完整的 native provider 必須另外明示 buffer 可讀範圍、同步 callback lifetime、實際 RAM layout 與 ROM 返還／不返還行為。

一個需防範的 **source-review risk**：native 在 query 前用 callee-saved registers 固定 scalar arguments；host candidate 於 query 返回後仍從可變的 m->handle／core->reply_length／core->reply_command 讀取。若 provider 允許巢狀 activation 或改寫這些 staging，outer call 可能改用新值。這不是已執行的 counterexample 或已確認的實體 race；原生化時應固定入口 scalars，或明確訂定且驗證不允許重入的 API 契約。

## 可立即離線重建與尚缺證據

可離線重建 builder 的 length/handle gates、固定 slot metadata、精確 checksum、forward alias 順序與同步來源 contract；亦可將 event1/event2 邏輯實作為 freestanding C/C++，由明確 provider 供應 ROM query/post/allocate/copy/free/submit。測試要覆蓋 length0/1039/1040/UINT32_MAX、FFFE／duplicate handle、query1/2/3、header/source overlap、待送 slot 被覆寫、scalar snapshot、signed16 remaining、MTU0/2/3、配置失敗、retry 與各 free path 的 live reads。

仍需證明 GP／data／BSS、slot/descriptor 實際 placement、指標型別與對齊、resident-ROM ABI／ownership、scheduler callback 地址、IRQ context preservation，以及確切 MCU／PCB／原 OTA 接受條件。本次證據只支持繼續原生化，**不支持宣稱已有可燒錄 BIN 或原機 BLE 相容性已通過**。

