# TSL9 C/C++ 重建 R75

新增199個有直接呼叫或已驗證回呼參照的程式區塊，共24,500B／8,011條原指令；另重建10張有索引上限的跳躍表，共259個相對偏移／1,036B。C11與C++17均能編譯，產生相同物件檔。這是保留RV32暫存器ABI的C/C++及inline assembly重建，尚未轉成完整可讀的原始C程式，也不是完整還原原始碼。

程式位於 `experiments/tsl9-contract-model/src/target_dependency_closure.c` 與同名 `.h`。驗證入口：

```powershell
pwsh -NoProfile -File ./verify.ps1 -Suite target-dependency-closure-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-dependency-closure-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-memory-relocatable -Cpp
```

本輪靜態結果：

| 檢查 | 結果與證據 |
|---|---|
| 必要直接依賴範圍 | `code-final-capture.json`：199本體、無pending／quarantine／stop；106個seed與5個已驗證consumer回呼皆在精確入口。前兩份partial capture保留失敗狀態。 |
| 指令與位址 | 573個外部直接轉移（529個4B、44個2B）、510組HI/LO原位址與實際重定位逐一相符。A616／D0EE的r2 `c.srli`文字改用LLVM `srli`後仍保持原2B機器碼。 |
| 跳躍表 | `validated-final-jump-tables.json`：原無號guard、範圍、259個目標指令均驗證。實作以259組ADD32/SUB32連結語意保留相對偏移；不直接沿用固定配置的原偏移。 |
| 新增unit | 每語199本體、2,111 relocations、124真UND、無writable allocation。兩語125,532B，SHA `79898e6b1e9ab0faad9d1e91c6fe2b488179b6cc7b44fded6d01c68099ab497a`。 |
| 整合平台 | 每語581 physical／642 FUNC names，366 public FUNC＋1 public OBJECT、61 hidden aliases、4,333 relocations、108 UND；RO2,477B。兩語293,880B，SHA `842afcb9eebac10cc8f0bedc1e7583c48b02b7773d1856349e76a6d20eb90ecb`。 |
| 保存條件 | 原382實體／433函式名稱機器碼、51舊aliases、1,441B RO完整保存。六個舊C只在完整原檔之後附加10個精確入口hidden aliases。36個舊component中30個raw SHA保持；另六個只改alias metadata。 |
| 記憶體層 | 38個原RAM位址標籤不變、35,152B NOBITS及136B不明initializer保持。111個舊code/ref UND以真實本體消除，新增44個不明位址UND；memory137→70，全部仍為嚴格連結錯誤。 |
| 本機host | 每語2,540 checks／0 failures，130-row凍結fixture不擴充；108 native guards／117 total inputs。53舊來源以41整檔＋12精確前綴保存，9個有界歷史容器及6個完整R74前綴另驗。這不證明硬體功能執行。 |

`independent-seed-contract`、`independent-reference-contract`、`independent-switch-contract`、`independent-integration-contract`、`independent-implementation-review`及最終整合審查各自保留範圍與封存雜湊。整合契約曾採不同RAM標籤選擇而預估unit121UND；實作採最近既有zero-size標籤，實際124UND，逐pair仍映射相同原VA，平台108／memory70不變。

已從指定目的地重新執行11項檢查（完整性及unit／platform／layout／memory／host各C與C++），全部實際程序exit0。`destination-verification.json`及`native-destination-audit.json`記錄目的地證據；1,560個本輪unit/platform本體檢查、764個舊實體保存檢查均通過。C/C++的layout SHA為 `42eaa24b8415fb40699f95fe59ba9d2153945b0f6cff70641a9392d2ee94a4c4`，memory SHA為 `812570814d475466e569670c8b989bb49eb39cb0403fcb461f9613c7c45a49ae`。嚴格final link的預期非零結果另記在memory收據，不當成韌體產生成功。

目的地產品清單421檔／273個model inputs。W工作區保留417個完整R74前像檔；本分析包另帶18個變更檔及清單／驗證前像。既有R23..R74的52個封存包／5,344成員與R64導覽側錄均保持原雜湊。

只選取已宣告的程式範圍及10張表1,036B，其餘資料不讀取、不填值。199FC仍為不明copy來源；8次間接呼叫、4次間接tail及其他不明code-address參照不因此成為已證行為。分析來源固定為既有server V4.1.00，不是裝置截圖的V4.1.60。

**尚無可由原藍牙OTA安全燒錄的BIN。** 原MCU／PCB／晶振、完整BOOT及root、resident ROM ABI、RAM0／4／8、IRQ／stack、最終VMA／LMA與原OTA接受條件仍未證明。見 [原機條件](native-target-status.md)。全輪離線；未執行原或重建RV32、模擬、網路API或實體硬體操作。
