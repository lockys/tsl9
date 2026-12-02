# R50：紀錄篩選及 BLE 佇列封包的 C／C++ 重建

原82C8已接到真實定義，其8CFA依賴也已重建。兩函式165指令／470B整合為21物件RV32執行層；C11／C++17編譯與原始指令／重定位核對通過。仍沒有可在原硬體啟動或BLE OTA燒錄的BIN。

[程式](../../experiments/tsl9-contract-model/src/target_bridge_frame.c)、[介面](../../experiments/tsl9-contract-model/src/target_bridge_frame.h)、[unit verifier](../../experiments/tsl9-contract-model/verify-target-bridge-frame-native.ps1)、[oracle](native-specs.json)、[父方staged核對](parent-staged-native-audit.json)。

## 固定來源與範圍

| 原範圍（右端不含） | 已確認角色 | 指令／bytes |
| --- | --- | --- |
| 82C8..8386 | 兩候選紀錄篩選及封包builder呼叫 | 69／190 |
| 8CFA..8E12 | 原佇列header／payload／checksum／事件tail | 96／280 |

原12AC0（12A68+88）的4B JAL→82C8已defined。8380 RET後仍有8382、8384迴圈block，不能以第一個RET截斷本體。8E10則是早期長度拒絕路徑的RET。全部165指令由fresh r2、原始raw與直接讀取canonical檔案一致證明。[canonical比較](canonical-comparison.json)。最初父方把不完整preview誤當canonical缺13筆及缺bytes，獨立檔案稽核已否定；[capture記錄](capture-notes.md)與[初始plan](historical-producer/plan-initial.md)、[初始錯誤比較](historical-producer/canonical-comparison-initial.json)保存歷史，不改canonical。native source始終根據完整fresh/raw，因此無code或mask放寬。

來源仍server V4.1.00；Runtime／BOOT／canonical完整hash未變，原機V4.1.60 dump仍缺。沒有讀opaque1A334或受限函式內容。

## 82C8已確認的契約

原RAM地址2000C790透過一個新UND引用，不配置實體記憶體。s2依序0、1，每候選base加4bytes；欄位存取至+5，因此不宣稱兩個獨立無重疊C struct。

依序檢查LHU(entry+2)!=FFFE、LBU(entry+5)==2、LBU(entry+4)!=0。s4在長度檢查前取最後active byte；input+2的L0>8時可不呼叫builder而仍回非零。第二候選不通過條件也不清除第一個已取的s4。回值是raw byte值，不是boolean或實際傳送成功。

input指標為P。LHU(P+0)的低8位寫stack+5；stack+4為(H>>8)|(LBU(P+11)<<4)的低8位。ROM4004C copy使用L0與P+3到stack+6。之後fresh LBU(P+2)=L1與fresh LHU(entry+2)，再呼叫8CFA(a0=handle,a1=192,a2=stack+4,a3=L1+2)。不得用L0取代L1、推斷ROM成功或補額外長度／handle guard。若copy與來源alias或改變相關資料，本體沒有再次<=8檢查；此為指令事實，並非已發生的實體行為或實體越界證明。

## 8CFA已確認的契約

unsigned a3>1039直接RET，保留原a0。否則保存handle、type、payload pointer、length。依GP158與GP162對應halfword、FFFE sentinel逐一選index0或1；兩次ROM4013C provider皆fresh載入，僅完整a0==1才選中，不能只測非零或截成byte。沒有選中時返回最後live a0，不合成錯誤碼。

佇列原base2000B18C重用既有__tsl9_ble_state。每index stride1062，packet指標=base+index*1062+6。寫入順序為SH0x7F55到packet+0、SB lengthLow到+4、SB lengthHigh到+3、SB type低8到+2。payload逐byte寫packet+5+i；checksum是(type+lengthLow+lengthHigh+payload bytes) modulo256，寫packet+5+length。

迴圈a1為32位遞增索引，branch比較另取low16；不能把索引本身改成uint16。雖正常gate長度<=1039，仍保存原算術寬度。最後先SH(length+6)到slot+2，再SH0到slot+4；fresh ROM40050 provider載入之後才LBU GP156+index*4的task byte，恢復SP後JR t1(a0=task,a1=1)。ROM效果、task／slot有效性、callee-saved ABI、同步／alias與實體BLE傳送均未驗證。

## 編譯與交付證據

兩語unit均1972B／SHA fbcb2bc44df15cdd63ecbd91f425103dabb477cba380679d35c3e453f64a573f，1public／2UND／5reloc。RET-only真RED各exit1／2body mismatch，GREEN原body／1direct JAL／2HI23-LO24 pairs通過。

21object platform C76032B／SHA72f6141ec85d38e105c879fabf2eed72f9d061744f1f00e54bb2e53679480670；C++76152B／SHA2ab34fdfb910cdfa8b80064d8db8fff4c0b198b7f2c62d462540a8b871905415。41public＋15hidden／55UND／615reloc、229physical／244FUNC名稱。舊227physical／242names與15aliases原body／metadata保存，20舊object rawSHA全相同、353B RO、82vector slots／62pointer reloc與IRQ／MEPC不變。

主440checks只計兩語unit各2與platform各218，不代表整BIN完成率。[staging](verification-staging.json)、[目的地](destination-verification.json)、[selector獨立複核](independent-bridge-selector/final-audit.json)、[framing獨立複核](independent-ble-framing/final-audit.json)。來源凍結見[unit](native-freeze-unit.json)／[platform](native-freeze-platform.json)。歷史producer279/202與actualproductcopy後284/205分別綁定，不重標舊收據。

## 未完成條件

55UND＝43layout/data＋3direct callee（14AF8、935C、19736）＋9callback-address refs。後兩callee與既定受限callback本體仍不在本輪範圍。符號閉合不是完整功能完成率。

[原機必要條件](native-target-status.md)仍包括V4.1.60 dump、MCU／PCB／ROM／RAM／GP／stack／IRQ／callback ABI、完整功能與final ET_EXEC／short-jump placement、image metadata／checksum／BOOT相容性，以及授權實體BLE OTA／啟動證據。完整替代或混合原下層仍未決；未擅自選擇。沒有target執行／模擬、網路或硬體動作。本輪是進展，goal保持active。前27輪封存保持完整。
