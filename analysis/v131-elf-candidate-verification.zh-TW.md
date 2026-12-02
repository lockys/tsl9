# 四個 ELF mapping candidates 的離線核驗

重現：`python scripts/verify_v131_elf_candidates.py`；測試：`python -m unittest discover -s tests -p test_v131_elf_candidates.py -v`。本次只核驗上一輪四個唯一候選，不重新宣稱全工作樹搜尋的唯一性。腳本固定每個 BIN、ELF、build manifest 的 SHA-256，並用既有固定 hash 的 HEX、parser、map 和 17 個稀疏段驗證 V1.31 參考。沒有按檔名推導地址。

四者均映射到同一 ELF `candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.elf`，SHA-256 `43466ef03bd09c9613ff4840684c502b11adc6d5cc9acbe8c8cd7e2d89567fc7`；固定 manifest SHA-256 `077d8aa4dd4e356c5ead532e387203c07d95df8d847288d13439dd4bf3495b02` 記載這是條件 C++ build 的輸出，不是原機 dump。這是 manifest 的來源聲明及身份核對，非獨立重建或設備來源認證。該 ELF 實測 entry `0x8000`、**2 個 PT_LOAD**，因此不是無 PT_LOAD 的診斷 ELF；仍不代表可以燒錄。四段均位於同一 file-backed PT_LOAD：file offset `0x1000`、filesz 76800、p_vaddr=p_paddr=`0x8000`。以 `p_paddr + (file_offset - p_offset)` 計算，虛擬位址此處恰好相同；每段完整 bytes 精確相符且在此 ELF 中匹配唯一。

| BIN（相對 analysis/） | SHA-256 | ELF file offset | delta | 半開 link coordinate | V1.31 overlap / mismatch / startup gap |
|---|---|---:|---:|---|---|
| `v4160-adc-config-2026-10-22/implementation/original-1892e-18986.bin` | `2f5e265070408a8fcbb4172fb5a1a4574baecd33ffc971eaafb5fc02d678653e` | 0x11682 | 0x10682 | [0x18682,0x186da) 88B | 0 / 0 / 0 |
| `v4160-callback-frontiers-2026-10-22/implementation/original-1979a-197b8.bin` | `e9e2a0f4b50184fa5c7b37ee004867f393b8c960fe9e66e81dc40af897114f62` | 0x124ee | 0x114ee | [0x194ee,0x1950c) 30B | 0 / 0 / 0 |
| `v4160-nv-write-2026-10-22/implementation/original-timer-19764.bin` | `0bcb7577e755f1ca9736b0fd0b05e4d3f0a0e1e0cd3a59976b947191d3df74a4` | 0x124b8 | 0x114b8 | [0x194b8,0x194ee) 54B | 0 / 0 / 0 |
| `v4160-nv-write-2026-10-22/implementation/original-write-197be.bin` | `3151a48b2f1025b196bfaf5de65799da21b9f699d3049d88879e4c4d3a5a8426` | 0x12512 | 0x11512 | [0x19512,0x19544) 50B | 0 / 0 / 0 |

比較以 physical link coordinate 與原 HEX 已知地址取交集，未將缺席視為零或 FF。每個候選的全部 bytes 均在參考覆蓋之外；零 mismatch 是空交集，**不代表相符**。四者均不覆蓋 startup 缺口 `[0x6eb2c,0x6eb30)`，不能補缺。合成測試另覆蓋非空交集 mismatch 和部分 gap；每個 BIN、ELF 變造及錯 offset 均拒絕，參考 pin 的變造亦拒絕。

範圍僅限離線檔案與靜態連結座標；未接觸原機、執行目標、燒錄或使用網路。無法證明實際載入位置、硬體／ROM ABI、來源配對或 OTA 相容性。
