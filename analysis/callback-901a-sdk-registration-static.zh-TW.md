# 0x901a 註冊與 V1.31 候選 task dispatcher：靜態比較

範圍是 ID-2966 V4.1.60 decoded APP（分析基址 0x8000），以及公開 WCH V1.31 resident **候選**，不是裝置 ROM 擷取。整檔 SHA-256 分別為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`、`133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`。這些是靜態位址，不是量測的實機指標。

## 註冊與可能的派發鏈

* APP `0x907a` 首先透過 `[0x40048]` 呼叫，參數 `(a0,a1,a2)=(0x2000be08,0,180)`；`0x9096` 讀 `[0x40080]`，`0x909a` 的 PC-relative 組合產生 `a0=0x901a`，`0x90a2` 間接呼叫。返回低 byte 存至 live `gp+166`。前一呼叫需正常返回並遵守必要的暫存器契約，才可推導第二次呼叫。
* 公開候選的 table word `[0x40080]=0x43c4e`；同一候選 header 將該項標為 `TMOS_ProcessEventRegister`。候選 `0x43c4e` 在 count 小於 capacity 時，將輸入 a0 存至 `*0x200031c4 + 4*old_count`，回傳舊 count；否則返回 255 而不寫入。先更新 count，再寫 handler；不檢查 null，亦未證明原子性。
* 候選 `TMOS_SystemProcess` 為 **RAM table 第 0 項**，不是 0x400xx entry；初始化指令候選值 `0x200007d0`。其 `0x2000090a` 經 handler table 載入的指標間接呼叫，a0 為 task index、a1 為 pending 16-bit event。候選 code 的 flash 來源為 `0x40a40..0x40bf6`。參見 [候選 scheduler](../experiments/tsl9-resident-scheduler/README.md)。
* 因此只有在 APP 的 `[0x40080]` 實際對應此候選、成功註冊、表及 index 穩定、所需初始化完成等條件下，候選 dispatcher 才可能透過該表選到 `0x901a`。**未證明 installed ROM、初始化順序、實機 dispatch 或可達性。**

## APP event set 的條件資料流

`0x90a8` 的 `sb a0,166(gp)` 無成功檢查，故寫入的是返回低 byte；僅在 live gp=`0x20004000` 時位置才是 `0x200040a6`，並非已量測 RAM。`9124` 的 a2=0 路徑掃描 15 槽，找到首個 +4 為零時，`915c..9162` 形成 `low16(1 << i)`，`9166/9168/916c` 依序保存 callback、零 mode、argument；`9174` 從 nominal `[0x40050]` 載入 t1，`9178` 從 live `[gp+166]` 無號載入 a0，`917e` tail jump t1。a1 是遮罩、a0 是保存的 byte；位置相同仍以兩次 live gp 相同、欄位未被改寫為條件。若掃滿，會落入一般匹配／空槽搜尋，不能一律說該路徑發出 set。完整分支及未知呼叫影響見 [9124 分析](rf-tx-event2-9124.zh-TW.md)。

候選 V1.31 carrier 的 `[40050]=4354a`，保存 header 的 JT7 宣告 `tmos_set_event(tmosTaskID, tmosEvents)`；這只對應數值 slot 與宣告，並非已證實裝置指標、ABI 或 candidate body 效果。若候選註冊返回 255，APP 仍保存並可能傳送 255，不能把它當成成功 ID。候選 scheduler 與 APP local callback 表是不同結構；條件鏈不證明事件有送達或 dispatcher 有執行。

## 同一 API 的另一個 APP 呼叫與表

APP `0x19b16` 的 `0x19b26/0x19b2a` 建立 `a0=0x1995c`，`0x19b2e` 經 `[0x40080]` 呼叫，結果低 byte 寫 live `gp+388`。兩者均傳 handler 位址於 a0、保存返回低 byte；前者另清 15×12-byte APP callback 表，兩個 GP 欄位不同，不能混為同一 task ID。

既有候選初始化的條件表為 ID 0=`0x432a4`，1、2=`0x43326`。若初始化 count 為零且其後只有 `0x1995c` 一次成功註冊，ID 3 才是 `0x1995c`；`0x901a` 的註冊順序及是否成功尚未證明，故不可沿用 ID 3 或推定固定 ID。handler pointer 槽 `0x200031c4`，stride 4；pending-event pointer 槽 `0x200031e4`，stride 2。`0x901a` 自身使用另一個 APP 表 `0x2000be08`，15 槽、stride 12，並非 SDK handler 表。[既有條件表與限制](../experiments/tsl9-original-APP-task-binding/README.md)；[APP 消費者資料流](callback-table-consumers-static.zh-TW.md)。

候選 0x400xx 表另有 `40048→2000039c`、`40050→4354a`、`40058→43728`、`4005c→439a8`；這是候選表的數值比較，並不證明 APP 呼叫時安裝了該表。排程器返回後重新讀 live index 和 mask 合併事件；不應假設重入後仍操作原 index。

## 離線核對

`python scripts/verify-901a-registration-static.py` 固定 APP、候選 SDK、V1.31 header 整檔及三份逐指令 evidence JSON 的 SHA-256；另固定 APP `[9124,9250)` 視窗 hash，直接檢查 `907a..90b0` 原始 opcode、五個候選 table word，並逐條比對 APP `19b16..19b56`、候選 `43c4e..43c7e` 和 RAM scheduler `200007d0..20000986` 的記錄 opcode 與各自 source bytes（scheduler 使用證據中的 flash 對應）。JSON 的 opcode 文字是既有靜態解讀，checker 並非獨立反組譯或語義證明。

`python -m unittest discover -s tests -p test_901a_registration_static.py -v` 覆蓋每個輸入 hash mutation，以及繞過整檔 hash gate 對 APP 註冊指令、SDK slot、註冊函式、resident scheduler 和記錄 opcode 的 mutation、截短負測；APP scheduler 視窗每 byte 逐一翻轉最低位並檢查拒絕；不是全部可能 mutation 的窮舉。無硬體、目標執行或模擬；不改動原始輸入及其他工作。
