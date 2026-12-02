# 完整目標與剩餘25個靜態義務

本輪有實際消費證據的35個條件 callable與必要8個直接入口已加入原生C/C++重建。完整目標仍是證明必要功能與原機執行層相容，產出可由原藍牙OTA寫入原硬體的BIN；目前沒有達成，不以靜態綠燈取代硬體驗收。

1. 剩餘25 UND＝原角色分類ROM1＋24個未閉合取址用途。24分成5個直接資料讀取但extent未證、3個可變資料指標但生命週期未證、16個未知參數／欄位。下一步逐一由 actual consumer追 guard／資料layout／寫入生命週期／resident介面；1979A等值傳給400A4不足以證明函式或完整record ABI，不能憑似code bytes捕成函式。
2. 1A4F4讀域274B必須維持首次counter可為任意u8，不能因讀後AND15縮成34B；保留舊45B與新增229B分開的storage，七段原位址聯集不是OBJECT274或原C同一物件證明。opaque writer／IRQ／alias及任意動態入口仍需條件與證據。
3. 1A430／1A454／1A478的setter分列17／17／53。BF86 limit／BF88 pointer／BF84 counter生命週期及IRQ ordering未閉合，不據常數猜34／106B extent。1AAE8首次index／alias與缺少的744B仍保留，不補零、不借版本。
4. 原1AB58 end-anchor仍是NOTYPE0、零storage；模型不替byte0配置section，LOAD/filepadding可能覆蓋該間隙，不能宣稱原byte不存在或實體unmapped。新回呼已知入邊須每輪重掃，不能沿凍結engine的舊549範圍誇大證明。
5. 原稱ROM的角色不等於已證實實體mask-ROM或特定硬體SKU。實體MCU／PCB、BOOT／resident code／ABI、啟動／IRQ／Flash／RAM／stack、必要功能完整性及原BLE OTA封裝／接受條件仍逐項待證。使用者目前不能讀晶片印字，不再重複索取或猜定案。

保持strict final-link fatal與所有readiness=false；35個條件callable不是任意回呼域或所有動態功能已閉合。維持離線靜態解析／編譯／link，不執行或模擬RV32、不連硬體、不刷寫、不呼叫第三方服務、不自動上傳後續重建更新。
