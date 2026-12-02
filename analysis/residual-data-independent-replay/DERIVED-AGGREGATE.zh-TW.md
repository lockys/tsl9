# 獨立衍生 CODE/DATA 彙總驗證

`derived-aggregate.py` 綁定先前隔離樹中指定的 CODE 新收據及 DATA 新執行摘要（以程式內 SHA-256 指定），不是任意可互換的收據。摘要再指定八個 DATA 新收據 hash 和共同 trial；各 receipt 指定各 artifact hash。CODE 全部 1501 個 artifact 與 DATA 128 個列出的 artifact 均重新雜湊；呼叫原 CODE replay 和八個原 DATA replay，結束後再次檢查收據及 artifact。這些是兩次既有的新鮮建置所組成的固定配對，不是本次重新編譯，亦非密碼學簽章或可信時間證明。此證明依賴隔離樹、原 verifier、compiler 和本地輸入仍可用；缺失或不符時失敗，不修補歷史 pins。

PowerShell：

```powershell
python analysis/residual-data-independent-replay/derived-aggregate.py --root "$env:TEMP/tsl9-residual-isolated-jmcwxtm0" --tool-dir "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python analysis/residual-data-independent-replay/test-derived-aggregate.py
```

本機驗證成功：CODE replay、8 個 DATA replay、1501/128 個 artifact；測試在獨立暫存檔模擬物件改動及缺失、receipt 改動及缺失、錯誤 trial，均拒絕。固定 receipt hash 亦拒絕不同 run 的 receipt。測試不修改實際證據。暫存隔離樹若被清理則證據不足，不能聲稱成功。

審核修正：原本只檢查 replay exit code，替換 verifier 為成功退出的空程式即可繞過 replay。現在固定九個入口 verifier 的內容雜湊、前後檢查，並驗證 CODE replay 的結果及 DATA replay 與固定摘要中的結果一致。新增測試複製隔離樹中兩個真實 DATA run artifact，混用物件和 receipt 均被拒絕；不修改原始證據。這些入口 hash 取自指定隔離樹，並非獨立簽章；被 import 的輔助程式、Python 執行環境及並行修改不因此全部受保護，不能視為對惡意控制整個隔離樹的完整證明。

## verifier 間接載入邊界（靜態調查）

九個入口列於 `derived-aggregate.py` 的 `VERIFIERS`。其普通 Python imports 為標準庫 `argparse`, `hashlib`, `json`, `os`, `pathlib`, `re`, `runpy`, `subprocess`, `sys`, `uuid`；已調查輔助檔另有 `collections`, `struct` 和動態 `__import__('re')`。名稱不保證實際解析來源：Python、標準庫、啟動環境、搜尋路徑與第三方／系統元件均不受本 pin 驗證。

入口用 `runpy.run_path` 動態載入同 repo 程式：CODE 的 `analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py`；DATA 共用 `experiments/tsl9-original-startup/build-v1.py`，及各 spec 的 `reader`、`curation_checker`、`standalone_verifier`、`audit`、`source_deriver`。固定的主要目標完整路徑與 hash 列在 `IMPORT_PINS`：ELF reader v3/v5、共用 build、六個 standalone build/verify、兩個 audit、compare-readers 和 CODE ELF parser；另外固定八個 DATA spec，避免直接改變這些入口的動態路徑。入口本身亦維持既有固定。前後檢查不符或檔案缺失即失敗，不自動重算 pin。

更深層可見動態載入包括 `experiments/tsl9-original-layout/build-v57.py`、`experiments/tsl9-central-event-callbacks/audit-v1.py`、`experiments/tsl9-secondary-message-dispatch/audit-v1.py`、`scripts/audit-sensitive-data.py`，以及 evidence 指定的 `parent_layout_builder` / `layout_builder`、其他由 spec 指定的 reader、audit 和 source deriver；其中部分只在特定分支執行。這些更深層路徑及其自身依賴**未完整展開或由本 aggregate 全數 pin**；原 verifier 內部的檢查不等於本層完整封閉。外部 subprocess、工具鏈及其子程序亦不在 Python import pin 範圍。

負測將真實隔離樹中所有固定檔複製到新暫存目錄，確認原副本通過，再改動或移除真實 `elf_reader-v5.py` 副本，確認拒絕；原證據不變。固定內容不具簽章，不能防止修改 aggregate 自身及其 pins、環境或未覆蓋依賴，也不能防止檢查與載入之間的競態或改完再還原。此為有限 mutation 偵測，不是對全部惡意更改的防護。

此為獨立衍生證明，**不是原 aggregate / residual gate 或原 seal 通過**；未測硬體、目標執行或 OTA，不證明可燒錄。未更新任何歷史 pin 或收據。
