# R33：C/C++ 原生向量資料區與映像入口

本輪將固定 V4.1.00 Runtime 的觀察向量區接入 RV32 C11／C++17 元件，程式更新到 re-tsl9。尚無可藍牙刷寫的 BIN。

## 已確認

- 0x8038..0x8180 共 82 個 LE32 word，20 零、62 非零，61 個不同非零目標。此處是觀察區塊長度，不是已證實的硬體 IRQ 數。
- 52 個不同原廠預設處理器均為 2B C.J 自迴圈；0x1848C 是 4B MRET。全部 C／C++ 編譯本體與原始位元組相同。
- 表內 0x8000 目標改以真正映像入口符號連結，其 4B JAL x0 重定位到已實作 reset；BB／LLE 接到既有真實裸函式。0x8440 在兩槽重用。
- 尚未移植的 5 種實際處理器 0x8440、0x977C、0x12A34、0x16D22、0x19928 保留為明確 undefined 符號。原始槽位及重定位逐項核對，未用空函式閉合。
- 原映像 0x8004..0x8038 是 12 個 32-bit NOP 與 1 個 EBREAK；本輪未宣稱已完成這段映像配置。
- C／C++ 單向量 ET_REL 各 10,544B：2 公開定義、8 UND、63 reloc。reset／clock／IRQ／vector 四物件為 13,916／14,036B：8 公開定義、12 UND、84 reloc，無可寫配置區。
- 反例將 52 個 loop 改為 MRET，兩語言都失敗；正常版本全部通過。既有 reset／clock／IRQ 本體另由獨立靜態審核比對。

## 證據

[固定來源與本輪基線](source-baseline.json)、[獨立原始向量／指令證據](independent-vectors/static-evidence.json)、[獨立分類與限制](independent-vectors/contract.md)、[本輪驗證](verification-staging.json)、[目的目錄實測](destination-verification.json)、[原機條件](native-target-status.md)、[C/C++ 程式](../../experiments/tsl9-contract-model/src/target_vectors.c)。

## 仍無法確認

原板 MCU／ROM 身分與 IRQ ABI、實際 IRQ 槽數、表尾 12 個零值用途、最終記憶體／映像配置、callback 有效性、原機初始化／完整功能／中斷巢狀與 stack、簽章／OTA 包裝相容性均未驗證。cached D8W enum 只能提供候選名稱，不是實體型號證明。不能把靜態物件成功連結成 ET_REL 說成原機或刷寫成功。

全程未進行網路、原映像執行／模擬、BLE／CAN／UART／Flash／實機操作；排除的安全敏感指令與分派本體維持排除。

