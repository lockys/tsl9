# ID2966 version gate：有界靜態證據

執行 `python -B analysis/resident-version-gate-static/verify.py`。固定原始映像 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`、兩份 SDK carrier 的 SHA，以及 reset、直接呼叫鏈和 gate 的完整指定指令窗；不依賴反組譯器。15 個原始指令／literal 位元變異及 6 個候選 pointer／marker 變異直接測窗或資料 predicate，不靠外層 hash 拒絕。這是固定 bytes 的有限檢查，不是全程控制流、無寫入或 comparator 語意的證明。

## 來源及順序

* app 映像以 `0x8000` 為基址。`0x199F0` 的 LUI 建立 `s0=0x40000`；`0x199F4` 讀 `[s0+60]` 作 comparator target，`0x199F6` 讀 `[s0+52]` 作 a0 **指標值**，並非讀取 21 bytes 本身。`0x199FA` 設 a2=21；`0x199FC/0x19A00` 依 PC 相對位址形成 a1=`0x1AB1C`，指向 app 中的 `CH32V20x_BLE_LIB_V1.3`，末尾 `0x1AB31` NUL 不在 21 bytes 中。
* `0x19A04` 間接呼叫 a5；`0x19A06` 對完整 a0 作非零分支到 `0x19A0A`，零落入 `0x19A08` 自迴圈。原機 comparator 實作、記憶體效果和回傳契約未知；不得將前綴相等直接當成實機啟動成功。
* 固定原 app reset 窗 `0x186AA..0x18738`：正常順序先初始化 app RAM、設定 CSR、呼叫 clock；返回後設定 MEPC=`0x9008`，`0x18730` 不帶 link 跳至 `0x40000`。未知 resident 正常處理後若以有效 MRET 到 `0x9008`，且前置呼叫返回，直接路徑為 `0x900C→0x9250`、`0x9268→0x8E88`、`0x8EA8→0x199E2`，才到版本檢查。無法由固定窗排除中斷、異常、間接呼叫或外部寫入。
* 歷史 V1.31 SDK carrier 的 `0x40034` 為 `0x6E6A0`，實際 marker `CH32V20x_BLE_LIB_V1.31`；前 21 bytes 相等，第 22 byte `1` 不比較。V1.40 carrier 的 pointer 為 `0x6E890`，marker `CH32V20x_BLE_LIB_V1.40`，第 21 byte 已不同。兩者 `0x4003C` 都是 `0x20000442`，只是 linked RAM 數值，並非實際安裝或函式相容的證明。
* 僅對 V1.31 候選，既有獨立檢查 [copy order](../resident-copy-order-v131/README.md) 描述 `0x40000→0x6DE7E`，seed RAM helper、兩次 copy、zero，再以 MRET 使用 live 機器返回狀態；第二次 copy 最後來源 word 未被 HEX 捕獲。不能把後續 zero 當作先前讀取一定成功，也不能把候選初始化順序移植成原機事實。本 verifier 不重驗該獨立檢查。

本次沒有執行韌體、模擬 ISA、操作硬體或修改既有成果。原機 ROM 身分、pointer 的 live 值、候選 RAM code 安裝、比較函式、IRQ／trap、記憶體及 OTA 相容性仍未知。
