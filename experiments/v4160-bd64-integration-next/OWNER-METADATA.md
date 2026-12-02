# BD64 owner object metadata 離線投影

**結果不是整合證明。** 以既有 pinned probe 的輸入、兩份 manifest 的 source identity 與正式 profile 核對，使用其 Clang/LLD hash；在自動清除的暫存目錄各 fresh 編譯 original 和僅移除 BD64 定義的 split，C11、C++17 均使用 manifest profile 原 flags。兩次編譯使用相同 source basename，避免檔名造成 STT_FILE 差異；沒有連設備、修改既有 source/BIN 或提交。

`owner_metadata.py` 輸出兩份物件的 allocated section 次序、type/flags/alignment/size/SHA-256（NOBITS hash 為 null）、具名非 STT_FILE symbols 的 name/binding/type/section/value/size、所有作用於 allocated sections 的 RELA（offset/type/addend/完整 symbol 身份），以及 `.llvm_addrsig` 的 symbol 身份序列。另投影 RELA section 的存在、名稱、type/flags/alignment/entsize/size、目標和 symtab link；addrsig 不存在為 null，存在時保留其名稱、type/flags/alignment/entsize/size/info/link 與 entries，因此 absent 不等於 empty。section 內容比較以 size 和 SHA-256 為代表，假設無碰撞，不是逐 byte 比較。hash 不會直接輸出 bytes，但低熵內容仍可能被字典猜測；symbol/section 名等 metadata 仍公開，不是一般隱私保證。數值 binding/type 為 ELF 原值。匿名 relocation symbol 亦保留 type、section 等身份；STT_FILE 不納入具名比較以避免輸出路徑。其他非 allocated section bytes、非 allocated relocation、symbol visibility、ELF header 和 raw symbol indices 不在此投影。

symtab 的 `sh_link` 必須指向 SHT_STRTAB；addrsig 依實際 `sh_link` 驗證指向唯一 symtab，再解最短編碼的 32-bit ULEB128；無效 index、非最短編碼、截斷/溢位、重複具名非 file symbol、異常 link/type 均 fail closed。section 名與輸出的 symbol 名若含路徑分隔符也拒絕。工具輸出與例外遮罩，CLI 固定 exit 1、狀態 `INCOMPLETE_FAIL_CLOSED`。

比較中從 original 移除 BD64 專屬 section 及其中符號、addrsig entries；若 section 有其他非 mapping symbol 則保留整個 section 和 relocation，避免捏造局部刪除後的 bytes。split 不作額外刪除。實測 C 與 C++ 結果相同：allocated sections（順序與 hash）、作用於其上的 relocations 與 RELA headers 相同；**具名 symbols 和完整 addrsig 投影不相同**（後者保留未正規化的原始 size，即使過濾後 entries 相同）。例如 BD64 後的 RISC-V mapping symbol 在 original 為 `$x.3`（EDF2 section），split 為 `$x.2`；後續 mapping 名稱也位移，`.comment`/`.riscv.attributes` 的 `$d` 名稱亦改變。腳本完整輸出兩側原始投影，可直接查閱所有差異，不將這些名稱視為相同。

## 重播

```text
python -B experiments/v4160-bd64-integration-next/test_owner_metadata.py
python -B -O experiments/v4160-bd64-integration-next/test_owner_metadata.py
python -B experiments/v4160-bd64-integration-next/owner_metadata.py
python -B -O experiments/v4160-bd64-integration-next/owner_metadata.py
```

一般及 `-O` 測試各 6 tests 通過；每次均實際執行兩種 Python 模式的 fresh object probe。另編譯真實 ELF 並變造 symtab sh_link 指向攜帶有效字串 bytes 的 PROGBITS，確認舊 reader 接受而投影拒絕。人造負例涵蓋 ULEB 邊界、非最短、截斷/溢位、錯 link、越界 index、重名、absent/empty、header 差異、錯 symbol、section byte 及合成隱私內容不以明文或 hex 出現。`-O` 是 Python 最佳化，不是更改 C 編譯 flags。工具 hash 不覆蓋動態依賴與環境；manifest 本身僅輸出 hash、未預先 pin。此觀察不涵蓋 linked firmware、caller、ABI、loadability 或硬體行為。
