# turn9：同次建置 relocation 差異

`observe.py` 以固定輸入在同一 session 編譯 original/split 的 C、C++ 物件，列出全部 SHT_RELA 原始紀錄及 multiset 差異。raw 紀錄保留完整欄位和位置；保守結構 key 包含 relocation section 的 type、flags、size、alignment、entsize、link/info，以及來源 section、symbol 屬性、offset/type/addend。section index 以唯一 section 名稱解析其角色，不要求數字相同；實體位置與字串表偏移仍在 raw 紀錄中。這不是語義等價證明，alias 與未知 relocation type 寬度仍未解決。

`validate_local_delta` 僅檢查精確的兩個目標 HI20 pair、其非 symbol 結構一致，及其餘 relocation multiset 相等；它不是全局批准。測試直接修改新編譯的 C/C++ ELF：非目標 relocation section flags/type、relocation type/addend、非目標 symbol st_other、多餘目標 relocation、目標 symbol other/size/section，逐一驗證確切拒絕原因。section type 修改先由 parser 的 `RELA section type mismatch` 拒絕；多餘或屬性不符的目標先由 `target pairs mismatch` 拒絕。輸入 posthash 失敗清除 mode 紀錄。全局 `passed` 保持 false，exit 1；不聲稱連結、完整映像、執行或硬體等價。

```text
python -B experiments/v4160-105c4-reloc-delta-turn9/observe.py
python -O -B experiments/v4160-105c4-reloc-delta-turn9/observe.py
python -B experiments/v4160-105c4-reloc-delta-turn9/test_delta.py
python -O -B experiments/v4160-105c4-reloc-delta-turn9/test_delta.py
```
