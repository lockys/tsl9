# R26 提示與回報核心原生化

已將 9432／93EE／9388／93CC 提示資料鏈，以及 13B5C／133FA／81B0／13156 回報控制鏈加入同一份 [C 來源](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/dnd_actions.c)。共用模組由24增至32個辨識入口，DND core直接在模組內執行9432與13B5C。必要本地呼叫13160仍為明示provider，沒有原生化整個報文傳輸鏈。

**已有可編譯 C11／C++17 來源與 RV32 ET_REL 物件，尚無可藍牙燒錄的完整 BIN。** 固定證據是server V4.1.00 Runtime SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；不是使用者V4.1.60裝置dump。

## 原指令與實作證據

- [提示契約](independent-feedback/contract.md)與[逐byte／指令核對](independent-feedback/feedback-evidence.json)：fresh r2的118條指令與canonical及原BIN一致。raw32 unsigned >19決定分支；small每筆3個halfword且只寫一個終止halfword；large配置12B、僅寫8B，不補寫未初始化尾端。
- [回報契約](independent-report/contract.md)與[321條靜態指令](independent-report/evidence.json)：先完整執行133FA的寫入／排程，再重讀兩個stride4的slot。producer不讀auth；clock是RV32低32乘10後右移4，raw bit31不影響結果。unsigned delta<=34排程35，delta35直呼13160前先寫timestamp。
- DA_EFFECTS_API_VERSION=2：RAM read/write、ROM/native args、MMIO value及schedule return都保留value/known。部分已知配置指標先寫入SRAM，再在實際需要時停止；未知值不被改成已知。MMIO僅發出16bit請求，不操作硬體。
- [host adapter](C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/general_helpers.c)移除重複mode0、pending、clock及pattern helper本體；TA沿用原receive primitive provider時只轉換ALLOC／FREE／MMIO請求，不再次執行CR pulse算法。獨立[adapter審查](independent-report/adapter-review.md)驗證這個邊界。CR其他接收路徑仍保留其既有模型，沒有宣稱全專案已去除所有對應實作。

## 驗證

主代理在staging以C11／C++17各執行16項host suite：150組／24,363項、0失敗。新standalone effects為8組／1,240項；原freestanding9／472、core19／612、actions14／10,958及12項相關回歸均通過。[實測收據](test-results.json)保留每次結果與來源／產物身份；歷史全套未全部重跑。

新測試先對R25編譯執行，8組／1,029項中927項失敗，記於[RED](effects-red.json)。[整合修正](integration-red-and-fix.json)記錄未使用static helper造成的C++ /WX失敗，以及MMIO unknown mask測試契約更新；沒有關閉warning或編造已知bits。

兩份獨立審查：feedback C/C++各5組／861項；report各7組／156項；另GH／TA adapter各6組／62項，均0失敗。[feedback](independent-feedback/final-review.md)、[report](independent-report/final-review.md)、[adapter](independent-report/adapter-review.md)的收據與source guards可讀回核對。

[RV32收據](native-build-results.json)：C物件10,280B，C++物件11,100B；ELF32 little endian RISC-V ET_REL、entry0，4個C ABI exports，無undefined symbol／writable allocated section，1個type19重定位指向已定義da_run_pair。另一位reviewer以獨立ELF parser核對。這不證明ROM ABI、啟動、連結映像或原機接受。

```powershell
pwsh -NoProfile -File .\verify-integrity.ps1
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-effects
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-effects -Cpp
pwsh -NoProfile -File .\verify.ps1 -Suite dnd-native -Cpp
```

以上命令於re-tsl9根目錄執行。目的目錄重跑範圍見 [verification-local.json](C:/Users/locky/Documents/projects/re-tsl9/verification-local.json)；交付後讀回身份另存於 analysis/round26-delivery.json。此報告先於交付封存，交付收據為實際完成狀態的依據。

## 還缺哪些條件

[原機相容性狀態](native-target-status.md)與[callback綁定契約](callback-bindings.json)列出未通過項目。13160有221條指令、28次direct call到24個unique target；其stack/native buffer、ROM72／76／96、8CFA後續BLE與其他helper尚需原生化及驗證。原VA目前仍是邏輯身份，不能直接作為新linked函式指標交給實體ROM。

精確MCU／PCB／resident ROM、startup／linker／IRQ／BSP、完整BLE／radio／Flash／CAN／watchdog執行鏈、更新接受與恢復規則仍未完成。使用者板身份與映像策略尚未回覆，不猜型號或配置。全程無網路、未執行／模擬原BIN、未連BLE／CAN或刷寫；整體目標保持active。
