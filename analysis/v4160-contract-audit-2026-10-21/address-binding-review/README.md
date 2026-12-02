# V4.1.60：十項指令地址綁定的獨立審查

**PASS，沒有 blocking finding，target_ready=false。** 這一層正確地把十個原始指標常量綁到既有 code 的確切入口；它只關閉地址提供義務，沒有把原 C ABI、resident 行為或 callback 實際執行變成已證事實。

最終 native receipt：`experiments/tsl9-v4160-startup/build/callback-address-bindings-0b4a6ce2f7784943addbbae92d816c61/verification.json`，SHA-256：

`4902657856615eb9ce94db4c88e93c8d462441067505c1256e7035dce44f77be`

本審查只讀 W 的實際 source、ELF、RELA 與已保留證據。沒有執行 compiler／linker／native producer、RV32 或模擬器，沒有新讀 original payload、ROM、UID／版本內容，沒有網路、硬體或 D 操作。來源版本精確為 ID2966 V4.1.60，SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，未混用先前 V4.1.00。

## 地址契約與實際結果

| 原入口 | 現有 section 起點 | section offset | 原 HI23 引用 PC |
|---|---|---:|---|
| `901A` | `901A` | 0 | `909A` |
| `B0D0` | `B0D0` | 0 | `B128` |
| `11442` | `11356` | 236 | `12632` |
| `119C8` | `119C8` | 0 | `12546` |
| `17476` | `173EE` | 136 | `1760C` |
| `174EE` | `173EE` | 256 | `17644` |
| `1979A` | `19764` | 54 | `19A76` |
| `197BE` | `197BE` | 0 | `19A80` |
| `197F0` | `197BE` | 50 | `19A92` |
| `1995C` | `197BE` | 414 | `19B26` |

每個 canonical 原本恰有一筆 `PCREL_HI20`／type23、signed addend0，後接 own-register AUIPC／ADDI，LOW24 各引用自己的 HI site。reviewer 從已保留的 baseline numeric witness 原指令 bits 重新解立即值，十個結果均等於所列原地址；沒有 canonical direct JAL，也沒有由 relocation 推斷 C prototype。內部 offset 均保留，沒有把 `11442` 等入口換成 section 起點。

獨立核對的結果：

- 660 個非空 allocated section 的 type、flags、address、size、alignment、entsize 與 bytes 全相同；新增 code、RO、RAM、trampoline 均為 **0B**。
- raw symbol records 仍為 **5592**。完整 Counter 只允許十筆 `GLOBAL/default/NOTYPE/size0/UND` 改成各自真實 section／offset；每名稱只有一筆。其餘所有 local、global、mapping、SECTION、ABS 角色不變；沒有新增 FUNC、weak、隱藏別名或假 resident provider。
- **8280 筆 RELA** 全部保留 place、type、signed addend 與 multiplicity，只有十個被引用 canonical symbol 的 S-role 作明示 U→D。S+A 的原數值全部相同；十個 LOW own-HI anchors 未改。不允許以等值 private symbol 或 ABS 取代契約。
- numeric witness 中十項仍是真正 section-backed NOTYPE0 labels；其餘符號角色及原十三個數值義務逐 Counter 保留。所有原 VA placement、完整 final LOAD bytes 和 padding 都與 baseline 一致；原 68B、17-ordinal fixed table 及其他 RO 均保留，未增加 symbolic table RELA。
- C11／C++17 的實際 object 與 witness 各自 byte-identical；不是只讀 passed 欄位，也未把單次 probe 當成兩語建置證據。

兩語 partial object 為 478384B，SHA `9952f90244819aa224ccbfd2b3de951b62507d4e6557e7eb75be65fe9cab457f`，恰與先前真正的 section-label probe 相同。兩語 numeric witness 為 326940B，SHA `d3408885729609232e33e919277282b3ac3a423079fc74b8954d7b5949a307a4`。

source-entry proof seal SHA 為 `6ab9a215539bbc8730132faa38a8b28e414f33abaa7d9e1497dfcd7ff870e67a`，成員逐檔核對。本 review 接受並綁定該獨立的 instruction-start、private anchor、原指標構造與 owner source-byte 證據；沒有重新宣稱原 C function extent、未知間接 CFG、任意入口暫存器或呼叫 ABI 已獲證明。原 660 frozen gate 仍對輸入完整重跑；十項轉換只發生於新的明示 binding layer，舊 seal／policy 未被改寫。

## 反例與限制

parent 的 **14 個 actual ELF mutants／mode** 逐檔核 hash 後，全部也被 independent checker 拒絕。另有本包四個獨立實物反例：把 `11442` 改成相同數值 ABS、謊稱 FUNC、將內部 offset236 清成0、將 HI 改指同地址 private symbol。前後兩項等值替代保留所有數值 relocation 目標，仍因真實角色／raw S 契約不符而被拒。完整檔與理由在 `countercases/`、`review.json`。

只剩 **13 個 true ELF UND**，實際 strict link 仍逐項拒絕，且沒有 strict executable。名單是九個 `address_19de0/19dfc/1a078/1a0d8/1a430/1a454/1a478/1aae8/1ab48`、三個 `conditional_address_1a638/1a668/1a674` 與 `rom_entry`（皆帶 `__tsl9v4160_` 前綴）。不能用數值 witness 假稱它們有實作。

原 76420B source coverage 沒有增加；未納入 380B、LOAD padding 與來源不相同的既有問題也沒有被隱藏。十項 `callback_runtime_contracts_still_unproved` 完整保留，原 C／opaque callee／IRQ ABI、實體 RAM／stack、ROM 身分與行為、record 生命週期、硬體、BOOT／Flash／OTA 相容性均未由此層證明。`native_bin`、`ota_verified` 及相關 readiness flags 仍為 false。

## 唯讀回讀

`review.json` 保存 121 個 exact input guards、逐項 binding ledger、兩語實物 SHA 與 countercase 原因。封存後在原 W 執行：

```powershell
python -B apk-analysis/tsl9-v4160-contract-audit-2026-10-21/address-binding-review/checker.py --check
```

只核 seal members、inputs 與最終 native receipt SHA，不呼叫 native 工具。`--receipt <path>` 是封存前的完整實物檢查重現入口，封存後禁止改寫。本包 8 檔：4 個核心成果加4個 generated ELF countercases；seal 不自我雜湊。
