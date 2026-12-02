# 兩次外部返回後的 dispatch restore

新增 `test_return_restore_next.py` 和 `restore_12a5e_next.c`；既有檔案不變。固定全 BIN 長度 76800 與 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。從 `0x12a26` 執行至間接呼叫，假設它返回 `0x12a50`，注入第一個合成返回的 sp/s0/a2 與共用 sparse byte RAM 寫入；執行至 `0x18ca4`，假設其返回 `0x12a5e`，注入第二個合成返回的投影暫存器與 RAM 寫入。接著以既有 pinned opcode 白名單 interpreter 執行原 `0x12a5e` 的兩次載入、sp 調整與 ret，對照實際編譯的 C 模型。每段比較投影、事件順序和 RAM；第二段比較完整 32 暫存器。第二次返回投影是獨立合成輸入，不聲稱符合任何 ABI。

600 個固定種子案例、三段各 C11/C++17 共 8 種組合，涵蓋 record/stack 精確及部分 alias、第一與第二 call 覆寫 saved ra/s0 的完整及部分 byte、返回 sp 變化、32-bit 位址 wrap、載入先後、間接跳轉和 ret 清除低位。第二次寫入分別測不覆寫、部分覆寫、清零與完整覆寫，並以固定預期值檢查首次寫入存活及奇數、偶數、零返回位址。實際編譯的 C11/C++17 負向模型把 s0 載入位址改成 saved ra 位址，兩者均被差分偵測；此負向控制不涵蓋所有可能錯誤。

```text
python experiments/v4160-record-dispatch-entry-next/test_return_restore_next.py
python -O experiments/v4160-record-dispatch-entry-next/test_return_restore_next.py
```

本機兩者通過。MSVC 初始化提示缺少 vswhere.exe，但編譯、連結及測試成功，編譯產物在暫存目錄。

局限：兩次外部呼叫是否會返回、返回值與副作用均未知，測試只驗證指定合成狀態下的組合，不執行兩個外部呼叫；第一與第二邊界注入的相同程式供兩側使用，不獨立驗證注入本身。前段與 restore 沿用手工 opcode 映射，可能與模型有共同錯誤；第二段沿用有限解碼器。sparse RAM 的未初始化位元組為零，允許 wrap/未對齊，不表示真實裝置支援；未模擬 fault、中斷或硬體。未投影的第一階段暫存器以零填入。
