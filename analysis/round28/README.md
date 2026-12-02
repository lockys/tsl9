# R28：原生BLE queue、consumer與免打擾整合

[ble_transport.c](../../experiments/tsl9-contract-model/src/ble_transport.c)與[runtime_ble.c](../../experiments/tsl9-contract-model/src/runtime_ble.c)已加入原生C/C++鏈。目標仍是原硬體可接受的藍牙OTA BIN；**本輪只有來源、主機證據與RV32 ET_REL部分連結，沒有可燒錄BIN**。完成後的實際交付另存analysis/round28-delivery.json。

## 指令對應

[builder契約](independent-builder/contract.md)核對8CFA完整96條指令；[consumer契約](independent-consumer/README.md)核對87C4完整217條。fresh r2、canonical與固定BIN一致，不以舊host模型充當原碼oracle。

8CFA保留raw32 handle／length、1039上限、slot0優先、FFFE拒絕及query full32==1。入口view descriptor快照，bytes逐byte live讀；header先寫，forward alias不換snapshot／memmove。checksum及metadata完成後才live讀task、tail post；rawhandle／最後query／tailpost scalar各按實際返回路徑保留，沒有統一捏0。

87C4保留8000→8→task selection→1→2→4優先與raw32 XOR remainder；duplicate task選slot0，consumer不加FFFE拒絕。event1先讀total/cursor再query，signed16 remaining與MTU-3低16回繞原樣保留。event2先store allocation pointer及known，再判空；配置後fresh cursor/chunk、query後fresh attribute、submit後fresh cursor/chunk、free後fresh retry。配置失敗不free；submit成功不加入原碼沒有的free；retry可回繞255。

## 實際驗證

[主host收據](test-results.json)：5 suites／10 runs，C11／C++17各36組12,621 checks、0失敗。包含新BT／RTB及既有RP／DR／DA actions；歷史R27的19 suites沒有全部重跑。[native收據](native-build-results.json)：BT C／C++各4,932／5,180 bytes，3 exports、0relocations；DA＋RP＋DR＋BT＋RTB各21,260／22,920 bytes、15 exports、39defined relocations、0undefined／writable allocated section。

主RTB test從DA event4進A0 builder，實際存queue，再分5次submit共82 bytes並比對；提交給自製本機provider，**不是over-air／App收到／硬體測試**。也驗證pending queue可被下一個reply覆寫，沒有擅加busy gate。

[獨立builder](independent-builder/final-review.md)與[consumer／RTB審查](independent-consumer/verification.md)各有合約、單獨fixture、C/C++與native收據；不要把它們與主suite數字合併當原始BIN覆蓋率。兩種原生source皆只依賴整數型別與明示effects，無tf_model、heap或實體IO。[API與所有權](callback-binding.md)區分本體已移植及ROM／callback未驗證。

[BT RED](transport-red.json)與[RTB RED](runtime-ble-red.json)是可編譯stub的真實失敗測試，hash屬早期revision。[fixture修正](issues-and-fixes.json)保留compiler／oracle錯誤，未把編譯失敗稱為RED，也未改產品配合錯誤oracle。

## 限制

新RTB直接C呼叫BT；舊ram_bridge.c候選host builder仍保留作歷史模型，尚未改接BT。舊模型在query後重新讀staging scalar的差異不代表新BT行為；不能將舊parent suite等同本輪RTB證據。新BT以原指令與獨立反例驗證。

ROM table calls是明示backend，不是ROM ABI已知。callback table19A78只是邏輯身份，尚未繫結新linked回呼。精確MCU／PCB／ROM、startup／IRQ／linker、BLE／radio／Flash／CAN runtime及OTA接受尚未證明，見[原機缺口](native-target-status.md)與[目標進度](goal-progress.md)。server V4.1.00不是使用者V4.1.60 dump。

無網路、私有資料上傳、原BIN執行／模擬、實體BLE/CAN/Flash或刷寫；R23–R27舊封存與固定輸入保留。
