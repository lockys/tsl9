# 獨立 service metadata 更正

第一版獨立 verifier 的三個 service RAM 符號名稱順序配錯，並非產品 bytes 或 relocation 錯誤。原始 PC pair 算出的三個地址沒有改變：0x2000BFC4 對應 __tsl9_ble_service_state_12、0x2000BFD0 對應 __tsl9_ble_service_state_24、0x2000BFE8 對應 __tsl9_ble_connections_36。這些名稱是符號角色，不代表本次配置了那些 RAM，也不證明 ROM 會讀取的結構 extent。

[green-initial-check.json](green-initial-check.json) 保留實際兩語失敗：每語只有 service 0x12388 的三對 data symbol 檢查失敗；非 relocation bytes 相同，RTC 14 本體與所有 calls／兩對 RTC 指標檢查通過。修正獨立 mapping 後 [unit-evidence.json](unit-evidence.json) 全綠，產品來源沒有因此修改。

原版 verifier 完整保留在 [oracle-initial/audit_native.py](oracle-initial/audit_native.py)，SHA256 為 69378d1de9a43d4d2a3d856505057fa6edf2087c1662991b0019c0853c2d477a。RED／初次 GREEN 收據記錄的是該實際歷史版本，沒有重寫；live audit 對這個明確舊版本使用封存副本，並獨立檢查現行 verifier。原版歷史腳本移到保存位置，僅作來源證據，不聲稱可從新位置直接執行。
