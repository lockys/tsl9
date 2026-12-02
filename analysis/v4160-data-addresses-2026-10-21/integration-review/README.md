# V4.1.60 retained data：獨立整合審查

**PASS，無 blocking finding，target_ready=false。** 真實新增儲存體是 **21 個 RO fragments／285B**，不是 281B。十二個 canonical 只完成 section-relative 資料地址綁定；private OBJECT 的 size 是本輪 carrier view 的實際大小，不是原 C wholeobject 或 resident 讀域的證明。

最終 W native receipt：`experiments/tsl9-v4160-startup/build/retained-data-extension-3d426088c0054523ac9c7de854e10e8a/verification.json`，SHA-256：

`cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805`

只審查本機 W 的 actual C11／C++17 ELF、source recipes、三份 sealed admission 與 metadata；沒有執行 compiler、linker、native producer、RV32 或模擬器，沒有網路、硬體或 D 操作。未新讀 original BIN；准入的 285B 只在 source／compiled carriers 中與已封存來源 hashes 校對，不讀來源外內容。版本固定為 ID2966 V4.1.60／76800B，原 SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

## 有限儲存體與來源外界線

獨立以舊 660 allocations 計算集合差，並逐 span 與 sealed candidate-coverage 比對：

| 範圍／差集 | bytes |
|---|---:|
| `CF5A` local potential byte-domain：`1A078..1B078` | 4096 |
| 與原 artifact `[8000,1AC00)` 的交集 | 2952 |
| 交集中已存在的 RO | 2691 |
| 尚缺的 17 個 source intervals | 261 |
| 另補 `19DE0`、`19DFC` 各 12B | 24 |
| 本輪真正新增 | **285** |
| 仍在來源外的 local potential union：`1AC00..1B078` | **1144** |

74B 的 `[1A636,1A680)` 拆成 **50＋12＋12B**；兩個 high records `[1A668,1A674)`、`[1A674,1A680)` 已包含在 261B 中。17 intervals 因拆分增加兩段，再加入兩個 low records，才是 21 sections。不能把四個 records 的 48B 再全部加一次。

從實際 unit bytes 重新拼接並核對 17 個原 source hashes（包括重組後的 74B），四個 record hashes 亦逐項相等。沒有重疊配置、來源外補零、縮小索引或把 LOAD padding 當成 source storage。`1AAE8+[0,1024)` 的 word-domain 與 `1AB48+[0,512)` 的 halfword-domain 都在上述 local domain 內；1144B 是已知局部讀域的來源外聯集，不是 opaque resident、IRQ、逃逸 alias 或整個程式讀域的全域上限，也不是實機讀取軌跡。

## 實際 ELF 保存

- 新 unit：21 個真實 PROGBITS／RO／alignment1 carriers，285B、零 code、零 RELA、零 UND；21 個 private GLOBAL OBJECT 的 type、size、visibility、section 與 bytes 逐一核對。
- Storage merge：舊 660 個 allocated sections 的全部 raw metadata／bytes 不變；完整 raw symbol Counter 等於原集合加精確 unit／output SECTION 增量。原 8280 筆 referenced-symbol role／signed addend／site／type／multiplicity 全保留，仍是原十三個 UND。
- Binding：十二個地址各恰有一筆 HI23／signed A0，從已保留 original-VA witness 的 AUIPC／ADDI bits 重解得到原 pointer；LOW24 各引用自己的 HI。完整 raw symbol／RELA Counter 只准十二個 canonical 的 UND→真 RO section／offset、GLOBAL／NOTYPE／size0／default transition。所有數值 S+A 相等，沒有新增 ABS、FUNC、假 OBJECT extent 或 resident 實作。
- 結果為 **681 allocations、5658 raw symbol records、8280 RELA**。每個原 VA／size、舊 final bytes、所有 285 個新 source-view bytes、原 17-ordinal fixed table 都重新核對。

C／C++ 實物各自 byte-identical：

| 產物 | bytes | SHA-256 |
|---|---:|---|
| data unit | 4160 | `314a745696df9bbc905e395d171e8e8e31cd0a3cbac7fad2cba12aabc9decb93` |
| storage merge | 482208 | `9f7008d20ba2e52c5952a74ae8037133388bd4ed3bca2f0d2dec17a0260277da` |
| bound partial | 482208 | `1bd73c6ac3577dadc86b0cd4ea3e52764108010450abc8f96270dd9045e91d79` |
| numeric witness | 見 actual receipt | `7a54eba3ed510d780dcf3c490e6c0c4d1019deb56e70744c026247894afad9cc` |

## Fixed records 與精確 metadata normalization

四個 12B record views 保留 **8 個 nonzero code-address words、4 個零值**。每個非零 word 對應實際 code storage 的 exact private instruction anchor；最終仍以原 VA 配置。record sections 沒有 R32 或任何新增 relocation，不能任意 rebase／repack。沒有把三 word 視窗說成原物件邊界，也沒有把 reference V1.31 的條件性消費方式當成原機 ROM ABI、read extent、生命週期或實際 callback invocation。

審查保留了兩項 verifier 假設的發現與修正：

1. 新 unit 的 `.comment` 是 type1／flags48／size159／align1／entsize1；其唯一 `($d.21,.comment,0,0,0,0)` LOCAL mapping marker 被 final DISCARD 移除。只准精確 new-unit role／count、無 RELA 使用的這一筆，不忽略其他 LOCAL、ABS 或 FILE。
2. 第一個正式 run 停在 final-symbol comparator：**21 個新匿名 LOCAL STT_SECTION** 在 unit 中不存在、merge／bound 各有一筆，final link 將未被引用的它們省略。此為生成 metadata 的省略，不是聲稱 SECTION multiset 完全相同。新 21-set 僅由 allocations 差集推導，每筆限定空名／value0／size0／info3／other0；按每個 RELA 的實際 `sh_link` 所選 SYMTAB 與 symbol index，獨立證明 unit／merge／bound 均無引用。只省略這 21 筆及上述 comment marker，其他 final symbol Counter 完整相等，所有 inherited metadata 都保留。

第一次失敗的 verifier preimage、symbol difference 與 repaired replay 均作為 input guards 保存，不把歷史 source 改標為 current。首個 run 的差異是 21 個生成 SECTION records，沒有 code／data 差異；不是 artifact 失真。

## 反例與未證明事項

每語言 16 個 binding mutants 加 3 個 metadata mutants，共 **38 個 parent actual ELF countercases**，均以本 independent checker 再拒絕。另保存四個獨立實物反例：假稱 4096B whole OBJECT、用 NOBITS 取代准入來源、擅把 record pointer 清零、以等值 private OBJECT＋addend 取代 canonical HI。最後一例保留所有數值 S+A，仍因 raw role／signed-A 契約不同而被拒。

實際 strict link **仍因 `__tsl9v4160_rom_entry` 缺失而失敗**，沒有 strict executable。只剩一個 ELF UND 不等於只剩一個 runtime 義務：十個 callback runtime 契約及十二個 data runtime 契約仍明確未證；完整讀域、原 C object extents、ROM 身分／ABI、實體 RAM／stack、IRQ、Flash／BOOT／原藍牙 OTA 接受條件均未獲證明。

原 artifact storage coverage 的獨立集合計數為 **76705B**，仍有 **95B** 未納入。producer program-header 帳目為其中 41B file-backed LOAD padding、28B 與來源不同、54B 無 file-backed LOAD；本 reviewer 沒有為了重讀這些未納入內容而擴大 payload scope。1144B 來源外潛在讀取仍未供應。`ADDRESS-WITNESS-ONLY.elf` 的 ROM 數值 `40000` 沒有提供 resident 程式，不能匯稱可刷寫 BIN；readiness／ABI／hardware／OTA flags 全維持 false。

## 封存回讀

`review.json` 保存 159 個 exact input guards、兩語實物、22 項新 metadata omissions 的 raw indices／zero-reference 證據、fixed views 與反例。ROOT 的 `RETAINED-DATA-STAGE.md` 敘述也已與 actual receipt／sealed local domains 核對；它是交付文件，未加入本 native source guards。

```powershell
python -B apk-analysis/tsl9-v4160-data-addresses-2026-10-21/integration-review/checker.py --check
```

此命令只回讀 seal／inputs／receipt，不呼叫 native 工具。本包8檔：4個核心成果與4個 generated ELF countercases，seal 不自我雜湊。封存後停止修改。
