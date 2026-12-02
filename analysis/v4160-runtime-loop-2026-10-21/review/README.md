# Runtime loop independent review / Runtime loop 獨立審查

PASS for the current source-specific host C/C++ contract. No remaining blocking finding. This review covers the original ID2966 main9008, init9250, loop8180 and dispatcher901A: 220 source bytes / 80 instructions. It does not establish the installed resident, external ABI, physical scheduling or successful firmware execution.

目前原始碼特定的 host C／C++ 契約審查通過，沒有待處理阻擋問題。範圍為原 ID2966 的 main9008、init9250、loop8180、dispatcher901A，共 220B／80 指令；不證實原機 resident、外部 ABI、實體排程或韌體執行成功。

## Evidence / 證據

Final parent C11 and C++17 receipts each contain 6 groups / 1,431 checks. The independent harness compiled with MSVC `/W4 /WX` in both languages; each passed 7 groups / 293 checks. Three separately mutated model sources compiled in both languages and all six executions were rejected by the same independent behavioral assertions. Raw source replay also rejected 45 operand mutations. `review.json` pins the exact current seven model files, eight inputs, receipts, compiler and actual x64 PE artifacts.

父模型最終 C11／C++17 收據各為 6 組／1,431 checks。獨立 harness 以 MSVC `/W4 /WX` 分別編譯兩語言，各通過 7 組／293 checks。三種模型原碼突變在兩語言均成功編譯，六次執行皆由同一獨立行為斷言拒絕；原始來源重播另拒絕 45 個 operand 突變。`review.json` 固定目前七份模型檔、八項輸入、收據、編譯器及實際 x64 PE 的雜湊。

## Corrected findings / 已修正問題

1. The non-tail link RA must already exist at the selected callee/provider observation boundary, including unknown target, missing provider and exhausted budget. The current source updates RA before snapshot/admission. Tail928C does not form a new link. Own cases check RA9258 and mode0 clears before the partial-target stop at9058 with RA905A.
2. Equal partial value sets cannot prove return-route identity. A compatible incomplete return now halts `UNKNOWN_CONTROL` at928C. Fully known equality continues; a definitely differing known bit gives `OTHER_RETURN` / `TRANSFER`, even if other bits are unknown. The independent regression uses a freshly reloaded partial savedRA echoed by the tail provider.

1. 非 tail 呼叫在選定的 callee／provider 觀測邊界前已形成 RA，即使 target 未知、provider 缺少或 budget 用盡亦然。目前程式先更新 RA，再建立快照及檢查 admission；tail928C 不新增 link。獨立案例核對 RA9258，以及 mode0 清除完成後在9058停下仍保留 RA905A。
2. 相同的 partial 值集合不能證明返回路徑相等。目前相容但資訊不完整的返回在928C以 `UNKNOWN_CONTROL` 停止；完整已知相等才繼續；任一已知 bit 確定不同則為 `OTHER_RETURN`／`TRANSFER`，即使其他 bit 未知。獨立回歸以 freshly reloaded partial savedRA 與 tail provider 的同值回覆驗證。

## Preserved semantics / 保留語義

The initialization call order, live callee-clobbered registers, fresh savedRA/SP reads, permanent loop backedge and explicit suffix entry remain separate. The dispatcher samples pointer, mode and argument in source order, optionally clears before callback, and uses live callback-clobbered S0/S1/SP for its result and epilogue. Budget, HALT and TRANSFER retain the completed prefix; no automatic suffix or cleanup follows the permanent loop. The resident handoff bridge admits only its explicit profile/boundary and a fully known9008 target.

初始化呼叫順序、callee 可修改的 live registers、fresh savedRA／SP 讀取、永久 loop backedge 與顯式 suffix 入口均分開保留。dispatcher 依原順序讀 pointer、mode、argument，必要時先清除再呼叫 callback，並以 callback 後的 live S0／S1／SP 計算結果及恢復。budget、HALT、TRANSFER 保留已完成前綴，不會替永久迴圈自動執行 suffix 或清理。resident handoff bridge 僅接受明示 profile／boundary 與完整已知的9008。

## Replay / 重播

From the workspace root / 於工作區根目錄：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-runtime-loop-2026-10-21/review/audit.py --check
```

This command reads current files, x64 artifacts and sealed evidence, then replays the static source checker. It never executes the original firmware. `run-own.ps1` (`-Cpp` for C++) creates a fresh synthetic host test build if explicitly rerun. The existing `final-mutants/` matrix is current; earlier `build/` receipts and `mutants/` are retained historical runs and are not represented as current corrected-source results.

此命令讀取目前檔案、x64 產物及封存證據，再執行靜態來源 checker，不執行原韌體。若明確重跑，`run-own.ps1`（C++ 加 `-Cpp`）會新增一次 synthetic host 測試 build。`final-mutants/` 為目前反例矩陣；較早 `build/` 收據及 `mutants/` 僅保留歷史，不冒充修正後結果。

Whole-callee behavior and memory/RET preservation are explicit provider premises. Numeric addresses never become host pointers. No original ISA execution/emulation, target binary, network, hardware, flash or OTA result was produced. Production sources, ROOT native artifacts, D and prior sealed scopes were not changed by this review.

whole-callee 行為及 memory／RET 不改 registers 都是明示 provider 前提；數值位址不轉成 host pointer。本審查沒有執行／模擬原 ISA、產生目標 binary、連網或驗證硬體／燒錄／OTA。審查未修改父來源、ROOT native 產物、D 或先前封存範圍。
