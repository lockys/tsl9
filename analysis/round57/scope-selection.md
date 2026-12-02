# R57 記憶體與provider witness

前一回合為progress：R56四函式已交付，已重新核對315members/224inputs、83分析檔與交付收據4e7b1a5f…。

本輪依R56 readiness優先順序，先釐清GP、data/BSS linker、ROM/RAM provider，維持最終原硬體可由原BLE OTA寫入的C/C++ BIN目標。來源為固定server V4.1.00，未取得原機V4.1.60 dump。

沿用現有runtime_memory_layout.c/.h：新增純離線structured witness檢查，分開address-only、direct read/write、pointer-load與明確synthetic span；檢查GP位址一致性、32bit wrap及Runtime/BOOT reset的data/BSS/outside/window分類。status只代表metadata有效性，不證物件allocation、payload、ROM指標值、物理RAM、ABI或BIN/OTA。pointer provider缺證要保留，禁止autobinding或dummy。

以已重建native來源、既有ELF與R51 reset metadata建立ledger，不讀新的original body/data/opaque內容。C91C raw ROM a2=52不是已證52B寫入範圍；只能保留operand與數值endpoint，不能當存取width。RAM0/4與GP384消費鏈和writer bounded-negative分開；RAM8若無命中只列negative control。

先寫測試並實際RED，再補最小C/C++實作、GREEN；fixture含來源hash與證據行，不把最小觀察window當storage extent。只執行本機host metadata utility，不執行/模擬任何原或重建韌體。26個native component來源不改，改以read-only hash/body保存證明，不重跑無關native producer。

交付到固定re-tsl9並保留八份備份與歷史封存；完成後仍須核對所有主目標缺口，沒有完整linker/initialized payload/provider/hardware/IRQ/BOOT與實體OTA證據時，不產生或宣稱可燒錄BIN。
