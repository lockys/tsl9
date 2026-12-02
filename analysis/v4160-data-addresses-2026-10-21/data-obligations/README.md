# ID2966 的資料地址與執行期讀域

本報告支持明示的 **12 個地址常數綁定**；不支持宣稱 12 項執行期資料契約已閉合。基準是 callback-address stage 的實際 C/C++ ET_REL 與原位 numeric witness：660 個 allocations、8280 筆 RELA、13 個 named UND、76420B 原始 source coverage。兩語言的實際物件及 witness 各自相同；witness 只是地址驗證物，沒有輸出 BIN。

`report.json` 逐一保存原始 HI/own LOW、原位指令與讀取位置、現存 owner 的符號 metadata、未知契約及來源 hash。`proposal.json` 是供後續獨立 producer/gate 核對的有限提案；本 scope 沒有編譯、連結或修改 native。

| Canonical 地址 | 原始 HI / LOW | 可用儲存體與 offset |
|---|---|---|
| 19DE0 | 887A / 887E | 新 19DE0 的 12B record view，+0 |
| 19DFC | 8FBC / 8FC0 | 新 19DFC 的 12B record view，+0 |
| 1A078 | CF4E / CF52 | 舊 observed_union_19ed8，432B，+416 |
| 1A0D8 | D2CC / D2D0 | 新 1A088 的 84B fragment，+80 |
| 1A430 | EFAC / EFB0 | 舊 finite_data_1a430，34B，+0 |
| 1A454 | EFEE / EFF2 | 舊 finite_data_1a454，34B，+0 |
| 1A478 | EFF8 / EFFC | 舊 finite_data_1a478，106B，+0 |
| 1AAE8 | 1783A / 1783E | 新 1AAE8 的 28B fragment，+0 |
| 1AB48 | A14E / A152 | 新 1AB46 的 10B fragment，+2 |
| conditional 1A638 | 12036 / 1203A | 新 1A636 的 50B fragment，+2 |
| conditional 1A668 | 1237A / 1237E | 新 1A668 的 12B record view，+0 |
| conditional 1A674 | 12372 / 12376 | 新 1A674 的 12B record view，+0 |

每一項在 actual ELF 均僅有一個 type23/addend0 引用，以及指回自身 HI 的 type24 LOW。原始 AUIPC+ADDI 的暫存器、立即數與原位 witness 都得到相同的精確地址。這些引用不需要 STT_FUNC 或完整 C object 宣告。新層可將 canonical 定義成原儲存 section 中的 GLOBAL NOTYPE、size0、default visibility；不能用 ABS、假函式、重配 owner 或變更舊符號尺寸代替。

## 最小來源保留提案

CF5A 是 width1 的 LBU；在 fresh U8 與 nibble 的保守值域下，索引為 `16*u8+nibble`，上界4095。這是正常局部指令流的保守潛在首讀範圍，沒有觀察全部取值可達，也不是實體執行紀錄或全程狀態不變量。

4096B 讀域與 retained source 的交集為 `[1A078,1AC00)`，2952B。與 actual660 allocations 的原位覆蓋相減，恰有17段261B 尚未表示。把其中 `[1A636,1A680)` 的74B 分成50B prefix及兩個12B record，再加入低位 19DE0/19DFC 各12B，共 **21個私有 RO objects、285B、0新 RELA**。每段含精確 source offset、bytes、SHA256、raw hex；全部 align1、flags2、獨立 OBJECT。沒有把相鄰差值當原 C object 尺寸，亦沒有零填或 FF 填映像外資料。

四個12B views 的原始 LE32 words 是：

| View | 三個原始 words |
|---|---|
| 19DE0 | 8B90, 0, 85C8 |
| 19DFC | 0, 888C, 0 |
| 1A668 | 10D30, 10D2E, 0 |
| 1A674 | 10C36, 11544, 10C34 |

八個非零值都由 actual660 的真正 section-backed 原始指令起點支持；四個零值保留。12B 是具體的三字 source view，**不是**已證 resident 的讀取長度、record ABI、原 C object 或函式指標型別。採原 VA fixed-word 契約，不增加 R32，也不宣稱可任意移動程式碼。提案容許此保守 representation。

其中真正新增的1B `[1AB58,1AB59)` 來自較廣的 CF5A source read-domain；舊 1AB58 anchor 仍須保留為原 1AB50 的8B owner section-end，不能被改掛到新 carrier。舊 anchor/7B carrier 的歷史契約沒有被改寫。

## 尚未閉合的契約

三個首讀域仍缺 retained source 外的資料：

| Base / 原讀取 | 保守讀域 | source可用 | source缺少 |
|---|---:|---:|---:|
| 1A078 / CF5A LBU | 4096B | 2952B | 1144B |
| 1AAE8 / 17844 LW | 1024B | 280B | 744B |
| 1AB48 / A158 LHU | 512B | 184B | 328B |

1785A 的 REM7 在首個 LW 之後，不能把首次索引縮成7項。三個 U16 sequence 的 17/17/53 給出34/34/106B，條件是 selected pointer、limit及狀態一致且從正常 guard 進入；opaque writer、別名、IRQ與 lifetime 未閉合。把現存 RO 的地址供給引用，不等於把這些行為未知消除。

其餘 pointer 會送到 nominal resident slots。D2D4 的 a2=3、8FCC 的4/16、1205E 的 a2=6，都不是已證讀取寬度。1A638 的首次 `base+6*u8` pointer 最大1AC32，後續正常返回且保存預期 context 時可達1AC56；只證明傳入 pointer 可超出本地 source，不能宣稱實際讀了6B或實體越界。

完整 current24585 個 captured instruction starts 的 known direct incoming 已列在 report；這不涵蓋未知 indirect entry、IRQ或任意 memory mutation。所有12項 runtime-data contracts 與前輪10項 callback contracts 必須另列為未證。若地址層之後只剩 rom_entry UND，嚴格連結仍須拒絕；沒有 firmware/OTA/硬體 readiness 結論。

## 證據修正與重播

舊暫存 view 從 D2C8 開始，切入真正4B指令中間，曾顯示成 `addi a3,sp,8`。實際 boundary 是 D2C6=`13853400`，即 `addi a0,s1,3`。已保留舊 view並標明不作指令證據，另存從 D288 真 owner 起點解碼的 corrected view。8FD2 的截斷預覽也未採用。這是分析預覽更正，不是 native artifact 失敗，也不改 1A0D8 地址或未知讀域結論。

以原 workspace 為 cwd，執行：

```powershell
python -B apk-analysis/tsl9-v4160-data-addresses-2026-10-21/data-obligations/check-data.py --check
```

`--check` 只讀並逐 byte 重算 `report.json` / `proposal.json`。7項 host 算術邊界檢查與所有 source/ELF assertions 不執行原程式。輸入與本 scope 成員 hash 見 report/final-audit；不依賴 D 的 mutable README。`passed` 表示這份有限分析與提案核對通過，**沒有聲稱新 native integration 已完成**。
