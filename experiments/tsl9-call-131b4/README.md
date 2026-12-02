# 0x131b4 間接呼叫：有界靜態見證

執行 `python -B experiments/tsl9-call-131b4/check.py` 與 `python -B experiments/tsl9-call-131b4/test_check.py`。輸入為 ID2966 V4.1.60 decoded APP，映射 `[0x8000,0x1ac00)`，完整 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。checker 固定長度、整檔 hash、連續指令及 pointer 所指前四 bytes；測試每個見證 byte 單獨突變、截斷及視窗外突變。這是固定機碼的人工解讀，不是反組譯器、控制流證明或目標執行。

* 從 `0x1316a` 線性執行：`0x1316e lui s1,0x40`，`0x13172 lw a5,72(s1)`，`0x13188 jalr a5`；之後 `0x131a6 lw a5,76(s1)`，`0x131b4` 對剛載入的 word 執行間接 `jalr`（目標低 bit 清零），不是直接呼叫 slot 位址。只有較早未知 callee 正常返回且保留 s1 等所需狀態時，這次載入的 nominal 位址才是 `0x4004c`；實際 word 與目標未知。入口可達性、中斷及其他非線性路徑未證。
* 呼叫前 `0x131a0/0x131a4` 給 a0=`word[gp+84]`，`0x131b2` 加 12；`0x131a8` 給 a2=4；`0x131aa/0x131ae` 以 PC-relative pair 給 a1=`0x1a69c`。該位置原始前四 bytes 為 `31 32 33 34`。指標及數值傳遞不證明 callee 讀取、複製或讀取範圍；4 僅為疑似 length 的數值，單位及語義未知。a0 的指標值、指向內容及方向也未知。
* 既有 `experiments/tsl9-memory-rom-contract/verify-v1.py` 對另一份固定 SDK header 核對 `FUNCITON_BASE_ADDRESSS=0x40000+0x34`、`BLE_LIB_JT(n)` 的 4-byte 索引以及 `tmos_memcpy` 索引 6，算得候選 slot `0x4004c`。這只是 SDK 類比，不是本 APP 所用 resident 映像、實際 slot word、ABI 或用途的證明；本 checker 不重驗 SDK header，也不假設此候選被安裝。

APP 之外的 resident 本體與實際執行狀態未取得，不能聲稱實機行為。沒有修改候選、產生韌體、訪網或操作硬體。
