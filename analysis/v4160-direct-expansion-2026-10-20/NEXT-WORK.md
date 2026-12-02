# 後續原目標與證據缺口

完整goal仍是C/C++原機執行層與可由原BLE OTA寫入的重建BIN；本輪有限code捕獲不取代該目標。

1. 依actual direct-control relocation與原位目標分類下一批入口，不能只按`call_*`名稱篩選：本輪69 UND中有44個call名稱的直接entry身份，另有13346／17666／197B8三個沿用address名稱但已獲直接控制證據的目標。這47個ordinary code用途先做重疊／共享尾段／邊界核對，再配置真實body；原opaque名稱若成為view仍保持NOTYPE0，不猜C原型。ROM40000亦有直接引用但需另取得resident ROM／ABI證據，不以image內entry捕獲替代。
2. 其餘21個opaque身份與ROM40000保持真UND。尤其1AAE8的首次讀取先於mod7，需追producer、reset與所有可能writer／alias／ROM副作用，才能縮小首次讀取域；現有280B不可猜補成1024B，也不能只憑後續mod7選7筆。
3. 12B24的34B與14D2E的1864B holes仍無本入口可達證據；若其他真entry日後提供證據，才在其scope分別捕獲。8520之兩個local計算域已證不代表全部138call／34tail/jump sites皆已閉合。
4. 原chip／PCB印字仍不可讀。需原硬體、BOOT、resident ROM、實體memory／stack／IRQ與OTA封裝／驗收的實際證據；不可把opcode、SDK候選、host模型或numeric witness當作這些相容性驗證。

以上僅安排離線可完成的下一步。維持不執行／模擬RV32、不刷寫、不猜stub／ROM函式、不借其他版本尾段；必要物理或ABI證據未成立前，沒有可燒錄重建成品。
