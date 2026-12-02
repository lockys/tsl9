# R27：原生A0報文與免打擾直接呼叫鏈

新增 [report_packet.c](../../experiments/tsl9-contract-model/src/report_packet.c) 與 [dnd_report.c](../../experiments/tsl9-contract-model/src/dnd_report.c)。目標仍是原硬體可接受的藍牙OTA BIN；**本輪是C/C++來源與RV32可重定位物件，目標尚未達成**。完成後實際交付紀錄另存analysis/round27-delivery.json。

13160改為freestanding C：caller-owned84-byte scratch、8-byte dependency、真實typed pointer與76-byte frame；保留live CFG重讀、兩次17F68讀取、ROM96只消耗low19 bits、auth分支及跨slot欄位繼承。RP_API_VERSION=2明示OUT完成效果，HALT／TRANSFER保留已寫prefix，incidental scalar保持unknown，不捏造native SP。DR直接呼叫RP，不fallback至opaque native；GD主機A0也使用同一來源。[呼叫與生命週期](callback-binding.md)。

| 證據 | 實際結果 |
| --- | --- |
| [packet指令契約](independent-packet/contract.md) | fresh r2核對25 ranges／439指令，符合canonical與BIN |
| [queue／通知鏈](independent-reply/README.md) | 6完整函式／597指令；ROM316為connection query，通知在87C4／ROM212 |
| [獨立packet與adapter](independent-packet/final-review.md) | 每語言packet10組5,168 checks、adapter6組484 checks通過 |
| [獨立binder](binder-review/README.md) | 每語言9組958 checks；實際C call relocation與buffer借用通過 |
| [主host回歸](test-results.json) | 19 suites／38 runs，每語言182組91,387 checks、0失敗 |
| [RV32編譯](native-build-results.json) | RP4,816／5,008 bytes；三物件bundle15,528／16,708 bytes，8 exports、19 defined relocations、0undefined／writable allocated section |

四項舊verifier的純文字summary另以同一已編譯EXE取得；沒有執行原BIN。目的目錄只重跑根目錄verification-local.json所列範圍，不能與staging全部38runs混稱。

先編譯API stub得到RED，再實作；[packet RED](packet-red.json)、[OUT RED](unclaimed-copy-red.json)、[binder RED](binder-red.json)保存早期revision，不能拿早期hash核對現行source。[實際問題及修正](native-issues-and-fixes.json)保留縮排／隱式memcpy及OUT反例；未放寬warnings／undefined guard。主fixture漏ROM56、獨立fixture錯估boundary_address均修fixture並揭露，沒有配合錯誤oracle修改產品。

零undefined只代表三物件符號閉合，function-pointer providers仍需驗證。8CFA／87C4有靜態契約與既有host模型，尚未加入本輪freestanding鏈。原機ROM／BLE／startup／image／OTA仍未確認，見[原機缺口](native-target-status.md)與[目標進度](goal-progress.md)。

固定server V4.1.00非使用者V4.1.60 dump。沒有網路、上傳私有內容、原BIN執行／模擬、硬體連線或刷寫。R23–R26封存及固定輸入保持。
