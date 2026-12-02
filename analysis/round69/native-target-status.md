# R69 原機映像狀態

已將必要callback85E2的406B／140原指令加入既有C/C++模組。四個直接呼叫與一個資料PC配對有實際原生目標；保留未知ROM間接行為，沒有成功stub或任意provider綁定。

| 項目 | 已驗證 | 尚缺 |
|---|---|---|
| callback | C/C++單元同SHA，原bytes／reloc核對 | ROM是否呼叫、ABI／單位／時序 |
| 平台 | 284physical／328名稱，218UND | 全部程式／資料／配置義務 |
| 有序init直接圖 | 120body／159sites，無直接UND | 41地址義務／間接圖及return條件 |
| 相對layout | reset148B無填充，136092B ET_REL | 最終VMA/LMA、stack／physical IRQ |
| host | 各2540/0，fixture不變 | 實體啟動／連線／更新 |

[完整證據](README.md)、[九項目的地驗證](destination-verification.json)、[九項硬體／BOOT gates](independent-hardware-gates/README.md)。本顆MCU／PCB／晶振及resident ROM／installed BOOT仍未確認；尚無可安全藍牙燒錄BIN。
