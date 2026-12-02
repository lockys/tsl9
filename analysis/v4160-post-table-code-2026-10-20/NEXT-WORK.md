# 保留完整重建目標的後續工作

完整goal仍是以C/C++重建必要功能與原機執行層，經證據確認後產生可由原BLE OTA寫入原硬體的BIN。本輪指令capture與原位byte equality不取代功能語意或原機相容性證明。

1. 以最新actual ELF的116個UND及引用用途分類，對真正直接控制依賴做下一批raw／r2 CFG盤點；避免只依call／address名稱猜角色。69個舊直接入口及1069E已捕獲，不重做已通過的盤點；新分支揭露的新callee才是後續義務。保留已有storage、shared tails、真instruction boundaries與原symbol型別。
2. 對49個address名稱依consumer檢查code／data用途，未知型別與完整extent繼續明示。D7A4／D7B0／D7BC／D7C8目前只有PCREL materialization，不能憑位置猜填data或函式。1AAE8首次讀表index仍欠全生命週期不變量；原映像剩餘280B不能填出1024B全u8表域。
3. 四個新增finite dispatch與64個word已有完整domain／case／RELA證據，後續保留同址ADD／SUB multiplicity、初值0、operand identities及addends。新增body若再揭露有限表，先證guard及所有真targets再實作；遇無證callback或ROM slot繼續保留義務。五處ROM4004C與10846傳入callback不猜ABI。
4. 逐項整理功能語意與執行層證據，包含免打擾等既有host模型與原bin控制／資料流的對應；模型通過不能替代原機功能驗證。既有12B7A code view、27RAM views、舊226配置及1559semantic RELA是保留基線，新case與五個fallthrough不得破壞它們。
5. 使用者目前無法讀取chip／PCB印字；不重複索取。BOOT／resident ROM、physical memory／stack／IRQ、實際BLE OTA封裝／驗收與全部必要功能仍需具體證據。候選SDK、共用GP／SP、objects與numeric witness不能作硬體證明。

持續離線、不執行／模擬RV32、不刷寫、不造stub／假ROM／假RET、不補零或借別版缺失bytes。所有gate未證前保持 `target_ready=false`、`native_bin=false`、`ota_verified=false`。
