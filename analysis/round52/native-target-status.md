# R52 原機／可燒錄條件

最終目標：原藍牙 OTA 可寫入原硬體的 C/C++ BIN。目前仍是 22 物件 ET_REL。

| 條件 | 已有證據 | 尚缺 |
| --- | --- | --- |
| 主分派 | mode reader＋完整 14AF8 本體、79 邊、15 表項 | 67 新下游本體與整體可觀察效果 |
| 共用實作 | C544 206B 共體 alias、舊函式及 RO 保持 | 其餘 69 直接外部函式及 9 callback 的完整閉合 |
| 記憶體 | R51 reset copy/BSS 原始 bounds、GP/SP 契約 | 42 layout/data 最終配置、opaque1051C 角色、initialized payload／ROM binding |
| 建置 | 231 實體函式／247 名稱、兩語嚴格編譯 | 所有 UND 閉合、最終地址／短分支、ET_EXEC、BIN |
| 原硬體 | 固定 server V4.1.00 Runtime／BOOT | MCU／PCB／resident ROM、原機 V4.1.60 dump、IRQ／stack／ABI 實證 |
| 原 OTA | 已研究原更新通路，未操作硬體 | BOOT 接受的 image layout／checksum／metadata、實體 BLE 更新與啟動驗證 |

不得把 ET_REL、原指令一致、Mock 或靜態邊界證據宣稱為原機啟動／OTA 成功。完整替代與沿用原下層的混合方案仍未決定；本輪不默認選擇。未產生帶有「可燒錄」宣稱的 BIN，未連網／執行 target／操作硬體。
