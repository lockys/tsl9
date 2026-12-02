# 40058 V1.31 候選：APP D 與縮放邊界

此為離線 host 算術轉寫，**不是目標模擬、不是原機 resident、沒有硬體執行**。身份、假設及 bytes 證據見同目錄 README；APP SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；V1.31 是公開 SDK 稀疏 carrier。以下僅在該 slot 實際指向此候選、讀取和呼叫正常時條件成立。

APP `17216..172a8` 的 nibble 15 映為 1，所以 S0=0..14。對任意 32-bit R，enable 時分別取 `%1001/2001/5001`，故窮舉各餘數已覆蓋數學上可能的 D（不代表實際 random 狀態可達）；disable 時不加餘數。最大乘數為 65000，乘 1000 為 65000000，不發生 APP 的 32-bit 乘法 wrap；unsigned 除 625 後 D 最大 104000。模型窮舉 63001 個不同 D；slot 40038 的返回分佈、原機狀態及路徑可達性不在此證明範圍。

候選 `4377c..437a6`：fresh U16 scale 乘完整 D；`mul` 和 `mulhu` 組成 64-bit product，低字加 800，`sltu` 將 carry 加至高字，傳 `(A1:A0, A3:A2)=(product+800, 0:1600)` 給 `6df1a`。對 APP D 和最大 scale 65535，D=65536 尚無低字 carry，下一個可產生值 D=65537 已 carry；高字不是被丟棄。一般 32-bit D 的 product 加 800 亦未超出 64 bits。`437aa` 僅 unsigned 比較 helper 返回 A0 與 `(READ32(20003238)-30000000) mod 2^32`，相等通過；減法可 wrap。helper 的完整 unsigned 64-bit 除法語意仍未證明；既有界限模型允許注入返回 word，下面另提供針對固定分母的候選算術模型和參考測試。

## helper 後續離線追查

新增 `helper_reference.py`：固定 carrier SHA-256、逐指令 bytes 與連續邊界 `6df1a..6e2ac`，核對 `6e95c..6ea5c` 為 bit-length 表，按既有 listing 走分支並實作 32-bit 運算。入口複製 A3、A2、A0、A1 至 A5、A7、T1、A6；A3=0 且 A1<1600 時經 `6df2a`，A1>=1600 時經 `6dfd6`，最終 A1:A0 為結果。兩路有 normalization、16-bit quotient digits 和修正。`scaled_quotient` 提供候選推論 `(D*scale+800)//1600` 低字：獨立 listing 參考與整數除法對 10011 個 64-bit 值及 scale 邊界吻合，包含超過 32-bit quotient；這是測試支持而非全域數學證明。兩條呼叫均須分別使用 fresh scale，且呼叫者只消費 A0。

零分母**並非此 callsite 可達**，但參考不跳過：`6dfd6..6dfda` 以 `divu 1,0` 繼續，若採標準 RISC-V DIVU 零分母結果全 1 且不 trap，樣本 N=0、1 得 A1:A0=1:1；N=0xffffffff 或 0x100000000 得 1:2；N=0x10000000000 得 1:257。不得用 Python 除零或假設全 1 結果替代整段流程；實體零除例外策略未知，其他零分母輸入尚未作完整證明。

此參考解讀既有 listing，雖驗證 listing bytes 與固定 carrier 相同，**不是獨立機器碼解碼**；listing 解碼及條件式 Xwchc byte load 語意仍是信任邊界。沒有執行目標、外呼、原機或硬體；一般 64-bit 除數的全部語意仍未證明。重跑 `python -B analysis/slot-40058-offline/test_helper_reference.py`。

通過後 `437ca..437ea` 呼叫 clock，重新讀 scale，使用原 D 重新組合獨立 helper 參數；不能複用前次 scale 或結果。`437ee..43800` 將第二次 helper A0 加 clock 取低 32 位；加法 carry（sum < helper A0）或 sum >= fresh modulus 時，恰好減一次 modulus，減法亦 wrap；不是一般 modulo，即使 modulus 為零亦如此。clock、helper 結果、fresh modulus 均視為輸入；不聲稱實際 deadline、排程或時間單位。

重跑 `python -B analysis/slot-40058-offline/test_scaling_model.py` 與 `python -B analysis/slot-40058-offline/verify.py`。前者遍歷 APP 可能的餘數及最大 scale，測 carry、相等／鄰近界限、零及 wrap、單次減法，並逐 byte 改動或刪除 `43778..43804` 並要求候選固定 bytes 守衛拒絕；後者固定完整 APP 與 candidate bytes 並做更廣 mutation。測試核對手寫模型和固定 bytes，不是獨立指令解碼或 helper 語意證明；新增 helper 測試範圍如上，第二次依賴與並行副作用未封閉。V1.40 不在語意模型範圍。
