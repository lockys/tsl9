# 六項 opaque pointer argument：current599 離線 consumer 審查

本輪找到的是七處可核對的 pointer argument，沒有新增可證的直接讀域或 carrier。`19DE0 / 19DEC / 19DFC / 1A0D8 / 1A69C / 1AB1C` 全部保持真 UND、NOTYPE、size0；不以候選 header、鄰近表格或參數常數補物件。

權威輸入為原 ID2966（SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，base `8000`，76800B）與 `experiments/tsl9-v4160-startup/build/data-anchor-extension-96064cc66aec4f5e9fc950f985ed0530/verification.json`（`fac5f7b420cf6666539a9c460affa20e48f7d01131634f4e4ac69331607db40b`）。本輪直接讀取 C11/C++17 actual ELF，兩者 SHA 相同：`4f9c8bb9bdc64a5b37afa3a99ecbd3aaf53a4a54c0cc62206a4762d99eb83a49`。599 個配置、6672 RELA、23 UND 維持原狀，沒有重編或整合。

| 原取址 HI / own LOW → call | pointer | 呼叫前可見參數 | nominal resident slot |
|---|---|---|---|
| `887A / 887E → 8884` | a2=`19DE0` | a1=0；a0 此區塊未指定 | `401A4` |
| `8DB4 / 8DB8 → 8DC2` | a2=`19DEC` | a0=774、a1=13 | `40174` |
| `8EE8 / 8EEC → 8EF6` | a2=`19DEC` | a0=774、a1=13 | `40174`，需 s0 保留 |
| `8FBC / 8FC0 → 8FCC` | a3=`19DFC` | a0=gp、a1=4、a2=16 | `40130`，需 s0 保留 |
| `D2CC / D2D0 → D2D4` | a1=`1A0D8` | a0=保存的 input+3、a2=3 | `4004C` |
| `131AA / 131AE → 131B4` | a1=`1A69C` | a0=load(gp+84)+12、a2=4 | `4004C`，需 s1 保留 |
| `199FC / 19A00 → 19A04` | a1=`1AB1C` | a0=load32(40034)、a2=21 | `4003C` |

所有 call 是原 `8297`（C.JALR a5）。每一取址 pair 的原 bytes、actual HI23／own LOW24、LOW anchor 的 section/value、register、後續 LI/MV/ADDI、slot load 欄位及 raw/r2 context 都在 `review.json`。取址至 call 之間沒有本地 load/store 或另一個 control transfer。這只證明「把 pointer 傳入未知間接 callee」，不證 callee 讀取哪些 bytes、是否保留或註冊 pointer、是否有 self-describing format。

nominal slot 的基址來自原 LUI `40000`。s0/s1 跨過較早未知呼叫的三條路徑，報告明示它們還需要該 register 被保留；本輪沒有偷用 callee-saved ABI 證明。即使其他路徑的 slot 數值在同一基本塊內可知，slot 所指 ROM 本體仍不在本 Runtime source image／actual captured code 內。常數 `3 / 4 / 13 / 16 / 21` 是 register 值，尚不是已證 length 或 record count。

以下鄰近資料已有獨立取址與原始讀取證據，但不能擴大六個 canonical 的物件：

| opaque base | 獨立取址的舊 carrier | 實際 consumer | 不能推出的部分 |
|---|---|---|---|
| `19DFC` | `19E08`，數值差 +12 | `C148/14C` 取址，`C144` unsigned guard≤17，`C154` LW；18 words | 前12B、與未知 a2=16 的意義及同一 C object |
| `1A0D8` | `1A0DC`，數值差 +4 | `DBEE/DBF2` 取址，`DBEA` unsigned guard≤23，`DBFA` LW；24 words | 前4B header、或未知 a2=3 代表 byte length |
| `1AB1C` | `1AB34`，數值差 +24 | `8F44/48` 取址，AND3 後排除3，`8F4E` signed LB；3 bytes | 前24B record、或未知 a2=21 的意義 |

三組對照在 `independent_neighbor_reads_not_opaque_domains` 各保留 actual section type1/flags2、bytes、symbol type/size/index/value/offset、raw source hash、actual object bytes hash、HI/own LOW 及 guard/read bytes。它們不是從六項 opaque pointer 推導出的 def-use chain，不為 opaque base 新配置 storage。relative table 在 relocatable object 內的資料可能是 relocation 初值，因此原 source hash 與 actual object bytes hash 分開保存。

掃描範圍是 current599 的 55908B captured code／18971 instruction starts：921 組正常 HI/own LOW 全數由原 opcode/register/immediate、actual LOW anchor 核對；另兩組既有 self-PC AUIPC 明確分開。沒有漏列 AUIPC。numeric neighborhood 掃描與相鄰 LUI＋32-bit LOW 掃描未找到六項的額外本地讀取路徑；全原 image 的六個 exact little-endian U32 pattern 也未命中。這些是有限語法掃描，不能排除非相鄰 constant propagation、運算出的 alias、caller inputs、ROM/IRQ 或 uncaptured code。搜尋區間只是盤點分區，絕不是物件邊界。

下一個能改變結論的證據是實際 resident slot body／可信 ABI，或原 Runtime 中有明確 load/store 及支配 guard 的新 alias 路徑。現在沒有可正當提出的最小 carrier；也沒有證明「Runtime 全域不存在其他 alias」。BF88 前輪 proof 保持封存，本輪未重做。

重播：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21/data-consumers/review-consumers.py
```

checker 只讀原 BIN、既有 actual ELF／receipt 與固定 ELF reader，使用 radare2 6.2.4 做局部靜態反組譯，輸出本 scope 的 `review.json`。不執行或模擬 RV32，不寫 ROOT/D，不產 native/provider/BIN，無網路／硬體／IRQ／OTA 驗證。seal 後停止寫入。
