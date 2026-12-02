# ID2966／V4.1.60 OTA 接收路徑與 C/C++ 重建

本輪依原 `0ee641...2fb667` BIN 追到 frame parser／router 及 `9C4A` 命令本體，將缺失的原始命令片段納入 native partial，並以可讀 C11/C++17 重建其控制契約。原生整合與 host 模型分開驗證，未把其中任一種結果當作實機 OTA。

## 新版差異

W 仍要求 active、n1026、BE16 page0..27，寫 BOOT 區域的數值 alias `08001000+page*1024`，依序四次 `9C0A` 256-byte primitive。讀回每個 word 先讀 Flash 再讀 live RAM。mismatch 回一 byte255；成功呼叫 `9B8E` 配置1026B、存BE16 page、從 Flash copy1024B、要求W回覆，最後 tail-delegate給40068。配置失敗沒有這份回覆。舊版 empty W ACK 不能沿用。

E 新增 active→strict15→mode0→UID14 的完整順序，通過後才清active／排程／empty E。R 是 active→strict16→UID14→BE16 page→1026B echo，沒有 W 的 page27 guard。S 的兩 byte 回覆是先前保存的mode加capability1；UID之後會重新讀live mode。U 先清active再驗UID，mode1才排BOOT-transition callbacks。UID helper raw0才走通過分支。

原APK1.2.7的 UpgradeEnd 使用 mode+UID14、SendRead 使用 BE16 page+UID14；這些靜態格式可對上新E/R，不證明原App或硬體成功執行。四份已保存BOOT中，只有ID2815的W成功回1026B（由aligned source RAM補上2-byte page）；其餘三份回空W。四者S仍回原request。這可解釋來源版本的wire-format差異；不能推定ID2815就是裝置已安裝或適用的BOOT。

## 本輪實際產物

- `native-v2/`：新增原900B／6sections／7private NOTYPE0／70RELA；重用9C0A及既有storage，新增13B4C的零storage code view。完整ROOT為620allocations／7308RELA／63222code／3676RO／31UND。C/C++一致，36個實際負例均拒絕。
- `experiments/tsl9-v4160-ota-contract-model/`：可讀語義模型，六組合成測試，各427249項檢查。numeric memory與所有callee效果由顯式provider提供，不是硬體driver或wire sender；PROGRAM256仍是target9C0A的委派邊界。
- `protocol-review/`、`flash-reachability/` 與 `boot-variants/`：原raw、APK及四份BOOT的來源綁定證據。`existing-model-gap/`保留舊V4.1.00模型的覆蓋與新版差異。
- `model-review/` 獨立核對718B／242原指令與實際x64 host EXE；`integration-review/` 核對完整目前native object、舊storage／RELA／metadata、資料guard與code-view邊界；`delivery-review/` 核對本地交付範圍。

第一版view缺engine必填elf_type欄位，已保留其sealed evidence和失敗spec；`native-v2`只修描述、C/H bytes不變，完整CLI已通過。詳見 `integration-repair/`；未弱化驗證器或把standalone PASS冒充完整整合。

分析檔可能引用原工作區的絕對來源路徑；交付專案內的兩個工程則分別以專案內原始BIN重新編譯native partial與host tests。原配對storage模型、614配置及以前封存均保留。沒有新網路操作、實機／韌體執行或模擬、BLE/CAN/UART/Flash操作、可刷封包或自動發布。

原硬體／ROM／IRQ／記憶體與真實BOOT版本仍缺證，OTA傳送、斷電復原與重啟功能也未驗證。完整目標保持未完成，沒有可安全燒錄的重建BIN。
