# 0x105ec structure turn 3：未匹配

以 `v4160-105ec-pure-c-turn/` 的 pinned BIN 與 48 bytes 為參考；線性 base 0x8000 為假設。BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。原始 bytes：

`03474500b94763e3e702834755004147054593f6f70d638ce600130700026388e7009387c7f013b51700828001458280`

靜態解讀：RV32 ILP32 第一參數 a0 為指標，a0 回傳 0/1；先讀 offset 4，若大於 14 則不讀 offset 5 並回 0，否則讀一次 offset 5，對 0x10、0x30、0x20、0xf4 回 1。沒有證據證明實際 caller 型別與存活物件均符合本模型。先前記錄 0x10a1e、0x10b9c 取得該地址只是線索，不是完整 caller 或動態呼叫證明。

前次 `v4160-105ec-codegen-turn/` 的八個候選分別為原式、巢狀 if、goto、switch、累積、三元、位元 OR、XOR，均未匹配。本次四個新寫法分別為遮罩後 switch、短路賦值、goto 共用成功路徑、局部 byte typedef 與反序條件；僅於 guard 成立時讀 p[5]，不增加或重排 volatile accesses。第 8 號是獨立故意把 f4 改成 f5 的編譯負控制，不算候選。函數體為 ISO C11/C++17，`extern "C"` 及 section/used/noinline 外層屬 ABI/編譯器放置擴充，不是純 ISO 翻譯單元；無 builtin、asm、helper execution。

指標必須指向存活且可讀的陣列或可由 unsigned char 合法讀取的物件表示，至少 offset 4 存在，offset 5 在條件成立時也必須存在；保守 caller 契約可要求六個元素。unsigned char 對齊為 1，沒有更寬類型對齊需求；假設 CHAR_BIT=8，無資料競爭。volatile 不保證原子性、同步或 MMIO 意義。C++ 物件表示及 lifetime 規則仍須滿足。無 target 或硬體執行，亦無整體 image 或轉換等價聲明。

## 重播與結果

```
python -B experiments/v4160-105ec-structure-turn3/verify.py
python -OB experiments/v4160-105ec-structure-turn3/verify.py
```

兩次皆 exit 1、`passed:false`，完整逐項 section bytes、長度及 first_difference 見 `results.txt` 與 `results-opt.txt`；兩語言在各最佳化設定產生相同 bytes。所有 16 個候選均在 offset 0 不匹配；大小依 variant 0–3 分別為 -Oz: 50, 44, 48, 44；-O1: 50, 48, 52, 48。只有完整 section bytes 相同才計 match，不能僅憑長度。無匹配不宣告轉換等價。

NDK 27.1 clang/LLD 18.0.2 固定 SHA，C11/C++17、-Oz 和 -O1，rv32imac_zicsr、ILP32、原址 0x105ec `--no-relax`。驗證器沿用 codegen-turn 的 ELF bounds、RX mapping、symbol、map 與 relocation 檢查；不是通用對抗性 ELF parser。每種語言/最佳化組合重新編譯語意負控制，與候選 bytes 比較並由實際 comparator 拒絕；對實際 linked ELF 複本 in-memory 改一 byte 並由同一 comparator 拒絕，原 ELF 對自身接受。只比較完整 linked section，不比較未重定位 ET_REL bytes。唯一清理暫存目錄、最小環境、30 秒 timeout；工具/reference 前後雜湊、來源快照前後檢查。SHA 僅 pin 本地材料，不能證明可信或防止並行竄改；Windows timeout 不保證終止子孫程序。
