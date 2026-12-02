# 119C8 literal consumer 與既有 RO 位址盤點

原始 `119C8..12506` 的 2878B／912 指令已由 raw flow decoder 與 radare2 獨立核對。46 組正常 PCREL pair 中，18 組非 RAM：17 個 RO-address 及 `9508` codepointer；先前口頭「20」不正確。本輪沒有新的可證 literal 直接讀域或新 carrier。原有23個 canonical UND 全部保留。

基線為 ROOT `build/data-anchor-extension-a137702d5f1041ec919699a600e75a60/verification.json`，SHA256 `b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515`。actual C11/C++17 ELF 同 SHA `84f4fc69f68be42e6e1301ddcda407fbd2be37b30d275eb49296ab69e3dff836`，600 個配置／6679 RELA／23 UND。原 ID2966 SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；沒有使用其他 BIN 或 SDK ABI。

`review.json` 保留原指令 bytes、HI/LOW register/immediate 核對、完整 r2 rows、conditional CFG pin、actual ELF metadata 及 consumer 分類。`storage-map.json` 是可供 producer 使用的精簡位址身份對照，不是新的 read-extent 證明。

以下九個 literal base 全部落在舊 `.rodata.tsl9v4160.observed_fragment_1a547`，OBJECT `__tsl9v4160_observed_fragment_1a547`，GLOBAL OBJECT／size191／section offset0；section 為 PROGBITS、flags2，範圍 `[1A547,1A606)`，原 bytes SHA `06825a0890fbcc59c314e712f62622b4336fe7ff6665791155063a1056cc0a11`。

| literal base | HI / LOW | OBJECT offset | 該點到 carrier 尾端的 bytes | 呼叫前 a2 常數 |
|---|---|---:|---:|---:|
| `1A5A8` | `123B6 / 123BA` | 97 | 94 | 4 |
| `1A5B0` | `11A9E / 11AA2` | 105 | 86 | 7 |
| `1A5B8` | `11AB4 / 11AB8` | 113 | 78 | 19 |
| `1A5CC` | `11C06 / 11C0A` | 133 | 58 | 5 |
| `1A5D4` | `11CD0 / 11CD4` | 141 | 50 | 11 |
| `1A5E0` | `11D2E / 11D32` | 153 | 38 | 5 |
| `1A5E8` | `11D42 / 11D46` | 161 | 30 | 4 |
| `1A5F0` | `11D56 / 11D5A` | 169 | 22 | 13 |
| `1A600` | `11D6E / 11D72` | 185 | 6 | 6 |

九點可以用原 storage 的 section-relative NOTYPE／size0 address view 表示，無需重配 bytes。這與 consumer 契約分開：它們均把 a0 literal、a1=s5、a2=表列常數交給未知 C.JALR a5，本地沒有先從 literal pointer 解參考。a2 未由已知 callee 本體證明是 read width，因此表中的 remaining bytes 不是「一定夠用」。callee 可能讀更多、保留或變換 pointer；即使 address identity 可解析，extent 仍 open。

以下八個是新增 conditional module 的未提供位址義務，不是聲稱它們已在基線23 UND之中；本輪保持未閉合，不新配置 RO：

| base | HI / LOW | 實際可見用途 |
|---|---|---|
| `1A608` | `11EEC / 11EF0` | a0 pointer，a2=8 → `11EF4` C.JALR |
| `1A614` | `11FE0 / 11FE4` | a0 pointer，a2=6 → `11FE8` C.JALR |
| `1A61C` | `120B2 / 120B6` | a0 pointer，a2=10 → `120BA` C.JALR |
| `1A628` | `1211C / 12120` | a0 pointer，a2=2 → `12124` C.JALR |
| `1A62C` | `12130 / 12134` | a0 pointer，a2=9 → `12138` C.JALR |
| `1A638` | `12036 / 1203A` | s8 base，計算出的 a1 pointer → `1205E` C.JALR |
| `1A668` | `1237A / 1237E` | a1 pointer → `12382` C.JALR |
| `1A674` | `12372 / 12376` | a2 本身是 pointer，同一 `12382` C.JALR，非 length |

`1A638` 不能只按外觀捕獲小表。`1202E` 設定 s5=gp+332，`12032` 設 i=s4=0；`12046` 首先 LBU 讀取 u8，`1204A/50/52/5C` 算出 `a1 = 1A638 + 6*(2*i+u8)`。`1204E` 只證 a2=6；`12056` 從 nominal resident slot4003C 載入 a5，`1205E` 間接呼叫，沒有本地 literal load。首次 i=0 的生成 pointer offset 為0..1530、step6，最大 `1AC32`；保留 saved register／沿既定 loop 的條件下 i=0..3 時最大 `1AC56`。兩者已可能超出保存 image 的 end `1AC00`，但不等於已觀察到越界記憶體讀取。`1209C` 是呼叫之後的 SB zero，不能用來縮小首次 u8。未知 callee 的 read width、saved register 行為、任意動態入邊及全生命週期 alias 仍未證實。

current600 的所有正常 control／materialized／relative ADD target 指向這個 conditional family 時只落 `119C8` entry，沒有實查到 interior ingress；這是有限 known-ingress 盤點，不能證 resident 不會任意進入。舊 `[1A4F4,1A606)` 的七片段聯集仍按 actual section／OBJECT metadata 分開保留，沒有合併成新的原 C 物件，也沒有把 NUL 或鄰近字串當界限。

codepointer 另列，不算 literal：`12344/48` 取址 `9508`，`1234C` 直接 call9124。9508 已在舊 `.text.tsl9v4160.direct_followup_9508` 的70B storage 中。本輪 direct closure 額外兩條值流也已獨立補證：

- `11026/2A → 960E`，`11030` tail9124，a0=960E／a1=0／a2=100／a3=0。960E 已有舊 `.text.tsl9v4160.direct_frontier_960e` 74B。
- `13D18/1C → 13EB4`，`13D20` call9124，a0=13EB4／a1=0／a2=100或10／a3=s0。13EB4 不在 actual600 舊 storage。

兩者的 pointer 值在成功 registry creation、stored field 未變且被選中等條件下，沿既有9124 store9166／921C → 901A consumer9040 LW、9042 nonzero guard、9058 C.JALR a3，具有 conditional callable 消費證據。因此13EB4值得另行捕獲條件 body，不能誤列 pure data；本輪沒有生成該 body，也不宣稱 resident invocation／原 C ABI。附錄保存兩條 raw chain、原 registry proof hash，並重新對照 current600 中相關 consumer 的原 bytes。

重播只讀原 firmware、sealed CFG／既有 proof、actual ELF／receipt，將結果寫在本 scope：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers/review-literals.py
```

未修改 ROOT、D、producer、舊 seal；沒有 target 執行／模擬、網路、硬體、native provider 或 BIN。核心 proof freeze 後只新增 README/seal；readback 完成即停止寫入。
