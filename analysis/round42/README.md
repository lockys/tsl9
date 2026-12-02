# R42：RF 原生執行鏈 C／C++ 重建

本輪完成六個 RF 完整本體（213 指令／632B），並接到現有十三物件 RV32 執行層。這是可重定位 C11／C++17 來源與靜態證據，尚未產出可刷寫的 linked firmware／BIN。固定來源仍是 server V4.1.00，未取得原硬體 V4.1.60 dump。

## 範圍與程式證據

[RF 來源](../../experiments/tsl9-contract-model/src/target_rf_runtime.c)／[介面](../../experiments/tsl9-contract-model/src/target_rf_runtime.h)／[規格](native-specs.json)／[單元驗證器](../../experiments/tsl9-contract-model/verify-target-rf-runtime-native.ps1)。

| 原位址區間（右端不含） | 角色 | 指令／bytes | 接線 |
| --- | --- | --- | --- |
| 171C2..17216 | completion | 29／84 | private；停止 task、清狀態、fresh callback、清除後 tail-call |
| 17216..1724A | retry | 16／52 | private；byte 遞減 wrap、完成／排程兩個尾分支 |
| 1724A..172C2 | task callback | 43／120 | private；完整 RET 後事件尾段 |
| 172C2..1730E | RF status callback | 22／76 | private；raw 狀態 gate 與 RX byte 次序 |
| 1730E..173BC | transmit producer | 59／174 | 公開 API tsl9_rf_transmit；原上游 17496 尚未移植 |
| 173BC..1743A | RF init | 44／126 | 公開 API tsl9_rf_init；既有 8E82 的 8FB8 call 現已解析 |

原 caller symbol tsl9_runtime_unported_173bc 與 tsl9_runtime_unported_1730e 以 asm name 保持相容；名稱中的 unported 是歷史名稱，不代表本輪仍 undefined。17176、17496 與其他上游不屬本輪六函式，不宣稱整條 RF 功能已閉合。

## 已確認的原指令行為

- Task 的 bit15 gate 使用 a1 的 sign-extended low16，但保留 raw32 s0 參與返回 XOR。17278 RET 並非函式結束。ROM pointer 401CC 在讀取 state+9／形成 state+10 指標前 fresh load。
- Status 先以 raw unsigned a0 與 2 比較，才作 (a0-17)&255。RX 讀取順序為 rx+1、rx+2→fresh state+10、rx+3→fresh state+11，沒有添加 null／長度 gate。
- Init 保留 state zero-fill 呼叫 operand 268、32B stack descriptor 與原 store/call 次序。這是 caller operand 證據，不代表 resident ROM 已實際執行初始化。
- Producer 的 ROM 4004C copy 長度是 full raw32 a4；只有寫入 state+9 的 a4+3 截成 byte。state+9 同時參與 busy 判斷與長度保存，不能建模為單純 bool。沒有推定 payload 上限或加入 clamp。
- Producer 的 header SH 為 low16((raw a0<<8)|(raw a0>>8))，不是先把輸入截成 uint16 的 byteswap；flags a2 也不是先遮成 0xF，只有末端 SB 截成低 byte。
- Completion 先 fresh ROM 4005C(task,2)，再清 state+8／+9，最後 fresh LW state+4 callback。非空分支依原次序 restore s0/ra、清 callback、恢復 sp、JR t1；a0 保留 completion 輸入。NULL 分支沒有強行固定 a0。
- Retry 的 byte 減法保留 0→255；zero 分支以 a0=1 tail-call completion，另一分支 fresh ROM 40058(task,1,2) tail-call。

以上結論以 native-specs、兩語編譯本體、重定位與獨立 static receipts 為證據。未證明 ROM 內部效果、nested callback ABI／生命週期、scheduler liveness、RF 空中傳輸或原機表現。

## 重定位與資料

新 module 僅一個 UND：__tsl9_rf_state，原基址 2000C79C；PC addends 為 0、4、8、9、10、11、12、13。沒有建立猜測 struct、配置 RAM 或新增 readonly data。原 BSS 範圍涵蓋該位址，不代表新版 linker placement、alias 或初始化已證。

四條 4B／type17 直接邊另證 rd 及目標；24 組 HI23／LO pairs 為 15 I-format(type24)、9 S-format(type25)，兩組 callback address 指向本輪實際 1724A／172C2，其餘 22 組仍引用 state。驗證器分別解碼 I/S immediate、保留原 opcode/register bits，核對 LO anchor、addend、原 signed immediate 與目標；不以清零整個 relocation 指令掩蓋差異。

留存本機 R9 官方 SDK header 與 layout 證據，條件性指出 descriptor 32B：LLEMode=1、Channel=37、Frequency=0、accessAddress=8E89BED6、CRCInit=00555555、rfStatusCB=172C2、HeartPeriod=4；所保留 slot 宣告亦支持 memcpy 的 uint32 byte length、set_event／start_task／stop_task 與 SetChannel 形式。這些 SDK 宣告尚未綁定到原硬體實際 ROM/table/profile，RF_Config 的返回效果與實際 radio 設定仍不能確認。本輪沒有網路下載或更新這些來源。

## 實際驗證與限制

[staging 驗證](verification-staging.json)、[目的地驗證](destination-verification.json)、[init 獨立封存](independent-rf-init/final-audit.json)、[flow 獨立封存](independent-rf-flow/final-audit.json)。

- 真正 RED／GREEN 兩語退出碼 1,1,0,0；不是手填預期。Unit C／C++ 各 4336B，SHA256 177f71baa3073f1809948ec4295f65fe240d71e7bddeb9d5e2ca466de360e841，2 public／1 UND／52 reloc。
- 十三物件 platform C 為 40108B，SHA256 c86a6641894663ccfb080cdfb0962631ec24107ada5c28edcda638be8968c439；C++ 為 40228B，SHA256 abe960e7670ee0589f2be3ea700b6e7d058f77987211e4fdce558e8a44fb75c3。
- Platform 為 26 public＋2 hidden alias／37 UND／309 reloc，135 physical bodies／137 FUNC names。舊十二個 raw object SHA 全部一致，原 129 physical bodies／131 names、82-word vector／62 refs、兩 hidden alias 及全部 353B allocated readonly bytes 均另證保留。
- 37 UND 分類為 16 layout/data＋16 directcallee＋5 候選 callback-address refs；數量持平是因解析 173BC 同時明列 RF state，不能當剩餘功能或完成率。
- Staging 四組、目的地五組（含 integrity）實際核對 260 個 body checks 與兩個 readonly data checks。這是本輪 cohort 計數，不是整個 BIN 的覆蓋率；沒有執行原或重建 target。

來源 identities：Runtime 76800B SHA256 32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc；BOOT 12288B SHA256 650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb。原始輸入不變。GREEN RF source SHA256 152de7ddd39bc01bd47c6667498bc20a557be264753bf2cf51ba56fc85f32e48。

[原機必要條件](native-target-status.md) 仍未全部滿足。沒有 final link、binary layout、實體 MCU／ROM／RAM／IRQ／stack 或 BLE OTA 證據；沒有動到 secret／identity chains，也沒有網路、CAN／UART／BLE／Flash 或硬體操作。本輪產品更新保留六份被改檔案備份；歷次封存未改。
