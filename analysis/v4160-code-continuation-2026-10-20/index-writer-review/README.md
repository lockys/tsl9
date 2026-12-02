# 1AAE8 首次 index：writer／初始化與別名界限

固定 ID2966 原 BIN SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。本輪結論仍是：**正常 reset 可證把 index 清0、已知 SB 若執行可證寫0..6，但尚不能證實整個生命週期首次讀表的 index<=6。** 未產生 native 或縮小真實 provider 範圍。

全76800B每2-byte對齊位置共38399處掃描 GP-relative integer memory operands，包含SH/SW跨越該 byte的情況，直接覆蓋`gp+370`只有兩筆：

| PC／原bytes | 原始operand | 可證行為 |
|---|---|---|
| `17832 / 83c72117` | `LBU a5,370(gp)` | unsigned來源0..255。 |
| `17868 / 2389f116` | `SB a5,370(gp)` | 寫入發生在table load之後。 |

兩筆都位在已捕獲code的真指令起點。掃描也涵蓋資料區及32-bit指令中間的2-byte位置；其他形態若命中僅是raw candidate，不能自動視為code。完整候選與全部GP-ADDI origin、known-boundary分類保存在[review.json](review.json)。有限相鄰AUIPC/LUI+memory/ADDI、GP-ADDI+下一條memory別名形態沒有新覆蓋hit；這不是所有別名／writer不存在的證明。

`17832`先讀index，`17836`算4*i，`1783A/1783E`materialize`1AAE8`，`17842`相加，`17844`才LW。之後`17856`加1、`17858`給除數7、`1785A`執行signed REM、`17868`寫回。LBU的i為0..255，所以i+1為1..256，signed REM在這個域可證結果0..6，無overflow；但無法倒推已完成的首次table load也使用0..6。`177DE`的分支比較其他資料bits，沒有替這個新LBU提供guard。

獨立raw核reset：`186AA/186AE`建立gp=`20004000`；clear loop的起點`20004080`、終點`2000C958`，`186EE`為`SW zero,0(a0)`、`186F2`加4、`186F4` unsigned loop。index byte `20004172`落在第60個word `20004170..20004174`內。**正常完成此reset之後**可證初值0；這沒有證明每個可能entry都先經過完整reset，或後來沒有其他mutation。

已捕獲caller仍會把RAM指標交給ROM：`8FCC`經`*(0x40130)`呼叫時a0=gp、a1=4、a2=16、a3=19DFC；ROM provider/ABI和副作用未閉合。`154B8/17058/173B6`經`*(0x40048)`傳入gp+352/+360/+364與數值6/3/1；若a2只是byte count，這三個短interval都不覆蓋index，但該ABI本身尚未證明，不能用此假設排除所有ROM寫入。其他loaded pointers、多步alias、外部callee、interrupt/DMA與非正常啟動狀態仍是缺口。

若要證實全生命週期0..6，至少需要：完整reset先於所有相關entry；gp保持原值；所有覆蓋此byte的writer都已閉合；沒有未解析alias／ROM／外部副作用把它改到域外。在這些**未證前提**下，初值0加上`(i+1)%7`可做歸納；本輪只核對這個條件式必要結構，未把前提當成事實。

原檔自`1AAE8`至image終點`1AC00`僅280B，保存為逐word source view，不宣稱280B是原table完整object。保守u8域需要1024B，缺744B；完整在原檔內的最後index為69。index70會讀檔案終點，index255會讀`1AEE4..1AEE8`；這些是說明未閉合域的算術反例，**不是已觀察實機越界或可達狀態**。index30已進入另一份已知startup initializer，不能因相鄰bytes存在就稱整片為同一table。前七word的28B亦只保存為條件式視窗，沒有借其他版本或補tail。

[hoststaticchecker.py](hoststaticchecker.py)可重播原hash、全對齊operand掃描、reset endpoints／zero-store、LBU與REM的raw欄位和有限整數域；拒絕modulus7改15、LBU改signed LB、zero-store改非zero register三個raw負例。它是靜態數值檢查，沒有RV32 CPU stepper或執行原指令。重播：

```powershell
python .\hoststaticchecker.py <ID-2966-V4.1.60-decoded.bin>
```

結果PASS代表上述局部證據成立；`actual_lifetime_invariant_proved`固定明列false。未網路、硬體、目標執行／模擬，未修改D、experiment、publication或其他sealed scope。本輪已封存，沒有為了閉包猜七筆或延伸資料。
