# R49 capture 與 checker 修正記錄

20-object 平台首次編譯 process 6773 已 exit0，但 poll 的 max_output_tokens 設得過小，輸出遭 transport 截斷，未將片段當可接受 JSON 收據。其後一次使用正確腳本路徑與足夠 capture 預算重跑，相同來源於 process 78918 exit0，完整 C／C++ 收據保存為 stage-image-platform-native-c/cpp.json。一次誤用 exports/r49 路徑只產生 PowerShell command-not-found，沒有執行編譯或更改來源。

parent staged checker 初次把 callback pair role 的名字寫成其他名稱而 assertion 失敗；確認既有 oracle 使用 callback-address 後修正 checker 的 exact accepted role，沒有修改 oracle、重定位 mask 或 native source。再次 audit 六組 native proof 全通過。輸出讀取錯誤與 checker 失敗不視為韌體執行結果。
