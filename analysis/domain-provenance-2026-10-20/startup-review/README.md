# ID2966 startup 獨立靜態審閱

**PASS；沒有 blocking finding 或必要修正。** 審閱對象為 `experiments/tsl9-v4160-startup` 與成功收據 `build/a4b87fca17594dafbe264674de6bfef1/verification.json`。`inspect.py` 是獨立的 Python 標準函式庫 ELF32／symbol／RELA 解析器；沒有載入或執行父元件的 `verify.py`，沒有重新編譯、執行／模擬 RV32、網路、硬體操作或修改 D。

## 直接核對結果

- 固定 ID2966 BIN 長度 76800B，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。原始 file offset `0x106AA..0x10734` 的 138B reset，及 `0x12B60..0x12BE0` 的 128B initializer，均與兩語言 object 及數值 witness 的對應區段逐 byte 相同。
- C11／C++17 object 都是 RV32 ET_REL，SHA256 `d546aa0134dbd22d32903059e5036a3a5f72022c73ebe8bb5de8b735cfb50f56`。此原生表示使用 C/C++ 加 RV32 inline assembly，未宣稱已取得高階 startup 原碼。
- 14 筆 RELA 的 offset、種類、symbol、addend 全部吻合。6 組 LO12 都引用同 section 內正確 HI20 指令位置，並非只比對 symbol 名字。SP 是 size 0 的 ABS `0x20010000`；其 HI20 正規化成 symbol index 0、addend `0x20010000` 的角色有效，沒有配置 stack。
- 直接解讀原始 AUIPC／ADDI 得 GP `0x20004000`、SP `0x20010000`、initializer `0x1AB60`、BSS end `0x2000C958`、vector `0x8038`、main `0x9008`；JAL 得 clock `0x1874A`、ROM `0x40000`。這些是原始數值關係，不證明實體位址或 provider 存在。
- 核對 copy／clear 固定指令 bytes，另外獨立解碼四筆 unsigned branch 的暫存器及目的位置。copy 以 4B stride 從 `0x1AB60..0x1ABE0` 複製 128B 至 `0x20004000..0x20004080`；clear 以 4B stride 清零 `0x20004080..0x2000C958` 共 35032B。全部區間為半開區間。
- RAM 只有一個 35160B NOBITS carrier；witness 的三個非空 allocated section 正好為 reset、initializer、RAM。initializer 只配置一次，RAM carrier 沒有另一份 file-backed initializer。
- Object 的四個具名 UND 正好是 reset 明示引用的 vector／clock／main／ROM。兩份已保存 strict link log 都只報這四項，對應收據 exit 非零，`strict-incomplete.elf` 不存在。這是保存收據與實際產物的交叉核對，沒有重新執行 linker。
- 兩語言 witness 均為 ET_EXEC、entry `0x186AA`，SHA256 `dd1bcaf89c2b674567fa26639b624b0aa3c23d1e11812dd5d23988d3ccc0ff2d`。四外部名稱只綁定 ABS 數字，沒有配置對應函式／向量表；無未解 symbol／殘留 relocation 只代表此數值夾具已完成 address substitution。
- 已重新核對收據內全部 source/tool hashes，並讀過目前 README 的限制敘述。新版 evidence 記錄 22/22 `loop_template_checked=true`；本審閱獨立解碼範圍是 ID2966，而非重新審核其餘 21 份全部指令。

## 成立範圍與未知

此 PASS 只成立於局部原生元件、原始 bytes、重定位角色及數值 layout 的一致性。128B initializer 仍有未全部型別化、追蹤或閉合的 raw pointers；不能任意重定位。四個 UND 是 reset 的外部引用清單，不能說整份 firmware 只缺四項。

`ADDRESS-WITNESS-ONLY.elf` 是靜態數值比對夾具，不是候選韌體、可執行程式或可燒錄產物；沒有 BIN。ROM 程式與 ABI、clock／main／vector 實作、實體 MCU／RAM／stack、整份依賴閉合、硬體接受度及 OTA 均未獲此審閱證明。原 R81 與先前 multiversion 元件沒有修改。

目前元件 README 已補明：完整產品選項文字未保留，ID2966 對使用者硬體的適用性仍未證實，V4.1.60 標籤本身不足以認定。審閱已封存這個目前 README 的 SHA256 `dde71522322247f5a6a5ee7706e311dbf839b4aaa33f1266914c87bd49374da5`。

## 封存索引

| 檔案 | SHA256 |
|---|---|
| 成功 verification.json | `5f12e8c6b9bec052565c3734793f1c017c01a6b8f4b244236697fa33c476a5d1` |
| 元件 evidence/startup-evidence.json | `dbd6373d3836ec3b0e15e6c03538e466087fb37cbda046a69c0292679db43382` |
| 本審閱 review.json | `2f5d0406bc11a9fe9f171d35fb81e774b636588bb441d88b3c3ca7ac0c525915` |
| 原 reset 138B | `9507502c874a03e2c64a28b186a1f56aba9e85c9989dbf0cc053dabc4045bb4d` |
| 原 initializer 128B | `d2f2eac71b3c4f04686d1179aebb430b70088394c46552914bec908c98558e0c` |

`review.json` 另保存各 source hash、目前元件 README hash、每語言 strict log hash、全部 14 relocation，以及獨立 branch 解碼值；`inspect.py` 保留本次可重做的離線檢查方法。
