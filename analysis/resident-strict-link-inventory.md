# Resident strict-link 離線盤點

## 結論

不能解除產品／原機 resident strict-link 限制。已有的 `scripts/verify-sparse-resident-link.py` 在明確標記 NOT-FLASHABLE、`PT_LOAD=0` 的條件診斷中，用 WCH V1.31 的 17 個原位稀疏區段支撐入口；這不是原機來源，也不是可用映像。它會檢查 C/C++、APP 區段雜湊、無 resident 的失敗，以及僅四 byte 入口仍能連結的反例。後者說明 `--no-undefined` 成功不能證明 resident 完整。既有報告稱各 ELF 尚有 44 個未定義符號表項，涉及丟棄區段，不能說所有依賴已解決。詳見 `experiments/tsl9-sparse-resident-link/README.md`。

本次沒有改動 strict gate 或建構診斷 ELF：PATH 未發現 clang/ld.lld，專案內亦未找到現成 `conditional-full-c.ld`；上述 link 結果是既有檢查所載，不是本次新重播結果。重播需本機 LLVM 與新的專案外建置和輸出目錄：

```
python scripts/build-v4160-source-candidate.py --tool-dir <LLVM_BIN> --out <NEW_BUILD_DIR>
python scripts/verify-sparse-resident-link.py --project-root . --conditional-dir <NEW_BUILD_DIR>/conditional-link --reference-dir analysis/wch-resident-candidate-2026-10-21/carrier-dec2023 --tool-dir <LLVM_BIN> --out <NEW_DIAGNOSTIC_DIR>
```

## 本次實際比對

執行 `python scripts/audit-resident-candidates.py`；檢查兩個固定雜湊 source-map、各 segment 的長度／順序／雜湊、版本指標及 byte 位址，未以零或 FF 補洞。資料是已保存之公開 WCH SDK HEX 的 carrier，不是 TSL9 讀回。位址比較不是語意或 ABI 比對。

| | V1.31 歷史 SDK | V1.40 SDK |
|---|---:|---:|
| 已記錄 bytes | 191244 | 191744 |
| `0x40034` 指向 | `0x6e6a0` | `0x6e890` |
| 版本字串 | `CH32V20x_BLE_LIB_V1.31` | `CH32V20x_BLE_LIB_V1.40` |
| 與 app 預期 21 bytes 相同 | 是 | 否 |

兩者共有 191244 個相同位址，僅 4564 bytes 相等、186680 不同；V1.40 另外記錄 500 bytes。V1.31 的第二段 copy 來源 `[0x6eaa4,0x6eb30)` 有 140 bytes，其中 `[0x6eb2c,0x6eb30)` 四 byte 未記錄。V1.40 在這個數值範圍雖有記錄，但版本及大量 bytes 不同，不能拿來補 V1.31；該範圍也未宣稱是 V1.40 自己的 copy 範圍。未記錄不代表實機為空白或不可讀。版本前綴一致也不證實 comparator 的實際執行、ABI 或原機身分。

`python -m unittest discover -s tests -p test_resident_candidate_audit.py -v` 執行四項測試：不同版本／缺口、偽改 map、固定測試 map 下偽改 segment、版本 byte 或來源缺漏；均通過。另重播 `python experiments/tsl9-resident-missing-word-map/verify.py --reference-dir analysis/wch-resident-candidate-2026-10-21/carrier-dec2023` 通過，僅證條件位址計算。

要消除來源缺口須取得可核對、同版且涵蓋該四 byte 的合法來源；即使取得仍須獨立證明安裝的 resident 身分、實體記憶體映射／可讀性、RAM 初始化與 ABI、IRQ、啟動及 OTA 等。未執行目標、未讀寫硬體、未產生可刷映像。
