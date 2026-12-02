# Startup + clock 原生整合獨立審閱

**PASS：沒有 blocking finding。** 對象固定為 `experiments/tsl9-v4160-startup/build/platform-659f2fc111f649cea61b2fbf73c51216/verification.json` 的 **clock-only** 階段。未包含後續可能新增的 `--with-vectors`。審閱只讀 source／原 BIN／已保存 ELF 與 log；沒有執行 parent verifier、重新編譯、執行／模擬 firmware、操作網路／硬體或修改 D。

## 原始證據與供應關係

來源 ID2966 BIN SHA256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。先前獨立 `clock-review` 已解碼 `0x1874A..0x18834` 的全部 93 條指令、七筆直接控制流、return 與 post-ret 冷尾。本次重新比對該處 234B 原始 bytes、`clock.c` 的全部 `.2byte/.4byte` 與實際 object；三者完全相同。

`clock.o`、`startup-clock.o` 與 `ADDRESS-WITNESS-ONLY.elf` 中的 `__tsl9v4160_clock_init` 都是 **STT_FUNC、size 234、由 clock section 支持的真實定義**，不是 UND 或 ABS。Reset offset 118 的 R_RISCV_JAL 仍引用此符號，現在由真 clock body 供應。Witness 的 clock symbol 為 `0x1874A`，沒有從 linker script 用數字替代 clock 實作。

## 獨立 ELF／relocation 核對

- 使用 reviewer 自己的標準函式庫 ELF32／symbol／RELA parser；只載入先前 reviewer script 的 function definitions，沒有執行其 top-level 或 parent verifier。
- Clock 的七筆 relocation 必須全部指向相同 clock section 內的指定 local target，核對 symbol 的實際 section/value 加 addend，而不只核對名稱或 relocation 數量。
- Reset 的 14 筆 relocation 角色與前一輪獨立審閱完全相同。Merged 總共 21 筆；clock 不新增 UND。
- 整合物件恰好保留 `__tsl9v4160_vector_base`、`__tsl9v4160_main`、`__tsl9v4160_rom_entry` 三個具名 UND。兩語言保存的 strict link log 只報此三項；對應收據 exit 非零且 strict ELF 不存在。
- Witness 是 ET_EXEC、entry `0x186AA`。Reset `0x186AA`／138B、clock `0x1874A`／234B、initializer `0x1AB60`／128B 全逐 byte 等於原 BIN；RAM 仍為 `0x20004000`／35160B NOBITS。
- Witness 非空 allocated sections 恰好為 reset、clock、initializer、RAM，沒有隱藏 main／vector／ROM／stack stub。SP 仍為 size 0 的 ABS address。只有 vector／main／ROM 以三個 ABS 數值作 witness 假設；沒有未解 symbol 或殘留 relocation 只代表這個數值夾具完成 address substitution。
- C11／C++17 的 clock object、整合物件及 witness 各自逐 byte 相同。收據中的 source／tool hashes 全部與本次讀取檔案吻合。

| Clock offset | Relocation type | Target offset |
|---|---|---|
| `0x66` | R_RISCV_RVC_BRANCH (44) | `0x6E` |
| `0x6A` | R_RISCV_BRANCH (16) | `0x58` |
| `0x78` | R_RISCV_BRANCH (16) | `0xE6` |
| `0x84` | R_RISCV_BRANCH (16) | `0xE2` |
| `0xC2` | R_RISCV_BRANCH (16) | `0xBC` |
| `0xDE` | R_RISCV_BRANCH (16) | `0xDA` |
| `0xE8` | R_RISCV_RVC_JUMP (45) | `0x80` |

## 界限與文件註記

372B 是 reset138B 加 clock234B 的局部原生表示。三個 UND 只表示這個階段的明示外部引用，不能說整份韌體僅剩三項。Initializer 中 raw pointers 尚未完全型別化或閉合；ROM ABI、main／vector、ISR、BOOT/root、實體 MCU／RAM／stack、clock frequency／硬體等待結果、整份 image closure 及 OTA 均未獲證明。

原 MMIO load/store、mask、16B stack frame、polling 與冷尾維持原 bytes；兩個後段等待迴圈仍未見次數上限。此 PASS 不代表硬體會完成啟動。數值 witness 不是 firmware candidate、可執行或可燒錄產物；沒有 BIN。ID2966 對使用者硬體的適用性仍未證實。

審閱當時元件 README 主要敘述 `verify.py` 的 reset-only 四 UND／四 ABS witness。已通知 parent 加入階段說明：保留 `verify.py` 的獨立入口及歷史四 UND，另外明列 `verify-platform.py` clock-only 的三 UND／真 FUNC，避免把兩階段混讀。這是文件範圍澄清，未發現 artifact blocking 問題。

## 封存索引

| 產物 | SHA256 |
|---|---|
| clock-only verification.json | `1f15b4b477425f29af345c99ac3bd8e5182a8a841e379bfdf0e80e59d7b7d692` |
| clock.o（兩語言） | `837541d952a113efff2729c3d73e265ff13d69b6c7b4462a2837b0fde5f81a0f` |
| startup-clock.o（兩語言） | `2fc9d78922ea4db6a5ed83fd6a51e15b3568cd455f969595d9e07ff8dc1fbc63` |
| 數值 witness（兩語言） | `7c27171247f3c21d4564e7b3df6b16956833ff89e649041c5765ffc6f8d9634d` |
| 原 clock234B | `e0debe8b77025cfb56144045a0aa7524b7a2cd2ad0bd3daa2d880408ad9758f5` |
| 本審閱 review.json | `b0a14ec26810d2b6448a378d6b9e4f355f71437b0eaf3840f8174adda03aeefe` |

`review.json` 保存 source/tool hashes、每語言 strict log hash 及七筆真 relocation；`inspect.py` 保留此次獨立靜態核對方法。
