# 18ef2 host-only scripted harness

本目錄以相鄰 `v4160-18ef2-candidate/candidate.c` 為輸入；C harness 與 candidate **尚未編譯或執行**。僅有 Python 靜態檢查的結果可聲稱。這是以 callback 和 32-bit 數值位址模擬的 host 假設，不接觸目標、模擬目標、網路、硬體或 settings；不證明 ABI、target 行為、編譯器 codegen 或硬體語義。

`fixtures.h` 是獨立固定的完整 bus trace：read 的值由腳本提供；每個 callback 依序精確比較種類、位址及 write 值，並在返回後比較回傳值與 trace 長度。它不是讀取真實記憶體的模型。四個案例：正常 64 word 複製；來源位址跨 32-bit wrap；目的地比來源高一個 word 的重疊（後續讀取反映前次寫入）；狀態位多次變化以檢查各輪 polling 重讀，包括複製期間和最後一次等待。控制暫存器讀值也是固定假設，非硬體模擬。poll 的三次 control RMW 分別使用 `0x13579bdf | 0x00010000 = 0x13579bdf`（目標位已設置）、`0x2448ace0 | 0x00200000 = 0x2468ace0`、`0xa5b3c4d6 & 0xfffeffff = 0xa5b2c4d6`；讀值之間其他位也變化，因此不能以先前寫值代替 fresh read。

每次 callback 都有固定事件預算，超出、次序不符、值不符即失敗退出；測試不使用 setjmp。這可避免持續呼叫 callback 的 polling 無窮等待，但不能中斷不再呼叫 callback 的無窮迴圈或其他掛起；未來執行時應使用外部程序逾時。這些完成的有限 trace 不測試或證明 nonreturn。

Python 檢查 candidate、fixture 和 harness.c 的 SHA-256；harness 的 pin 僅固定檔案身分，不證明行為。解析器完整消耗限定格式，核對四筆登記的名稱、參數、陣列及長度表示式，並獨立核對各 trace 與固定事件數量。更新輸入時必須人工審核再更新 pin。記憶體中的事件篡改（含 poll 三次 control read 和 write 各自變值）、刪除、重排、登記缺失、雜訊等負例直接測試解析器，不經 hash；臨時目錄測試 candidate 和 fixture 缺檔。這些負例不測試 C harness，也不檢查其執行正確性。使用 unittest（含最佳化模式，避免依賴 assert）：

```sh
python experiments/v4160-18ef2-c-harness/test_fixtures.py
python -O experiments/v4160-18ef2-c-harness/test_fixtures.py
```

未來若獲授權於一般 host 執行，可用支援 C99、`uint32_t` 的標準 C 編譯器編譯 `harness.c`，再以外部 timeout 執行產物；例如從此目錄 `cc -std=c99 -Wall -Wextra -Werror -pedantic harness.c -o harness`。此為未驗證的操作指引，不是已編譯或執行的聲明。
