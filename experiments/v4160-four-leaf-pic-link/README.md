# 四 leaf offline strict / witness link

從 repo 根目錄重播（Python 3；需要 RISC-V LLD）：

```
python -B experiments/v4160-four-leaf-pic-link/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
```

`result.json` 是實測記錄。固定 `v4160-four-leaf-pic-aggregate/run-01` 的兩種語言 unplaced / candidate-aliases 四個物件、compact mapping 與 reference BIN 的 SHA-256，先執行四 leaf aggregate audit（包含先前 B3E4 audit），再以真實 LLD `--no-undefined --no-relax` 連結。strict 缺符號集精確為原七加四；四個診斷 witness 分別為 `0x2000bed1`、`0x2000bef4`、`0x2000befa`、`0x2000bef8`。

兩種語言均核對四 leaf 與 pinned BIN 原址 bytes、6266 sections / 73672 bytes 的位置和串接 SHA-256 `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54`、caller relocations / aliases 及連結後 JAL 目標，並拒絕 PT_LOAD。逐一省略各 witness 時僅允許該符號 undefined；逐一將 witness 加一後真實連結，要求 digest guard 精確拒絕。另在暫存 ELF 翻轉一個非 leaf section byte，要求同一 guard 精確拒絕。layout、ELF 與負例只存在自動清理的暫存目錄。

限制：本 probe 固定並連結既有物件，不重新編譯四份 leaf source；來源到物件的關係依賴前次 aggregate 建置紀錄。B3E4 audit 失敗會中止，但其詳細回傳值不包含在本 probe 的 audit JSON 中。witness 數值是診斷假設，並不驗證依賴實作；digest 僅涵蓋選取的 sections，不是完整韌體。audit、parser、工具不是外部信任根，linker hash 僅記錄，假設輸入無並行修改。定點負例不涵蓋所有篡改。沒有執行固件、模擬器或硬體，也沒有產生可刷寫映像。
