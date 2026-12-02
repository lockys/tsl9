# 保留完整重建目標的後續工作

完整goal仍是以C/C++重建必要功能與原機執行層，最終經證據確認後產出可由原BLE OTA寫入原硬體的BIN。本輪原位指令捕獲與byte equality不等於完整功能、原source或硬體相容性。

1. 以latest actual ELF的116UND及實際引用分類，追47個direct-only與兩個mixed身份的真控制義務。前輪66入口及本輪五finite domains已捕獲，不重做已通過盤點；新callee才是後續義務。遇共享／舊storage先證真邊界與section binding，不重配bytes、猜RET或偽造ABS實作。
2. `AB02`、`137C0`為單一NOTYPE UND，各有direct與materialized用途。後續捕獲真code時要保留原address身份，另給captured FUNC helper，不將opaque名直接改FUNC或把count變動當依賴完成。
3. 66個materialized-only身份依consumer續查。19EA8／19EB8／19EC8的局部16B與1AB50保守8B目前只是後續proof候選，須證明正規化、讀取寬度、實際入邊與舊配置關係再提供carrier；不得因看似字串／表或地址間距就擴大完整物件。D7A4／D7B0／D7BC／D7C8只向9124傳址，完整extent與callee讀取契約未知。
4. 五表189words、四literal61B與原86relative expressions是保留基線；後續保持同址ADD／SUB multiset、兩operands與addends、零初值／literal原值差異，以及舊315配置／global+local views／3174RELA。新增body若出現nested finite domain，先證guard與所有targets再續capture，不能用舊span硬切或補零。
5. 原unknown runtime pointer與新七indirect仍須追callee來源及ABI；目前已知direct／finite computed入邊無bypass，不等於證明任意indirect entry或全image alias不存在。1AAE8首次index全生命週期缺口及原image尾端缺744B繼續保留，不能縮域為7或借別版填表。
6. 功能語意與執行層須逐項與原指令／資料流對應，包含免打擾等既有host模型；模型或編譯通過不能代替原硬體功能。使用者目前無法讀chip／PCB印字，不重複索取；BOOT／ROM、memory／stack／IRQ、全部必要功能與BLE OTA封裝／驗收依舊需實證。

持續離線、不執行／模擬RV32、不連硬體或刷寫，不造stub／假ROM／假RET或缺失bytes。完整gate未證前，`target_ready=false`、`native_bin=false`、`ota_verified=false`。
