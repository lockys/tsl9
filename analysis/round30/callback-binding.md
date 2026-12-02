# Portable GATT callback binding

[公開介面](../../experiments/tsl9-contract-model/src/gatt_runtime.h) 定義 context-aware write callback。readonly table 具有兩個 NULL 保留欄與一個真正 C function pointer；context 指向存活的 gr_machine。ROM304 provider 取得參數 (logical GP,4,16,unknown numeric pointer) 與 typed binding。原 0x19A94 僅為來源身分，不當成可執行位址；不得 cast 此表給原 ROM。

此元件對應 0x8FA4 的單次註冊呼叫，沒有重建整個 0x8E82 初始化。參數 4 與 16 的意義、屬性表內容與 extent 尚未知，不能推成 64-byte 表。原 ROM 無 context prototype、回呼結構與 native thunk／IRQ 均未證實。

GP 與 BR 透過同一 role.runtime.core.context 使用相同 RAM backend；GP 時鐘直接跑既有 DA81B0 C，GR 將 ROM124 轉交既有 core.call。CCCD324 保留原始 attribute／value view 及 raw32 operands，僅第六 operand 改為 1；短 view 只在實際讀到時要求資料。正常封包才送 0x13E6A provider，沒有自行跳到 A0 或省略其驗證。

Binding/table/context 可在 caller machine 存活時保留。borrowed attribute／payload、RP scratch 與 BL U8／U16 物件只同步借用，provider 不得保留。gp_machine.last_request 是診斷用的未擁有 descriptor 副本；不延長 buffer lifetime，過期後不得解引用。新一次解析不會使用舊 request。API 非可重入，provider 不得在外層尚未返回時呼叫保留 callback。

GR 的 TRANSFER 關閉 GP／BR 入口；保留 BR callback 自行產生 TRANSFER 時，下一個 GR activation 會同步該狀態與最深 boundary，不再次處理封包。HALT 保留前綴但允許新的 activation。這是本機 C backend 契約；不宣稱原生 scheduler／中斷或硬體已驗證。
