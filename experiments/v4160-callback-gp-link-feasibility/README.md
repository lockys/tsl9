# V4.1.60 callback GP link feasibility（未完成、fail closed）

離線實驗，不執行硬體、韌體或模擬器；不修改舊實驗。`probe.py` 從 `../v4160-callback-gp-c-probe/leaves.c` 讀取同一快照供 C11/C++17 編譯，固定 SHA-256 `cb4e0edcea0c7104516cf4ec909acb63578957d41cb737a73419d58eebdceb9c`。參考 BIN 長度 76800，基址 0x8000，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；檢查 startup bytes。使用 Android NDK LLVM 18.0.2、LLD `--relax --relax-gp`，每語言編一次，逐函式 `--gc-sections` 與 `--defsym` 指定 gp 及全部 witness，實際連結並以 readelf 檢查符號、以 ELF headers 驗證 section/可執行映射與完整 bytes。caller 是固定參考 BIN 的 JAL，解碼 opcode、rd 和 target；並非重新連結 caller。

| VMA | witness | 6 bytes（兩語言均等於參考） | caller | JAL bytes |
|---|---|---|---|---|
| 0x8440 | 0x2000416c | 03c5c1168280 | 0xa0c4 | efe0cfb7 |
| 0xb1b0 | 0x200040c4 | 03c5410c8280 | 0x13400 | ef701fdb |
| 0xfa2a | 0x20004116 | 03c561118280 | 0x133f0 | efc0afe3 |
| 0xfa36 | 0x20004117 | 03c571118280 | 0x13410 | efc06fe2 |

重播（可加 `--ndk-bin` 指定工具目錄）：

```
python experiments/v4160-callback-gp-link-feasibility/probe.py
python -O experiments/v4160-callback-gp-link-feasibility/probe.py
```

Section guard 分別檢查 ELF table、目標 file/VMA bounds、其他非空 SHF_ALLOC section（包括 NOBITS）的 VA 交集，以及所有 PT_LOAD 的記憶體 VA 交集；恰一個相交 segment 必須可執行、file/memory 均完整覆蓋，且相對 offset 一致。不可把 file offset 當成 VA。

以每次真實連結的八個 ELF 在記憶體中進行負向 mutation（不寫回 ELF），逐項檢查具體拒絕原因：

```
python experiments/v4160-callback-gp-link-feasibility/test_section.py
python -O experiments/v4160-callback-gp-link-feasibility/test_section.py
```

成功時 `test_section.py` 的 normal 和 `-O` 執行均 exit 0；測試內確認 `probe.main()` 故意回傳 1。直接執行 `probe.py` 的兩種模式均預期 exit 1：missing/wrong witness、wrong gp、PIC、no-relax、signed、同步平移和 relocation identity 尚未驗證。各次執行均重現 8 個 normal paths，暫存輸出自動清除；本結果不是完整等價或整合核准。沒有發布 ELF 或修改參考。
