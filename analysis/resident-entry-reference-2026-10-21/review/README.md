# Independent resident entry review — English

PASS, no blocking findings. The review checks the retained header jump4B, entry68B/18 instructions, initializer114B/32 and seed48B/16: 230 body bytes/66 instructions plus one4B header instruction. It independently reads each raw carrier slice and the separate136B tail file. The source gate replays35 operand mutations. Final parent C11/C++17 receipts each pass5 groups/121496 checks and bind nine model files, all source/reset inputs, compiler identities and actual x64 PE executable bytes.

Independent C11/C++17 `/W4 /WX` harnesses each pass8 groups/149883 checks. Their strict provider loads the actual main133d3705... and tail7416a8d7... files. Main-only stops at the first second-copy read6EAA4; both files stop at the35th read6EB2C. The failed read performs no pointer increments/pending store and cannot reach RA reload, zeroing or MRET. Other explicitly synthetic fixtures supply one test word55AA55AA to exercise suffixes; they neither modify captured files nor provide the original missing bytes.

Tests distinguish seed store-before-increment from the inclusive copy helper's increment-before-store. They verify failed/missing installed-code bindings, observation limits and terminal prefixes; fresh savedRA, SP restoration before tailzero, all456 zero stores through3614, and wrong/partial return routes. Binding is a host code-identity premise, not an extra original memory READ. MRET observes the provider's fresh target without adding a CSR_READ. Normal acknowledgement still ends as TRANSFER, unknown masks remain unknown, and no terminal flow falls through.

The reset bridge admits only18730/40000 and preserves unknown transfer targets and the explicit limit mapping. Actual CSR/IRQ/privilege semantics remain provider conditions; entry GP/SP constants are not earlier reset diagnostics. Register-preserving callbacks, installed executable helpers and absence of unmodeled interference are explicit reference-model premises. Strict source failure does not establish a physical unmapped address or hardware fault. No native resident symbol, original ISA execution, firmware BIN or OTA compatibility is proved.

# Resident 入口獨立審查 — 繁體中文

審查通過，沒有阻擋問題。已核對封存 header 跳轉4B、入口68B／18指令、初始化114B／32指令及 seed48B／16指令：本體230B／66指令，另加一筆4B header 指令。獨立核對每個原始 carrier 片段與136B尾段實檔，並重播35個 operand 負例。父工程最終 C11／C++17 各5組／121496項檢查通過；九個模型檔、來源／reset相依檔、編譯器及實際 x64 PE 都有雜湊核對。

獨立 C11／C++17 `/W4 /WX` 測試各8組／149883項通過。嚴格 provider 真正載入主段133d3705...與尾段7416a8d7...：只有主段時在第二次 copy 的首個6EAA4讀取停止；兩檔齊備時在缺失的第35個6EB2C讀取停止。該讀取未返回，因此不能先遞增指標、寫 pending word、重讀 RA、清零或 MRET。其他明示的合成案例以測試值55AA55AA觀察後綴，不修改封存檔，也不提供原缺失 bytes。

案例區分 seed 的「store後遞增」及 inclusive copy helper 的「遞增後store」，並驗證 code binding 拒絕／未提供、預算與中止前綴、重新讀回 savedRA、tailzero前恢復SP、包含3614末址的456個零word，以及錯誤／部分未知的返回路徑。Binding 是 host 程式身份前提，不是原始額外 READ。MRET 取得 provider 當下宣告的目的地，沒有虛構 CSR_READ；正常承認仍以 TRANSFER結束，未知 mask保留未知，中止後不繼續 fallthrough。

Reset bridge只接受18730／40000，保留未知轉移目的地與明確的預算映射。實際 CSR／IRQ／privilege仍需provider契約；入口GP／SP常數不能當作先前reset的即時狀態。callback保留暫存器、RAM helper已正確安裝可執行、沒有未建模干擾，都是明示的參考模型前提。嚴格來源不足不代表實體位址未映射或硬體必定fault；沒有關閉原生resident符號，也未證明原ISA執行、可燒錄BIN或OTA相容。

## Replay / 重播

```powershell
& apk-analysis/tsl9-resident-entry-reference-2026-10-21/review/run-own.ps1
& apk-analysis/tsl9-resident-entry-reference-2026-10-21/review/run-own.ps1 -Cpp
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-resident-entry-reference-2026-10-21/review/audit.py --check
```

Build commands create new synthetic-host artifacts only in this review scope. The audit is read-only and checks pinned reviewed receipts/source/seal. Historical receipts retain W paths, so relocation needs explicit path handling. No ROOT/D/parent/old-seal mutation, network, original target or hardware execution occurs.

建置指令只在本審查目錄新增合成host產物；audit唯讀核對已審收據、來源及seal。歷史收據保留W路徑，搬移後需明確處理路徑。沒有修改ROOT／D／父工程／舊seal，也沒有網路、原目標或硬體執行。
