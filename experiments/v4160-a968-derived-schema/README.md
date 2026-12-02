# A968 衍生 provenance schema（隔離原型）

**尚未整合至 src、正式 manifest、正式 verifier 或 build；不可刷寫。** 不執行韌體、模擬器或硬體。此原型限定原 manifest 的 `state-leaf-reads` 實際 record，不是通用來源授權機制，也沒有新增獨立 PIC leaf profile / build manifest generator。

`schema.json` 原樣保留原 manifest file record、native unit（含 evidence、formal receipts、scope）、manifest SHA，另載明原 origin 與 hash、完整精確 old/new、唯一前後 marker、derived hash、原 receipt hash；原 record 並未被改寫為 derived。`derived-origin.c` 與 `curated.c` 是原文依精確 replacement 的結果。verifier 的政策、原 manifest、舊 prototype、原 receipt、compiler、原 facts verifier 和 ELF reader 均以獨立程式碼常數固定；不接受 schema 中自行提供的摘要當作授權。使用舊 prototype 的 `derive` 和 `compare`，先檢查其檔案 hash。原型只對該 A968 record 呼叫複製的逐 record 路徑、hash、正規化及 replacement guard，**不會遍歷或完整驗證一般 records**，也不做正式 verifier 的完整 inventory 稽核；正式 verifier 未被修改。schema、固定 manifest 與 receipt 的 JSON 解析均拒絕任意層級重複鍵。

驗證時重新編譯 original、derived、curated 的 C11 和 C++17，使用原 verifier 的完整 `facts()`，對照固定的原 receipt 中各項 facts 和 original/derived delta；derived 和 curated 的 facts 亦必須相同。原 receipt 的 scope、原始證據與差異沒有被新摘要覆寫。這些 facts 是原 verifier 選取的資訊，並非整個 ELF 或整體映像等價。

在 repo 根目錄：

```sh
python -B experiments/v4160-a968-derived-schema/verify.py
python -B experiments/v4160-a968-derived-schema/test_schema.py
python -B -O experiments/v4160-a968-derived-schema/test_schema.py
```

需舊實驗、原 manifest 與來源、原 receipt、原 verifier / parser 和舊 prototype 指定的 Windows NDK clang；compiler 可執行檔 hash 必須與 receipt 一致。臨時物件於系統暫存目錄產生並刪除，不覆寫舊實驗。正常及 `-O` 測試包含所有 schema 葉欄位、重複 JSON 鍵、額外 provenance 欄位、marker 次序與完整 old block 重複、原文、derived、curated、ordinary guard 與篡改 receipt delta 的拒絕案例。marker 反序與完整 old block 重複的負例也同時破壞其他唯一性條件，因此只證明整體拒絕，不能單獨歸因於排序或 block 計數 guard。一般 record 另以真實 `src/native/init_mask/init_mask.c` record 的隔離副本測試：抽取執行正式 `metadata()` 的原逐 record guard，與原型 guard 均接受原始副本、拒絕 origin 或 curated 變異（包含更新對應 hash）；這是該 record 的負例結果，不代表原型驗證了所有一般 records 或正式 metadata 的完整 inventory。

固定 hash 是本機一致性信任根，不是簽章或第三方認證；可信前提包括本程式、Python、固定輸入與完整編譯器資源及執行環境。舊 receipt 並非不可否認的密碼學證據：此處的「不可否認」僅指 schema 不能透過改寫或省略已固定的原 record / receipt / delta 自行通過。不能證明 ABI、硬體行為、完整連結或韌體可用性。
