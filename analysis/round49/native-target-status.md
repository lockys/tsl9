# R49 原機／可燒錄條件

目標仍是可由原藍牙 OTA 寫入原硬體的 C／C++ BIN；目前只有20物件 ET_REL 與靜態證據，沒有可燒錄 BIN。

| 條件 | 已確認 | 尚缺 |
| --- | --- | --- |
| 來源與硬體 | server V4.1.00 Runtime／BOOT身份固定 | MCU／PCB、原機V4.1.60 dump與差異 |
| 原生初始化 | 925A→1524E接到27個真body及既有C634 helper | 4 direct callee＋9 callback refs、完整功能及生命週期 |
| 資料 | 14個新RAM保持UND、BFB0以既有BFB4−4表示 | 42 layout/data的原機綁定、指標有效性、alias／init來源 |
| Provider／ROM | AF18完整a0與低byte差異、C516兩次fresh讀取保存 | ROM／table／version、clear/register實體效果、callee-saved及stack契約 |
| 建置 | 227 physical／242 names、74928／75048B／610 reloc | final ET_EXEC、memory placement、short-branch範圍、完整BIN |
| IRQ／OTA | 353B RO、82/62vector與舊原生內容保存 | GP／stack／IRQ與callback ABI、image metadata／checksum／BOOT相容性、授權實體BLE OTA及啟動實證 |

不把ROM參數當成功實測、不猜RAM／時間單位、不補callback body。沒有原或重建target執行／模擬、網路或硬體操作。完整替代／混合原下層仍未決；ET_REL不可刷入原機。
