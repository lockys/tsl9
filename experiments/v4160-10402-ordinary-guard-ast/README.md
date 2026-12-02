# 10402 ordinary guard AST — 局部、未完成、未批准

此實驗以本地固定 SHA-256 的五份正式 source bytes 建立記憶體 AST，沒有 import/exec/runpy/subprocess 執行它們；沒有讀 firmware、操作硬體、改正式檔或舊 run。pin 是本地漂移檢查，不是外部認證。開始與結束讀兩次，非原子快照，依賴無並行改動。`probe.py` 永遠輸出 `passed: false`、`model_complete: false` 並 exit 1；定位成功不是批准。

資料模型保存完整逐項 AST 結構及源位置，與明列的完整 statement 模板作結構相等（包括 comparison、布林組合、參數、訊息及 if body），並核實 selected statement 的指定直接父節點路徑和基準相對次序。unit hash 位於 metadata 的 native-unit loop；兩個 deriver assert 分別在 frontier 讀取及 ops 後續使用之前；provider hash 位於 proof 的 mode/provider 雙層 loop 中、provider audit 之前。loop header 包括完整 target、iterable 和空 else；replacement target 必須是 `old, new`。這些結構檢查不是一般控制流或可達性證明。它不是 Python 解譯器，也沒有泛化執行 source 表達式。重要位置：curated `metadata` 的 inventory、path/hash、正規化、replacement loop 與 exact bytes；manifest generator 的 runpy 綁定、metadata 呼叫和 inventory count；native build 的 spec SHA loop、deriver subprocess、exit、decode 和 source/region/control comparisons；deriver 的 frontier 與 operation asserts；歷史 verifier 的局部 provider SHA comparison。`-O` 會移除兩個 assert，不移除 `need` 呼叫；不因此放寬任何 guard。

**範圍限制：**只確認列出的模式和部份 nesting/order；其它 AST 節點、變數綁定及 reachability 均 unresolved。尤其未建立完整 pre/post proposal vs baseline keep-original-guard model，未分析 source-build-support/aggregate、全部 inventory、witness、build/link 或 runtime；不能由此聲稱改動可接受。source 腳本可能有更多 guard，對未處理節點一律不作推論。輸出也不聲稱已檢查新的 witness。

重播（probe 的 exit 1 是預期）：

```sh
python -B experiments/v4160-10402-ordinary-guard-ast/probe.py
python -O -B experiments/v4160-10402-ordinary-guard-ast/probe.py
python -B experiments/v4160-10402-ordinary-guard-ast/test_probe.py
python -O -B experiments/v4160-10402-ordinary-guard-ast/test_probe.py
```

測試在真實 pinned source bytes 的記憶體副本作局部 mutation，直接進入內層 AST 抽取、繞過外層 pin，驗證完整精確錯因：唯一 replacement 的比較反轉、inventory 的 or 改 and、刪除 exact adaptation check、generated inventory 的 and 改 or。另測四個 guard 及其 loop 祖先被 `if False` 包裹、guard 或 loop 移到基準使用點後、replacement target 交換，逐一核對完整錯因。正常及 `-O` 都測相同情況和兩種 CLI 模式；測試本身 exit 0。此 mutation 檢查不代表已涵蓋所有可能的變化或證明 proposal 不降低 guard。
