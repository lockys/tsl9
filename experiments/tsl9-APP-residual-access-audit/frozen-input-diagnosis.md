# 凍結輸入不符：只讀診斷

## 結論

在專案根目錄執行 `python experiments/tsl9-APP-residual-access-audit/verify-v1.py --tool-dir .`，連續兩次均以 exit code 1 結束：

```json
{"passed": false, "error_type": "ValueError", "reason": "Every frozen source/native/layout input retained"}
```

第一道檢查對 `inputs-v1.json` 的 `reference_inputs` 逐一計算 SHA-256，但 `all(...)` 短路且錯誤訊息沒有路徑。逐項檢查全部 12 個指定輸入後，唯一不符的是：

| 路徑 | 凍結期望 SHA-256 | 目前工作目錄 SHA-256 |
| --- | --- | --- |
| `src/source-manifest.json` | `9a236345dc8618eac74f3d0ed884294d71e1b37b6dead078dafe1bc447d30689` | `30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479` |

另外 11 個指定輸入都存在且 hash 相符。這只是第一道檢查的結果，不代表後續所有依賴或完整查核通過。`--tool-dir .` 在此僅用於重現第一道失敗；程式尚未讀取 LLVM，因此不能用此命令評估工具鏈。

## Git 來源與限制

- 檢查時 HEAD：`0dcc6986b7510080d0b18a1a9e1d6d8a1f9c0681`，分支 `main`；`src/source-manifest.json` 為追蹤檔且工作目錄有未提交修改（` M`）。
- 該路徑最後一次提交：`994b0388bac2c468d9c17c0581fa74cbc2d7db19`，2026-10-23T22:05:18+08:00，`Reconstruct scheduler and validate resident reference associations`。HEAD/index 的 Git blob ID 為 `e8e70de0d3648c9a2a6aa3fcdd91272b281f07d2`；HEAD 檔案內容 SHA-256 為 `872f55f168798b5f92580bcb00f0dc21ad3807b597e5a254e9e6fe0af929d065`，也不是凍結期望值。Git blob ID 和檔案 SHA-256 為不同計算方式，不可直接比較。
- 工作目錄相對 index 的 Git blob ID 為 `66de11cd6310fb3e08cd1710a5a0f2aac84dc6e6`；路徑限定的 diff 統計為新增 2188、刪除 400 行。HEAD 清單 `files` / `native_units` 分別 76 / 50；工作目錄為 173 / 125，另有 13 個 `native_data_units`。這些差異證明版本已演進，但不能據此還原或證明凍結版本具體內容。
- `experiments/tsl9-APP-residual-access-audit/inputs-v1.json` 和整個查核目錄目前未被 Git 追蹤。凍結期望值是該未追蹤索引的聲明，不是已找到的 Git 提交。未做全 Git 物件或全歷史掃描，故不斷言期望版本不存在於其他提交、物件或備份。

## 重現：唯讀、路徑限定

在專案根目錄執行以下 Python，檢查索引列出的所有路徑，不讀取被排除 payload：

```sh
python -c "import json,hashlib,pathlib; r=pathlib.Path('.'); d=json.loads((r/'experiments/tsl9-APP-residual-access-audit/inputs-v1.json').read_text()); [(print(('OK' if (a:=hashlib.sha256((r/p).read_bytes()).hexdigest())==h else 'MISMATCH'),p,'expected='+h,'actual='+a) if (r/p).is_file() else print('MISSING',p,'expected='+h)) for p,h in d['reference_inputs'].items()]"
git status --short -- src/source-manifest.json experiments/tsl9-APP-residual-access-audit/inputs-v1.json
git log -5 --format='%H %aI %s' -- src/source-manifest.json
git ls-files --stage -- src/source-manifest.json
git hash-object -- src/source-manifest.json
python -c "import subprocess,hashlib; b=subprocess.check_output(['git','show','HEAD:src/source-manifest.json']); print(hashlib.sha256(b).hexdigest())"
```

這些命令不修改索引、seal 或輸入。工作目錄內容變動後 hash 和結果可能改變。

## 重播範圍與後續

本次已重播原查核器的實際失敗路徑兩次；沒有繞過檢查，也沒有完整離線重播後續的 532 物件證明。尚未取得與期望 SHA-256 完全相符的 manifest，且 PATH 查找未找到 LLVM 工具。要完整重播，應先從可信的封存取得 hash 相符的原始 manifest 與指定 LLVM，在隔離副本中保留所有其他凍結輸入，再不帶 `--write-receipt` 執行 README 命令；不要覆寫目前 manifest、修改索引 hash 或更新 seal 以強行通過。未操作硬體、目標、模擬器或網路；既有通過收據不是本次重新驗證的結果。
