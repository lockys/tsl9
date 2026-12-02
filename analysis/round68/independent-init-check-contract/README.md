# R68 初始化檢查鏈：獨立靜態契約

四段新准入程式碼共 **216B／87 指令**，逐條與精確原始切片、fresh radare2、canonical 及父方 capture 相符。只讀這四個原始 code 範圍，**92D0..9312 的間隔未讀**；未讀識別值、初始化資料、ROM 內容或下游函式，未計算任何裝置的檢查／啟用結果。

| 完整範圍（end exclusive） | Bytes | 指令 | 已確認的局部行為 |
|---|---:|---:|---|
| 935C..9388 | 44 | 17 | frame32；呼叫既有9D9E及9312；保存欄位比較；回傳精確0/1並SB至GP+175 |
| 9312..935C | 74 | 31 | frame32；交SP給9298；逐一LBU讀SP+0..11，累加低8位，每輪三次呼叫926E |
| 9298..92D0 | 56 | 22 | frame16；兩次fresh讀ROM4004C指標，raw operands8／6；第二次以JR t1尾呼叫 |
| 926E..9298 | 42 | 17 | 無stack／memory／call；保留原32位算術、低16截位、signed分支及RET後可達迴圈 |

證據：[逐指令與控制流程](static-evidence.json)、[PC對應的語義／原生契約](contract.json)。[重現程式](audit_static.py)只讀精確切片；四次r2各用自己的精確長度臨時code載體，完成後已刪除。整個原BIN的已知SHA來自保留證據，本輪沒有為重新hash而讀取其餘內容。

## 會影響重建正確性的事項

**ROM兩段不等於已證明14-byte複製。** 92A0先LW函式指標，92B4以原a0、numeric source operand、a2=8呼叫；92BC重新LW至t1，恢復frame後以a0=原destination+8、a2=6尾跳（92CE）。地址只是code中的數值，未讀其內容。函式身分、參數單位、寫入範圍、保留指標與實際回傳效果皆未知。9312雖然讀12個stack bytes，也不能藉此宣稱它們已全部初始化，更不能補零修正。

**檢查失敗保持失敗。** 9366先SW a0至SP+8，9368隨後LHU SP+10，936C才SW a1至SP+12。9374做原32位SUB，937C才SEQZ；9380將同一個0／1結果存入GP+175。對不上時仍是0，這份分析沒有替代成功路徑、驗證繞過或啟用資料產生器。9D9E既有本體未在本範圍重讀；新alias應只指向既有相同實體。

**926E保留暫存器效果。** 926E先將完整a1做32位左移8；不能因低位運算而先把輸入改成uint8。正常return的a1仍保留該完整移位結果，a3保留最後一輪前low16的完整signed-extension，a4為指令形成的0x1021，a5為0，a0最後zero-extend low16。9282雖有RET，9284..9298仍由9280可達，必須連同signed判斷及9296回跳保留。八輪是本地counter指令的靜態結論，並未執行該演算法。

9312的12輪／每輪3次呼叫，是在原碼所依賴的ROM正常返回及saved-register約定下的推論。原碼依賴s0/s1/s2在首次ROM呼叫後保持；現有證據沒有證明實體ROM遵守該ABI。

## C11／C++17原生核對規格

這輪**沒有編譯或驗證新物件**。適合保真的形式是RV32限定naked basic-asm，每函式獨立section，C++使用C linkage與穩定符號；保留stack讀寫順序、所有未relocate bytes及暫存器副作用。不得用一般C epilogue取代9298的JR t1，也不能以C讀取未初始化frame、改raw參數或統一成功回傳。

獨立解碼得到6個direct calls：9362為4B JAL rd1；936E、931E、933E、9342、9348為2B C.JAL rd1。預期symbolic calls需保留1個type17及5個type45；這是後續物件檢查規格，並非本輪已產生的relocation證據。另有3個conditional、9296的本地2B C.J、3個RET、92B4的indirect call及92CE的indirect tail；**沒有AUIPC／HI-LO pair**。壓縮call及最終placement距離仍需真實link驗證，不能用dummy補閉合。

## 身分與限制

核對時live product仍是R67：380files／256inputs，manifest `6ca340e97a1e0e6f15c56a46c5eb4a6d743178dfb0ce591c0688d24462691851`；root verification `8c35dc843ed1f299f266c4ab512c7f673117ad30b7edd72301c6b539ab176919`。本輪只guard這兩份product metadata，沒有重新宣稱全部product member完整性。原Runtime保留SHA `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`；canonical SHA `82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

遵循已安裝REA Skill的獨立問題／證據分級流程，以及使用者更嚴格的離線限制；routing文件中的概括授權聲明不擴張本任務範圍。工具與實際來源hash見[封存收據](final-audit.json)。硬體callability、numeric memory provider、ROM契約、GP實體映射、native object與最終BIN仍未由本輪證明。沒有修改產品、父stage、舊封存、工具、Git或設定。
