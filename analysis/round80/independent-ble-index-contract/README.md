# R80 BLE comparison：條件索引域

在正常入口與callee-save／返回前提下，11EB4初始化`k=0`，11F22回邊前加1，11F26在`k==4`停止，故11EE0比較點只取`k=0..3`。11F04的`k+=128`位於nonzero return分支，11F1C跳出此迴圈；它不能當作下一次比較的counter。11EC8每回合重新LBU，沒有把U8限制為正常小值。

`6*(U8+2*k)`的1024種組合，最大start offset1566；候選memcmp的6個bytes使完整union為半開`[1A2D0,1A8F4)`，1572B、無洞、此數值域無32-bit overflow。這是有限view的proposal，不是准入payload、原object extent或實際ROM讀取證明。

ROM slot60每回合在11ED8 fresh讀出，a0=s3、a1=lookup+offset、a2=6。已保留V1.30 header的alias line2771為`BOOL tmos_memcmp(const void*,const void*,uint32_t len)`且註明TRUE=same／FALSE=different；它支持條件性的byte-count模型，無法證明原機provider版本、ABI或會否overread。原指令只是依a0零／非零分支；不需要假定等同比較結果為真。

該保留alias沒有另行明寫`len`的實體讀取單位或callee最大讀取範圍；`uint32_t`只直接證明參數型別。1572B計算明確以候選memory-compare primitive的byte-count／不overread模型為前提，不把名稱或void-pointer prototype提升為已驗證的provider讀取契約。

11EE8在call後重新讀counter，先加1、AND255、SB，再以更新值<=1決定提早離開。故不把call前U8當call後值，也不假定RAM在ROM call期間不變；任意fresh U8均包含在域內。寄存器s4/s5/s7/s8/s9等卻必須由provider保留，否則有限域不成立。

`audit.py`只從canonical篩選11844..12388的code rows，用raw bits解JAL、branch、RVC transfer、AUIPC及重要data operands，建立有正常call-return假設的local CFG；另檢查canonical記錄的全域incoming數值metadata與已保留native ELF relocations。沒有把r2 `fcn_addr`或opcode文字當邊界／控制轉移oracle。normal-entry dominator及match-path無回邊檢查與有限整數反例分開保存。間接呼叫可轉往何處、物理ABI／stack／ROM／OTA仍未知，`target_ready=false`。

輸出範圍診斷：初次格式預覽誤對單行minified canonical使用`Get-Content -TotalCount 8`，造成超長且截斷的整行輸出。未將範圍外rows作為證據或新資料准入，未開原BIN；後續全部由host JSON parser在記憶體處理，只保留所選code及必要incoming metadata，不再印整體。此歷史錯誤保留而不冒稱預覽為有限擷取。

首次有限checker實際exit1：`WORK`誤指workspace而非apk-analysis，canonical讀取前即FileNotFoundError。修正唯一的路徑root，未改固定canonical SHA與範圍；診斷保存在evidence，不冒認該次為成功核對。

第二次checker實際exit1：錯把舊R60 handler已在同一section解出的LOCAL branches當必有RELA。實際RELA只有11EBC指向11EB8的LO anchor，沒有那兩條branch記錄；修正為直接逐一比對所選handler的原／native local-control bits並重新解native incoming。零branch RELA不代表零CFG edges，也不表示程式碼缺漏。未更動任何native source／artifact。

本包五檔封存後停止修改；不修改產品、舊seal、parent source，不跑compiler/native producer／target／emulation／網路／硬體。
