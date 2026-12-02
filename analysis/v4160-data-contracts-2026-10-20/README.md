# V4.1.60 原始資料讀域與 resident 介面

本輪的實作範圍是將有原始指令、路徑條件與已知入邊證據的 432-byte 唯讀聯集
納入 C11/C++17 重建，保留全部前階段內容；原機 ROM 介面另作有邊界的離線整理。

- `read-domains/`：五處首次讀取域、兩個可閉合基址、完整 raw CFG／入邊及 BF88 狀態限制。
- `resident-interface/`：16 個 opaque 地址／17 組引用、候選 header 與實際來源區分。
- `native/`：一段原始 RO、兩個零大小 canonical views、C/C++ actual artifacts 及驗證。
- `integration-review/`：獨立舊內容保留、current ingress、實際 ELF 與交付 helper 審查。

新 canonical views 僅為 `19ED8` 與 `1A018`，後者位於同 carrier offset320。
`1A078` 雖有前 16 bytes incidental overlap，完整首次讀域仍缺 1144 bytes，因此繼續 UND。
`1AAE8`／`1AB48` 分別缺 744／328 bytes。BF88 三個 pointer 的 lifetime 契約仍開放。

參見 ROOT 的 `experiments/tsl9-v4160-startup/DATA-CONTRACTS.md`。
ROOT fresh build 已通過：55908B code、3676B RO、599 個非空配置、6672 RELA；
C11／C++17 一致，strict 保留23個真UND。Receipt SHA-256：
`fac5f7b420cf6666539a9c460affa20e48f7d01131634f4e4ac69331607db40b`。
獨立審查與交付結果以最終 review 和 destination receipt 為準，不將單一分析 PASS 當成硬體完成。
所有 target/hardware/ABI/native-BIN/OTA readiness 仍為 false。
