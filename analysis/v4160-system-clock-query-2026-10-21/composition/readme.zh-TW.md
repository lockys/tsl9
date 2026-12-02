# RC → RI → ML → SF host 合成

本獨立 harness 實際連結既有 reset contract、候選 resident entry、reset-entry bridge、runtime-loop 與新 system-clock-query 實作。全部原始／候選 BIN 都只是輸入資料，不執行或仿真目標指令。各模型共用一個合成 RAM／known-mask 與 CSR bank。Initializer 與 register effects 來自真正模型；中間9A42、loop task 等 whole callees 仍是明示合成 providers。

嚴格候選主段在6EAA4停止；加上保存的136-byte尾段後在6EB2C停止，兩者都不能到 ML／SF。只有另外明示的 unknown-word provider 能在不改 carrier 的前提下接條件式 MRET9008。原 RAM-helper BIND 仍比對18+30個實際 bytes；錯誤／unknown MRET target 或已改變的 helper code 保持拒絕。

ML9254／925C 呼叫真正 `sf_ml_init_call` bridge，傳遞表示出的 live registers 與明確 returned-to knowledge。測試涵蓋 fresh clock／MMIO／table／global reads、軟體 quotient byte／halfword stores、opaque9A42 改變 GP／SP／A0／clock 與 saved-RA alias、合成環境在 SF requests 間改 GP 或 clock、unknown conditions、錯誤／unknown return routes 與 HALT／TRANSFER／budget 前綴。SF 與 ML limit 各自保留，不能把 limit 當 main 成功結束。

MMIO snapshots 是明示合成值，不是實際 oscillator／PLL 量測。Table bytes 讀自原 Runtime128-byte initializer 填入的同一 RAM，沒有以 SDK 表取代。中間9A42 provider 可改後續 GP／global，因此不能將 query 結果快取為1973C輸入。Byte／halfword 窄寫入必須保留相鄰記憶體。

Windows C11、C++17 實跑各通過 18 組、652,914 項 assertions。三類編譯負例分別將 SF bridge 換為 status stub、無視 fresh read 而沿用早期 clock，或將 halfword write 擴成 word。六個語言／案例組合都先編譯成功，再以指定行為 assertion 失敗退出。編譯失敗、較早工具配置失敗均不計為負例成功。`review.json` 綁定未變的 14 個來源 pins、實際 executable hashes、拒絕原因，以及最後來源核對 SF receipts（每語言 7 組／1,414 項）。

目前 user entry 為可攜 Python／sh，重用 `scripts/portable_verify.py` 的 compiler／environment discovery 與 execution，不安裝工具、不序列化 environment values、不啟動 PowerShell。Windows 使用既有 MSVC `/W4 /WX`；Unix 使用既有 CC／CXX compiler。僅對真正記錄的實跑平台作驗證主張。

```sh
./verify.sh
./verify.sh --cpp
./verify.sh --countercase cached-clock
python -B check-composition.py --check
```

Windows 可執行 `python -B build-host.py` 與 `python -B build-host.py --cpp`；`--countercase` 另支援 `stub-SF`、`word-not-half`。唯讀 checker 不啟動 executable；封存後若產新 builds，須另立 revision／member seal。

兩個早期 CMake compiler-identification 嘗試與一個共用環境 probe 失敗均保留為 failed attempts，不是目前 PASS 證據。`CMakeLists.txt` 只是其封存配置；正式 build 改採 portable direct compiler backend。歷史失敗不會弱化目前 gate，亦不代表任何模型結果。

本 scope 是選定 reference 的合成 host composition，不證明實際 resident 身分、實體 MCU／crystal、IRQ／C ABI、硬體容量、指令一致性、Flash／BLE／OTA 就緒，亦非真正 native ROM provider。沒有網路、硬體、真 UID 或新 BIN；本 producer 不修改 parent code、native ROOT／D 或先前封存 scopes。
