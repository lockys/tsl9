# Create-only delivery helper 獨立只讀審查

PASS，沒有 blocking finding。本結論審查交付 helper／新 model verifier 的路徑與門檻，並親自讀取 D 的實際舊交付；**沒有呼叫交付 main、執行新 D model build 或寫入 D**。獨立 semantic model-review 仍 pending，helper 的 mandatory gate 沒有被這份審查取代。

審查的 `scripts/deliver-v4160-resident-contracts.py` SHA256 為 `892e2ab0cdab423fb4af55c77d38a547e39f905058f3eb6ba1d21252f9dfcde0`。它固定：

- PRIOR=`analysis/v4160-conditional-runtime-2026-10-21`，不是更早階段。
- MODEL=`experiments/tsl9-v4160-contract-model`、REPORT=`analysis/v4160-resident-contracts-2026-10-21`，兩個 D 目的資料夾目前均不存在，必須 create-only。
- model 只複製獨立 review 所 pin 的六份來源：兩個 src、test、verify.ps1、source-map.json、README；既有 native 工程與 README 沒有覆寫路徑。分析附件另存新 REPORT。
- preflight 核 destination containment、case-folded collision、不得已存在；metadata 用 exclusive `open('x')`，copy逐檔 SHA/readback。現有分析附件沒有與新產生的三個 metadata root filenames 相撞。

checker 實際載入 helper module，僅呼叫 `baseline()` 和 `verify_files()`，前後各核一次 native。原 D destination receipt SHA為 `1b2ee3faa3e71ad621444cbd2c8d4341c7145fc3749d34b5efb66faf4e7bc674`；它綁定的 D fresh receipt為 `7d4dc69ae9685df12d3556a28554b0c5086aafad1397697432da49117e7e6748`。

實際保持：614 allocated sections／7238 RELA／31 UND；26個native來源檔；C11/C++17 object同SHA `8fb03b3812de21f08e6f6bf47d3dd504e74c28a5db0f6a8dfb254aa185209cbe`，witness同SHA `b25ac75ca3e8b739f156cfa7a431dc68a7340a2f44bb82822e73374807a36f09`。這是原 native artifact 保留證據，不是新 host model 對原 BIN 的等價證明。

舊交付 guard map的3253項、delivered map的414項，依既有交付postimage覆蓋重疊的preimage後，再加入五個prior metadata守衛，得到3529個現行保護檔；全部actual D SHA相符。不是將舊、現兩版同一檔案錯當兩個同時必須存在的版本。

`verify.ps1` SHA `9f586e02a10803075491c65ea626e4d70012d07ec56b4edabd57aeb1c54e22e1` 通過 PowerShell parser，沒有把該檔當 verifier執行。其實際邊界是：

- 在D專案路徑找原ID2966 BIN，先驗76800B原檔SHA與六段原 bytes／294B source map，僅 `ReadAllBytes`。
- 以 MSVC `/TC /std:c11` 或 `/TP /std:c++17`、`/W4 /WX` 編譯可讀host model與合成test；每次用GUID建立新 model/build目錄，再執行新host EXE。
- 收據分別記錄原BIN、host executable、compiler、六來源的 hashes；readiness flags明確false。沒有將BIN轉成host可執行入口、執行RV32或操作實體硬體的步驟。

本輪只讀兩份**當前六來源hash完全相符**的W host receipts，C11/C++17各4組60774checks、synthetic_backend_only=true，並核實其host EXE／compiler hash。舊的兩份source pins不再相符的收據已列歷史，不作當前證據。本審查沒有重跑host EXE。helper將在新D目的地要求兩語言各一份fresh、同六來源、精確60774 checks的收據；同時核false readiness flags，最後再比對全部舊guard與native baseline保持一致。

helper在任何D copy之前先呼叫`model_review()`；它要求獨立review passed、無blocking、final-audit sealed、每個member hash/bytes、精確六來源、兩mode實際收據與EXE hash。當這份review仍pending，main不能越過該gate。這份delivery/path審查的PASS不是對semantic review放行，也不聲稱新D交付已完成。

`review.json.reviewed_document_hashes` 固定本輪master README／NEXT-WORK及model README。分析附件可能保留W絕對路徑；D model verifier獨立找D原BIN作data，並不保證每個歷史分析腳本搬移後可直接執行。未來附件仍須經helper create-only/path/hash preflight；為避免遞迴自我雜湊，archive預檢盤點排除本delivery-review自身輸出，未冒稱完整最終附件數。

重播此只讀審查（只寫本scope review.json）：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-resident-contracts-2026-10-21/delivery-review/review-delivery.py
```

沒有交付 main、D write、原韌體執行／模擬、網路或硬體操作。host synthetic checks、EXE hash不證原BIN語意完全等價、physical Flash持久化、resident ABI或OTA。完成seal與一次readonly readback後停止寫入。
