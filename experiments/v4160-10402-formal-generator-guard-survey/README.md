# 10402 formal generator guard survey — 未完成／未批准

本目錄目前只有人工靜態初查，不是可重播的 AST survey，也不是 approval。尚未建立限定 literal 分析器、proposal/baseline 模型或正常與 `-O` mutation tests；因此**不得據此修改 pins、接受 proposal 或放寬任何 ordinary guard**。以下僅供後續繼續調查；沒執行所讀取的 source scripts，沒讀取 firmware 或操作硬體，沒修改 `src/` 或舊實驗。

本次觀察的本地 source bytes（SHA-256，不是外部授權）：

- `experiments/tsl9-state-callbacks/derive-leaves-v1.py`: `cdbefb071ffcc53ba5c459c3cfc83e28b44522a8d706f6d0032ae9a3345c22b9`
- `experiments/tsl9-state-callbacks/build-v1.py`: `75fcdc12e451cb2a0883e4b679412160b9a521e45b8825118e5bf1dedbd52939`
- `experiments/tsl9-state-callbacks/verify-source-v1.py`: `368a1932a85ce93bb5fa85d539b406c24c5011a834dba4818c4dd631e9956a14`
- 其餘來源的前次本地 pins 見 `experiments/v4160-10402-formal-guard-delta/probe.py` 的 `PINS`；本文件不將它們視為新批准，亦未重新核對整組 pins。

## 人工線索（未經 AST 機器驗證）

1. `scripts/verify-curated-source.py:27-43`，`metadata`：先核對 manifest schema、destination 唯一與 inventory，再逐項核對 bounded paths、origin/destination hashes，正規化 origin，逐項檢查 replacement 唯一並套用，最後比較 destination bytes。此序只描述函式內文字順序；不是宣稱整個 build 的執行結果。
2. `scripts/generate-source-build-manifest.py:13-16,29-38`，module body：呼叫 `metadata()` 後投影 build record，檢查數量後才寫 output；是否因其他 guard 中止未在本次執行。
3. `experiments/tsl9-state-callbacks/build-v1.py:83-84,101-105`，`main`：先依 spec 的 key 檢查包括 source 和 source_deriver 的 hash，之後才呼叫 deriver，將其輸出的 `source` 與 source file 文字比較，再比較 regions/controls。這是原始碼中的順序，不是本次呼叫或驗證 deriver；當中也包含使用 firmware 的程式路徑，本次沒有執行。
4. `experiments/tsl9-state-callbacks/derive-leaves-v1.py:7-10`，`main`：frontier hash 和 operations 數量使用 `assert`，Python `-O` 的影響須由後續靜態模型明確處理；不能因此放寬任何 guard。
5. `experiments/tsl9-state-callbacks/verify-source-v1.py:89-92`，`proof`：特定 provider 的 origin hash 與各 helper 的 `S['source_sha256']` 比較；不能把該局部比較誤認為對新 witness 的完整覆蓋。

## 尚未完成

必須對選定 manifest/spec/build support/generator/verifier 做 pinned、前後一致的只讀 snapshot；以 AST identity 和精確 source location 支持每個結論，限制 literal 解讀並對未知表達式 fail closed。需釐清普通 guard 對 spec `source_sha256`、curated exact adaptation、自訂 witness 與 generator source output 的實際 coverage 和先後，包括 `-O` 差異。須建立不會改動既有 guard 的受限 proposal vs baseline keep-original-guard 模型，再以正常及 `-O` 測試 spec SHA/name/rewrite mutations，確認未批准狀態 `passed: false`、exit 1。此處沒有宣稱這些工作已完成。
