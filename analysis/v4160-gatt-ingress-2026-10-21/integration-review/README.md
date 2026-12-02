# ID2966 GATT ingress 原生整合獨立審查

實際 artifact 審查 PASS，無 blocking finding。此結論是原始指令／資料、ELF metadata、relocation、有限域與目前已知入邊的靜態結果，不是原 resident／callback／C／IRQ ABI、硬體或 OTA 驗收；沒有執行、模擬韌體或產生 BIN。

權威 adapted ROOT 收據：`build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json`，SHA-256 `8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852`。C11／C++17 actual object 同為 `4f3768c149704573a3b4c0c9064fbbeb0743c7dbb07dd38907427ac8bd2e3914`；numeric witness 同為 `aee20350ad41c95a6e746e318e6a90ede88484afeff2e63e803eb739f89604e5`。

| 核對項目 | 實際結果 |
| --- | --- |
| 舊 artifact | 全620配置的原bytes／type／flags／alignment、801 globals、4099 full allocated locals保留 |
| 新 storage | 7224B code＋32B RO，18 sections；26個NOTYPE0、2個OBJECT，沒有新增FUNC或canonical provider |
| 目前整體 | 638配置、70446B code、3708B RO、829 globals、4477 full locals |
| Semantic Counter | 舊7308筆逐項及multiplicity保留，只增加新775筆，總8083 |
| 原義務 | 同31個真UND、完整binding／visibility／type／size／value保留；實際角色仍ROM1＋materialized-only30 |
| 記憶體 | 單一35160B NOBITS RAM、27個RAMviews、3個codeviews與1個typed data anchor保留 |
| 有限派表 | 539個symbolic expressions；另7項原VA固定raw table；18個已知local dispatch sites |
| 實際負例 | 44個producer ELF獨立拒絕，加7個從current ELF生成的adapter／完整preservation負例 |

所有新7224B依原始指令重分割，對24個graph重算直接／順序／間接及已證finite successors，不在第一個RET或線性距離截斷；每個直接target須有actual code provider和真指令boundary。59組own-HI／LOW_I或LOW_S、647個直接控制records及10個新增relative records共同覆蓋全部775筆。49個GP-relative存取保留原operand與明示GP模型，沒有推廣成physical RAM／alias有效性。

## 明確新驗證入口與partition

原 frozen `verify-data-anchor-extension.py` 的SHA仍為 `53e98521...54cbe`。未改的原CLI實際exit1、`All inherited relative32 records retained`錯誤及stdout／stderr hash均保留並核對，沒有把它稱為通過。

新的 `verify-gatt-ingress-extension.py` SHA `c71b050b...7301f`，只有暫時替換 inherited-relative gate並在finally還原。它按新plan對新表做精確10-record Counter，原1068筆仍送原始gate，其他main繼續接收完整ELF。原underlying report的結果未被改寫；adapted report只新增明示adapter資料和source pin。

本審查從pinned source AST只載入partition與原gate，沒有呼叫producer／驗證器main或重建artifact。以自己的ELF reader和numeric normalizer核對兩個actual modes。另在本scope生成七份真ELF變造檔：缺新SUB、新target addend、額外抵消ADD/SUB pair、缺舊ADD、舊ADD改SUB、其他code section新增relative，以及舊合法provider錯addend。前六者由同partition＋原gate拒絕；第七者符合原gate的provider／ownership形狀，但由完整舊7308＋新775 semantic Counter拒絕。這個分層限制明列於JSON，不宣稱原gate單獨具備完整語義驗證。

額外抵消pair使用同址、同symbol及同addend，ADD與SUB在代數上相消，所有allocated bytes保持相同；精確Counter仍拒絕。沒有為這些countercases執行link或target。獨立完整gate也拒絕producer的raw固定表word變造、ROextent／type／visibility改動、extra storage、canonical alias、double-encoded relative initial及其他actual負例。

## 七項固定表與五項symbolic表分開

舊1A58C位於真OBJECT191 `.rodata.tsl9v4160.observed_fragment_1a547` 的offset69。逐項讀actual object和numeric witness，核原191B hash、symbol全metadata、七個raw word、原numeric targets、actual code bytes及original-VA placement；該28B內實際沒有RELA，也未重出storage。此契約只支持固定原VA，沒有假稱它已轉成ADD/SUB表或可任意重定位。

新1A6A4為真20B OBJECT，原address另保持NOTYPE0；其五項用零initial與同址ADD32／SUB32表示，actual object／witness均完整核對。新19DD4的12B OBJECT是條件性copy source span；原caller、對齊分支和讀寬條件由已sealed protocol證據綁定，不聲稱原完整C物件或有效stack。

## 目前整體的guard證書

`current_anchor_ingress`、`local_read_domains`、`conditional_gatt_ingress`皆綁actual638 object／witness及來源proof。從目前全部captured code重算direct／linear／materialized入邊，核539個symbolic targets、32個已知self-PC／linked-return edges，另納七個固定table targets，未見1AB58／10630／local-read guard已知bypass。原1AB58 byte0沒有新增配置。

實際control inventory為285個indirect calls、75個indirect tails、541個returns；其中已證有限domain另列，未知ROM／slot／dynamic incoming沒有被清除。未知alias、memory mutation、重入、IRQ順序、原GATT註冊及callback ABI仍是限制，不能把這份storage／known-ingress proof稱為整機功能閉合。

## 重播與封存

`python -X utf8 -B review.py --check`只讀重算actual ELF和現有countercase檔，再逐byte比較review。`adapter_checks.py`不執行main或target。`preparation.json`與`PREPARATION.md`保留actual stage尚未到達時的準備狀態；最終結論以`review.json`為準。

五份master docs與兩份stage／delivery helper的actual hashes明列於`reviewed_document_hashes`／`reviewed_delivery_helper_hashes`。完整delivery另有獨立review；本審查沒有執行交付helper或寫入D。歷史helper與receipt保留W絕對路徑，archive不保證搬移後直接重播。`final-audit.json`固定本scope members；封存後停止寫入。
