# R79 BLE 回呼相依的 C/C++ 靜態重建

本輪在既有原機重建實驗加入41個入口視窗，23段實體程式共9868B／3323條指令；共享尾段只配置一次。C與C++離線編譯均通過，memory未解析相依8→4。這是部分程式重建，尚無可經原藍牙OTA燒錄的BIN。

四份已保留的12B描述資料，以8條R32重定位指向真實重建回呼，保留4個原始空指標。兩張原有跳轉表共96B，24項位移保留48條ADD32/SUB32；原字節經解析後比對，不以連結前placeholder判斷相同。另加入有條件的12B複製視窗，型別與身分用途未知，不能推論其完整物件邊界。有效stack、非回繞及目的位址條件尚未獲原機證明。

原618段程式／707個FUNC／4591條重定位保持。新增後771個FUNC錨點、5654條重定位、4633B RO、675個配置區塊。新錨點包含23段發射區域與41個入口視窗，不能當作64個獨立原始函式。16個已存在LOCAL函式只增加section-relative名稱，不改原binding、不用絕對PC代替程式。101組AUIPC pair與74個ROM slot間接呼叫位置已靜態核對；ROM實體與ABI仍未知。

程式為C/C++加RV32/RVC literal inline assembly與語意重定位。`void(void)`僅作發射錨點，不是恢復的原始函式原型。Python與Node僅解析metadata與指令位元，不執行或模擬原始／重建目標。

證據入口：

- [程式區間與CFG封存](independent-callback-code-contract/seal.json)：41入口／23區間／101 pair／兩張表／74 ROM sites。
- [BLE描述資料契約](independent-ble-descriptor-contract/final-audit.json)：4個捕獲視窗；RV32三指標結構與公開候選標頭相符，未證實實體ROM。修正先前標頭索引判讀：V1.30 API巨集存在於`aliases[].exact_definition`。
- [額外指標與12B條件](independent-extra-pointer-contract/final-audit.json)：排程器的store→load→JALR鏈與有條件複製長度。
- [19D10索引限制](independent-d10-invariant-contract/final-audit.json)：來源可見值不足以閉合ROM／alias寫入，不縮小原始讀域。
- [原生遷移獨立核對](independent-native-migration-review/final-audit.json)：原始指令位元、重定位、共享尾段與原符號保留的交付審查。
- [原始程式捕獲](native-code-capture.json)、[相依入口盤點](callback-provider-frontier.json)、[LOCAL alias試驗](local-alias-probe.json)。
- [目前剩餘條件](native-target-status.md)及`verification-r79.json`中的兩次實際指定目錄驗證收據。

來源固定V4.1.00，並非截圖V4.1.60。全程離線；未呼叫API、傳送裝置識別資料、操作BLE/CAN/UART/SPI/Flash、執行或模擬目標。舊輪收據與來源快照保留，不將靜態驗證當成原機測試。
