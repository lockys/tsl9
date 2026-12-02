# R65：原 reset148B 與既有 vector defaults 的所有權

原Runtime **`183FE..18492`＝148B／40指令**，一次限定fresh r2與raw／canonical／獨立immediate decoder全部相符。入口本身只可達 **`183FE..18488`＝138B／37指令**；`18484` 的4B JAL x0尾交付 `40000`，沒有往 `18488` fallthrough。其後兩個MRET與2B自迴圈各有獨立component。

[static-evidence.json](static-evidence.json) 保留每條bytes／opcode、control edges、6個PC pair、5個CSR site、current source manifest guards及所有權證據；[audit_static.py](audit_static.py) 是本輪唯一fresh producer。[contract.json](contract.json) 明確分開事實、推論與未知。原Runtime SHA256=`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，base=`8000`；canonical SHA256=`82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8`。

## 148B composite：每個原始VA恰一個owner

| 範圍（end exclusive） | bytes／instructions | 所有權及CFG |
|---|---:|---|
| `183FE..18488` | 138／37 | reset entry；終端ROM JAL x0 |
| `18488..1848C` | 4／1 | 獨立internal MRET；不從reset入口fallthrough |
| `1848C..18490` | 4／1 | 已有vector `default_1848c`，bytes=`73002030` |
| `18490..18492` | 2／1 | 已有vector `default_18490`，bytes=`01a0`，C.J self |

37＋1＋1＋1＝40，138＋4＋4＋2＝148；四段相接而不重疊。兩個MRET雖opcode相同，原始位址不同，不能因此把internal18488偷偷alias成1848C或刪掉。MRET的實際目的地／privileged state取決於外部CSR，不是一般C返回。18490是封閉自迴圈，沒有fallthrough。

目前 `target_vectors.c` 已有獨立section／stable asm names `tsl9_default_irq_1848c` 與 `tsl9_default_irq_18490`，vector word2／3分別參照它們；本輪核source＋product manifest，**沒有重新編譯或重新驗證當前ELF**。維持這兩個既有body不變，讓新reset representation只擁有138B入口及獨立4B internal18488，是有證據支持的可行方案，仍需父方未來native proof與最終placement。

目前generic `target_reset.c` 尾端也附兩MRET＋selfloop。如果未分所有權就把整148B都稱為新reset函式、又保留既有defaults，會在original-VA metadata重複計入後兩段。這是**representation／mapping問題，不是本輪已發現linked實體section重疊**。ET_REL尚無最終layout。本輪沒有讀取 `18492..1849E`，不能因clock位址1849E而把reset猜成160B或把中間區域當padding。

## 指令、register 與 relocation 契約

六組全為AUIPC＋ADDI I-form，順序及原目標：

| HI／LO PC | register | 原target |
|---|---|---|
| `183FE/18402` | GP | `20004000` |
| `18406/1840A` | SP | `20010000` |
| `1840E/18412` | a0 | data load=`1A7E0` |
| `18436/1843A` | a1 | BSS end=`2000C950` |
| `18464/18468` | t0 | vector=`8038` |
| `18478/1847C` | t0 | entry=`8FE6` |

移植時每組需要自己的HI anchor／LO12_I，通常對應R_RISCV_PCREL_HI20=23／LO12_I=24；這是**待實際native物件核對的契約，不冒稱本輪已產生relocation**。不能把原AUIPC literal搬到不同PC而仍期待原target。GP／SP必須先建立，不容許C prologue或stack access先出現。

`18416` a1=GP，`1841A` a2=GP+136；`18432` a0=GP+136。因此data_start=`20004000`、data_end=BSS_start=`20004088`是原指令的具體關係，並非另外兩組PC pair。若新exact body保留136這個immediate，最終linker checker必須強制邊界吻合，不能讓可任填的data-end symbol繞過它。

原copy先unsigned比較，之後LW／SW、兩pointer+4；原136B範圍正常完成時為34 words。BSS zero同樣先unsigned比較、SW zero／pointer+4，原35016B範圍為8754 words。這些是固定原界限的數學契約，不讀取payload值，也不證RAM可訪問或loops實際完成。

CSR順序：`1844E BC0=31`、`18454 804=3`、`18460 mstatus OR1888`、`18470 mtvec=8038|3`、clock call、`18480 mepc=8FE6`。CSR值／mode的觀察不等於已證實體core／ROM ABI。

跨body與primitive轉移精確如下：

- `18474`：**4B JAL rd=1→1849E**，原RA=`18478`。native應保留4B JAL／type17契約，不能用8B AUIPC＋JALR的CALL pseudo-sequence假裝寬度相同。
- `18484`：**4B JAL rd=0→40000**。保留t0與RA，不用會clobber scratch register的間接jump替代；ROM內部仍opaque。
- `18490`：**2B C.J rd=0→18490**。既有local `1: j 1b` primitive可由assembler自行解析成exact bytes；不捏造外部symbol／不要求不存在的外部relocation。
- 四個本地unsignedbranches位於 `1841E/1842E/1843E/18448`，目標全部落在指令邊界；兩個MRET無普通fallthrough。

若原copy／zero正常完成，進入clock前a0/a1為BSS end、a2為data_end，RA為clock後第一條PC。另依retained R64原clock證據（不是本輪新增讀取），正常返回時a0/a1、GP／SP／RA不改，a2=`20000`、a3=`40021000`，a4/a5依其fresh bit17路徑為0/1或8/8。reset再把t0設8FE6／寫mepc、JAL x0交給ROM。因此ROM邊界寄存器可在**上述正常完成／frame未遭外部改寫條件下**整理；這些條件不建立ROM會如何使用它們的證據。

## 限制與封存

沒有initialized data、ROM內容、其他新callee或protected body讀取；只有明確批准的148B新code與whole-carrier hash（身分用途）。沒有compile、target execution／emulation、網路／硬體、產品／stage／舊seal修改。MRET18488是否另有外部入口、實體RAM／ROM、final placement、provider與可燒錄BIN仍未知。

來源身分仍為R64 live：361files／246inputs，manifest SHA256=`7854044b990b2b20e093d787159a1235bc794309f2ec1e1279f96b70efabfb9e`。本包恰6個非build檔，由 [final-audit.json](final-audit.json) 回讀封存後停止修改，不重跑成功producer。
