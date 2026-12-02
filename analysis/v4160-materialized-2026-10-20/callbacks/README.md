# ID2966 V4.1.60 materialized callback captures

本輪原生捕獲 7 個有限本地 code body，共 **1812 B / 7 sections / 117 relocations**。C11/C++17 編譯通過，object byte-identical；嚴格 final link 正確拒絕全部 **20 個 UND**，ADDRESS-WITNESS-only link 在原 VA 的全部 1812 B 與原 BIN 完全相同。沒有產生 BIN、執行或模擬 RV32、連線、操作硬體或修改 D/父 source。

## 固定來源與範圍

唯一原始 bits：`exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 B，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。模型 base `0x8000`。baseline 是 `experiments/tsl9-v4160-startup/build/extension-2a6656ea0ee84c99b6da78f92beb4e09/verification.json`；其 45 allocations 均做相交檢查，七項新 capture 彼此及與 baseline 均零重疊。

沿用已封存 raw-bit CFG parser，r2 read-only raw RV32 逐指令核對長度、bytes。每入口的本地 worklist 最多 2048 instructions，探索範圍 entry 至 entry+4096；本輪沒有超界 edge、budget cutoff、unsupported instruction、指令重疊或未遍歷 gap。呼叫只記錄 edge，暫以可返回辨認 caller continuation，不遞迴補 callee；這個假設不能證明未知 callee 實際返回、終止性或原 ABI。間接呼叫 target 不在此有限 CFG 可證範圍內。

| 捕獲入口 | 結束（不含） | Bytes | 首個可達 return | 指令數 |
|---|---|---:|---|---:|
| `0x8614` | `0x888C` | 632 | `0x8684` | 217 |
| `0x8C82` | `0x8E18` | 406 | `0x8CB6` | 140 |
| `0x9AD2` | `0x9AE4` | 18 | `0x9AE2` | 6 |
| `0x16F00` | `0x16FB6` | 182 | `0x16F30` | 65 |
| `0x172B6` | `0x17320` | 106 | `0x1730C` | 38 |
| `0x176F8` | `0x1787C` | 388 | `0x17774` | 135 |
| `0x178F8` | `0x17948` | 80 | `0x17946` | 29 |

首個 return 後仍有 branch 可達指令的 body 已完整納入，沒有以 first-RET 截斷。原 bits/raw hex、每條 successor、calls、return sites、外部 frontier、原 VA/offset/size/SHA 均在 `cfg-review.json`。

## 入口用途與符號角色

`176F8` 在 core flow `17C22/17C26` 形成 a0，`17C2A` 經 resident pointer slot `0x40080` 呼叫；`178F8` 在 `17C30/17C34` 形成 a0，`17C38` 直接呼叫 `90B0`。這兩個既有 `__tsl9v4160_call_176f8` / `_178f8` 提供 ELF FUNC 的原始 instruction body，不宣稱還原了 C prototype。

四個先前 opaque address 由 caller 形成 a0 後交給未知 resident-table operation：8614 的 `8EC8/8ECC→8ED0`、`8F82/8F86→8F8A`、`8F98/8F9C→8FA0`；8C82 的 `8FF0/8FF4→8FF8`；16F00 的 `1705E/17062→1706A`；172B6 的 `173BC/173C0→173C4`。上述 operation 的 slot 為 `0x40080`，其 pointer value、callee body、registration 語意與 ABI 仍未知。

9AD2 在 `9B6E/9B72` 形成 a0，`9B76` 交給 `9124`；另有 `9B08/9B0C→9B12` 直接 `90B0`，同樣僅能證地址參數用途，不能當成直接執行 9AD2 的證明。本輪證明是「精確地址被當參數使用，且該地址原始 bits 形成完整、無洞的有限本地 code CFG」；不宣稱 ROM 或 helper 的原始語意。更廣 caller/資料證據由另一份獨立 opaque-review 負責。

五個原 `__tsl9v4160_address_8614/8c82/9ad2/16f00/172b6` **保持 global NOTYPE、size0、section-relative**。各另有 `__tsl9v4160_captured_body_<VA>` FUNC helper，與 address view 位於同一個 code section、相同 offset0，沒有重複 storage，亦未把原 opaque 名稱改成原 C 函式型別。

## 重定位與依賴

完整 direct/control operands 93 筆：JAL15、BRANCH19、RVC_JUMP28、RVC_BRANCH31；PCREL 12 pairs 共24筆：HI20×12、LO12_I×10、LO12_S×2。PCREL low reloc 指向對應 high instruction anchor；所有分支、壓縮分支、直接 call/jump、AUIPC load/store/address materialization 均依原 bits 重算。沒有 R_RISCV_RELAX、dummy function、ABS 實作或新 RAM 配置。

20 個 strict UND：12 direct-code entry、4 opaque materialized address、4 RAM address view：

| 名稱 | 原位址 | 義務 |
|---|---|---|
| `__tsl9v4160_address_17666` | `0x17666` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_19de0` | `0x19DE0` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_19dec` | `0x19DEC` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_address_1aae8` | `0x1AAE8` | opaque_materialized_address_no_extent_or_type_provider |
| `__tsl9v4160_call_12b24` | `0x12B24` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_13d48` | `0x13D48` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_16dd4` | `0x16DD4` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_16e88` | `0x16E88` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_171de` | `0x171DE` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_1753a` | `0x1753A` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_1787c` | `0x1787C` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_829e` | `0x829E` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_8b6e` | `0x8B6E` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_9af0` | `0x9AF0` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_a2ee` | `0xA2EE` | unimplemented_direct_code_entry |
| `__tsl9v4160_call_c776` | `0xC776` | unimplemented_direct_code_entry |
| `__tsl9v4160_data_2000b18c` | `0x2000B18C` | data_address_only_reference_no_storage_or_value_provider |
| `__tsl9v4160_data_2000bdf8` | `0x2000BDF8` | data_address_only_reference_no_storage_or_value_provider |
| `__tsl9v4160_data_2000c8ac` | `0x2000C8AC` | data_address_only_reference_no_storage_or_value_provider |
| `__tsl9v4160_data_2000c8ae` | `0x2000C8AE` | data_address_only_reference_no_storage_or_value_provider |

`1787C` 與 `176F8` capture 尾端相鄰但只作未知外部 callee，本輪沒有順帶追入。`19DE0/19DEC/17666/1AAE8` 保留 opaque address；沒有只憑外觀補 RO extent 或 code body。

RAM B18C/BDF8/C8AE/C8AC 只要求位址綁定，沒有提供 storage、值或內容。父 baseline 已有 B18C 與 C8AC view，其餘可由父對既有真 RAM carrier 做 section-relative alias 綁定；這並不證明執行時內容。GP-relative 28 個已見位址計算/讀寫站點及原 opcode 在 plan.GP_RAM_contract；要求 GP=20004000。若實際 reset 與 RAM contract 成立，可依原 initializer/BSS 描述啟動前值；不能推論後續 callback 所讀到的 runtime 值。未將 observed length argument 推論為 ROM read/write extent。

31 個捕獲內 indirect sites 保留原 instruction 與前文 context，`context_is_not_a_complete_path_sensitive_value_proof=true`；所有實際 pointer value、target body、ABI 保持未知。先前未解 pointer 義務不因此消失；本輪不宣稱 IRQ ABI、dispatch domain、ROM contract、physical/OTA ready。

## 可重算與驗證

Host-only：依序執行 `python review-callbacks.py`、`python generate-callbacks.py`、`python audit-callbacks.py`。前兩者會重新產生本目錄 evidence/source，整合後應先保留 sealed copies；不要為父整合而覆寫其來源。audit 只產本目錄新 UUID build。

Audit 同時檢 CFG digest、固定來源 SHA、baseline digest、可達 bytes 全覆蓋、零重疊、所有 section bytes、12 個符號型別/大小/區段、20 UND、全部117 RELA、no ABS、固定 VA link bytes。三個負向 fixture 均被拒絕：移除 control relocation、PCREL store addend+4、把原 opaque NOTYPE view 改為 FUNC。Strict link 無完整 ELF；numeric address-witness ELF 只用於原位 bytes 比對，數字不是任何未知 provider，該 ELF 不是韌體。

最新 receipt：`build/bf21889b11f648889ae850640a0fcff5/verification.json`。C/C++ object SHA256 `21c9bcf8b8a47d23d28e212d597f6d934fcef788f000946859e2a66f4afc292f`。

## 封存供整合

| 檔案 | SHA256 |
|---|---|
| `src/callback_native.c` | `9362c86af460cf9ed11bc658655df483872d39c9c48b4c8e8e0f66f5ddceb3de` |
| `src/callback_native.h` | `d4b6a3901f791bbd7df833465c4b2879dfd88951b7d6705ab4030357b47cec51` |
| `plan.json` | `61618f81e2349ae2819b518bcd51cb9621e647fdcc74d17ebda850b4d4f88117` |
| `cfg-review.json` | `606632daa75f7d593a394175e7853ec791ff60d3beca4d3ceba7f3e4b80dc796` |

`plan.CFG_review_sha256` 與上列 CFG digest 完全相同。上述四檔封存後不再修改；本 README 是說明附件，不更動其原始 proof。`target_ready=false`、`ota_verified=false`、`source_C_ABI_proved=false`。
