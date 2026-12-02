# Candidate source encoding 掃描進度（未完成）

## Native 閉包補充（部分覆蓋）

`python scripts/scan-native-dependencies.py --tool-dir <NDK>/toolchains/llvm/prebuilt/windows-x86_64/bin` 依 `verify-source-aggregate.py --compact-map` 的 125 個 code、13 個 data、window 和 opaque，對 C/C++ 共 280 個工作使用 manifest 對應 profile 執行 clang `-M`；實測 NDK 27.1 得到 158 個 native 依賴檔，輸出 SHA-256 與原有詞法候選。這是前處理依賴而非完整建置或語意證明；不含 reference、直接編譯的 OTA fragments、TX、系統標頭、生成物、連結及 postpass。不是全部 native 建置路徑。依賴在 native、clang resource 或 NDK sysroot 以外會拒絕，缺失 include 會失敗；測試 `python -m unittest discover -s tests -p test_native_dependencies.py` 在暫存目錄驗證巢狀 include、缺失檔及 reference 排除。

實際 builder 的 native profile 是 `riscv32-unknown-elf` freestanding，未注入 sysroot；故這裡同樣不強加 Android sysroot。實測強加 NDK sysroot 會令 C++ 的 libc++ `stdint.h` 報 No thread API，不是 builder 的編譯條件。NDK sysroot 路徑由 clang prebuilt 的 `bin` 上層推導，僅作依賴邊界；reference 的一般 C library 需求不能套用這些 native flags，也未在此報告中編譯或涵蓋。舊的 manifest 詞法盤點仍是另一個更寬但非依賴閉包的報告，不應混同。

更新：掃描另依 `build-v4160-source-candidate.py` 的 `compile_*` 呼叫及 `source-ota-epilogue.py` 對應函式中的編譯輸入，盤點 85 個直接以 C/C++ 編譯的 `.inc`；它們並非單純依副檔名 glob，也不一定是 `#include`。`scripts/candidate-fragment-snapshot.json` 固定這兩個腳本與片段的 SHA-256；腳本變更須人工審查並更新快照。輸出區分 `builder-fragment`，仍只提供詞法 asm/directive 候選，不證明全部指令或語意。測試在臨時目錄檢查片段缺失、內容竄改與清單遺漏。此快照不是可信簽章，不能防止同時竄改快照。

**仍未補齊一般 transitive include：** manifest 原始檔可能含條件式或其他編譯路徑的 include；本次未以編譯器依賴檔完整追蹤它們。不能將本次視為所有實際建置依賴的覆蓋。未操作硬體。

執行 `python scripts/scan-candidate-source-encodings.py`，讀取並逐一核驗 `src/source-build-manifest.json` 列出的 173 檔案雜湊，輸出各檔行號與詞法候選。這不是 compiler parser、preprocessor 或 section-to-line mapping：數量不是機器碼數量，source 有條件分支、宏、未選入 section 和一般字串。分類僅是 array initializer、inline asm／PORT、帶引號 directive、未引號 directive；其中任何一類都無法自動判定資料或指令的語意。掃描結果目前為 95 個 array、15,850 個 asm／PORT 及 15 個 quoted directive 候選。

合成註解負向測試、實際 `remaining_record_dispatch.c:25` 指令與 array 負向分類，以及 `opaque_allowed_gaps.c:9` 的 array 正向案例：`python -m unittest discover -s tests -p test_candidate_source_encodings.py`。

**尚未達成全部 build inputs 的盤點。** 此工具仍沒有追蹤一般 manifest 外的 transitive includes、生成來源、build/postpass 腳本與 JSON reference carrier；也沒有將命中連到 section ownership 或證明實際產生 bytes，quoted directive 可是普通字串，array regex 亦只涵蓋有限型別語法。已有 `analysis/explicit-carrier-provenance.md` 確認 `src/native/tx_candidate/full-image-payload.json` 第一段為比對基準、第二段四 bytes 實際輸出；不能因本掃描缺席就視為不存在。接續工作須完整枚舉實際建置依賴及 TX composite，逐行核對、關聯已驗證的 object sections，加入真實負向測試。

候選調查點是 `src/native/receive/remaining_record_dispatch.c:25` 的 `[0xb584,0xb594)`：其 section ownership 已確認，只有 16 bytes、無 relocation，範圍相對小；但 `auipc` 與原始 PC 相依，無證據可安全改寫，也不能因小就認定最可行。需先建立替代的位址與 ABI 證據並驗證 C/C++ 輸出，不應宣稱已重建。本次未操作硬體。
