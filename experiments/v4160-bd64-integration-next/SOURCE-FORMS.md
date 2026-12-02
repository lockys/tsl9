# BD64 正式 profile 純 C 表達形式：離線探索

**未找到 true match；這不證明純 C 不可能。** 這是有限樣本、特定 Clang 和 flags 下的機碼實驗，不是整合或硬體驗證。所有編譯與連結在自動清除的系統暫存目錄完成；沒有更動既有 source/BIN、連設備或提交。

## 方法與實測

`source_forms_probe.py` 使用兩個 manifest 核對 source identity 和 `queue-consumer-a0-a5` profile，並與 pinned spec 的 flags 比對；C11 與 C++17 各直接使用該 profile，未加編譯 flags。核對既有 probe 所列輸入及 spec 中 Clang/LLD hash。兩份 manifest 的 hash 有輸出但未預先 pin。每個形式在 `.leaf` 編譯，連結於 `0xbd64`，使用 `--no-relax` 和 linker script 的 `record_flag_bd64 = 0x2000bf13` 數值 witness；這不是 RAM owner 或實際內容的證據。source 僅含普通 C 表達式與 section/used 屬性，沒有 inline asm 或嵌入機碼。C++ 使用相同表達式及 C linkage。

下列五種形式兩種語言皆編譯、連結成功，結果相同：

| 形式 | object relocation / 未定義符號 | 原址連結 bytes | 解碼目標 |
|---|---|---|---|
| extern volatile scalar | offset 0 type 26、offset 4 type 27；`record_flag_bd64` 未定義 | `37c50020034535f18280` | `0x2000bf13` |
| extern volatile array | 同上 | 同上 | 同上 |
| extern array pointer offset | 同上 | 同上 | 同上 |
| 整數轉 volatile pointer | 無 / 無 | 同上 | 同上 |
| 整數基址加 pointer offset | 無 / 無 | 同上 | 同上 |

extern relocation addend 均為 0。十個 linked ELF 均無具名未解決 symbol、無剩餘 relocation；object 的未定義符號由上述 ABS witness 解決。整數轉 pointer 與 pointer arithmetic 依賴目標實作與假設，不保證標準 C 可攜性或實際硬體合法性。

BIN 假設 base `0x8000`，原址 10 bytes `170500200345f51a8280`；直接解碼亦指向 `0x2000bf13`。五個形式產生 LUI/LBU，而參考為 AUIPC/LBU，**bytes 全不相同**。只有原址 section、10 bytes 相同、可解碼到指定地址且 linked ELF 無具名未解決 symbol 時，腳本才給 `true_match`；所有實測均 false。decoder 僅接受該特定 LUI/AUIPC、LBU、ret 形式，其他指令序列會保守判為無法確認，而非聲稱不指向地址。

錯地址負控制真的以 `0x2000cf13` 重新連結 extern scalar：bytes `37d50020034535f18280`，解碼結果為錯地址，因而拒絕。錯 reference 控制將 reference 的一 bit 改掉再比較；單元測試另以硬編的 `170500200345f51a8280` fixture 作正控制，並非該測試實際讀取或驗證 BIN；實測 probe 先驗證 BIN hash，測試再斷言其輸出 reference 與 fixture 一致。比較器亦拒絕錯 reference、未解決 symbol。錯 reference 並非替代原 BIN 的實驗結論。

## 重播與界限

```text
python -B experiments/v4160-bd64-integration-next/test_source_forms.py
python -B -O experiments/v4160-bd64-integration-next/test_source_forms.py
python -B experiments/v4160-bd64-integration-next/source_forms_probe.py
python -B -O experiments/v4160-bd64-integration-next/source_forms_probe.py
```

兩次測試各 4 tests、exit 0，各自真正執行一般及 `-O` probe；probe 無論有無候選均故意 exit 1、輸出 `INCOMPLETE_FAIL_CLOSED`。`-O` 僅 Python 最佳化。輸出對 argv、工具診斷及例外保守遮罩，不公開本機路徑；測試也在獨立暫存目錄複製腳本，驗證缺少本地模組時的 CLI 錯誤遮罩。工具 hash 不涵蓋動態依賴、include、環境或競態；未驗證完整 ELF loadability、caller、ABI、firmware 或硬體行為。此處 byte/地址結果不可取代整合驗證。
