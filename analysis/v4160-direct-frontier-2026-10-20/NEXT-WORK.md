# 下一步與未閉合條件

1. 由本輪actual merged ELF的真引用追9AE4與F666，補必要CFG本體及真依賴。其餘62個materialized-only需追實際consumer，不因存RAM、指標間距或函式外觀猜物件extent／C ABI。符號總數不是功能完成率。
2. 1AB58僅證read+1..7；byte0未證，現generic缺明示disjoint read片段／address-anchor契約。不能配置8B、用ABS或code view假閉合。它恰為舊1AB50 carrier的數值one-past，只是算術，不證原同一物件。
3. 1AAE8首次索引、alias／ROM writers、完整extent與缺744B保持未知。新增1AB04六項有限表不解除這些義務。三個copy來源窗的D>=32／no32wrap條件與實體RAM／SP驗收須分開追查。
4. 追8E86 ROM40058及F498 incoming a5等runtime pointer來源，連同既有ROM／IRQ義務；不能以公開SDK候選代替使用者模組的resident ROM或ABI。原六項固定布局契約仍保留。
5. 對照現有BOOT／多版本與更新器靜態證據，逐項證明MCU／PCB、BOOT／ROM、Flash／RAM／stack／IRQ及原藍牙OTA封裝／接受條件。使用者目前無法讀晶片印字，不重複要求、不猜硬體定案。

嚴格連結保持fatal，未驗證的硬體與OTA gates均false。完整目標仍是可由原藍牙OTA寫入原硬體的BIN，尚未達成；本輪不刷寫、不執行或模擬RV32、不連硬體或第三方服務。
