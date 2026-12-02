# Revision 2 / 第二版

The immutable sibling `composition/` seal `cb65367eb2bb80dd40ea06e1d2dad0c21a70af091c7a23d13a96cb4d63f99618` records the superseded pre-fix source attempt. Its PASS does not establish the current stricter partial-tail-return gate. All final builds below are newly compiled against the corrected parent source.

相鄰 `composition/` 的 seal `cb65367eb2bb80dd40ea06e1d2dad0c21a70af091c7a23d13a96cb4d63f99618` 不可變，記錄已被取代的修正前來源嘗試；其 PASS 不代表目前更嚴格的 partial-tail-return gate。以下最終 builds 皆針對修正後 parent source 重新編譯。

# RC → RI → runtime model composition / RC → RI → Runtime 模型合成

Actual linked implementations: existing reset contract, Dec2023 V1.31 candidate resident entry, reset-entry bridge, new V4.1.60 runtime-loop model, and this independent harness. All use one synthetic RAM/known-mask store and CSR bank. C11 and C++17 under MSVC `/W4 /WX` each pass **21 groups / 725,870 assertions**. Six actually compiled mutation processes are rejected. These are own host models; no original/rebuilt target instructions execute or are emulated.

實際連結既有 reset contract、Dec2023 V1.31 候選 resident entry、reset-entry bridge、新 V4.1.60 runtime-loop 模型及本獨立 harness，全部共用同一合成 RAM／known-mask 與 CSR bank。MSVC `/W4 /WX` 的 C11、C++17 各通過 **21 組／725,870 項檢查**；六個真正編譯的變異程序均被拒絕。這些只執行自行重建的 host 模型，不執行或仿真原始／重建目標指令。

The harness reads the actual 76,800-byte ID2966 BIN, 191,078-byte reference primary (`133d3705…15a22`) and actual 136-byte tail (`7416a8d7…b450`). Strict primary-only stops at missing 6EAA4; primary+tail stops at 6EB2C, with zero zero-helper writes, zero MRET and zero ML effects. Changed/unknown initialized helper bytes also halt before ML. Carrier files are unchanged. Only a separate explicit synthetic unknown-word provider at6EB2C allows RI completion; later zero overwrite does not establish that the original missing read succeeds.

Harness 直接讀取原 76,800-byte ID2966 BIN、191,078-byte reference 主段（`133d3705…15a22`）及實際 136-byte 尾段（`7416a8d7…b450`）。嚴格主段在缺失 6EAA4 停止；主段加尾段在 6EB2C 停止，均沒有 zero-helper 寫入、MRET 或 ML effects。初始化後的 helper bytes 若改變或 unknown，也會在 ML 前停止。Carrier 檔未改；只有另外明示的合成 unknown-word provider 能讓 RI 完成。後續 zero 覆寫不能證明原缺失讀取成功。

The real RC and RI implementations perform the initializer/CSR effects and 12 seed / 2,957 first-copy / 35 second-copy / 456 zero words. Three BIND requests independently attest shared-RAM helper bytes (18+30 bytes) against the actual candidate source. RI returns a terminal fresh-MEPC observation. `ml_main_from_resident` accepts only selected RI profile, TRANSFER+MRET boundary and fully known9008. Wrong runtime/reference profiles, wrong/unknown target or provider transfer without MRET all produce zero ML effects. No ordinary call or invented RA is substituted for MRET.

真正 RC／RI 實作產生 initializer／CSR 效果及 12 seed／2,957 首次 copy／35 第二次 copy／456 zero words。三次 BIND 獨立以原候選來源比對共用 RAM helper（18+30 bytes）。RI 回報 terminal fresh-MEPC 觀察邊界；`ml_main_from_resident` 僅接受指定 RI profile、TRANSFER+MRET 邊界及全 known9008。錯誤 runtime／reference profile、錯誤／unknown target，或沒有 MRET 的 provider transfer，皆為零 ML effects。不以 ordinary call 或虛構 RA 代替 MRET。

Under the explicit synthetic continuation premise, live GP/SP/RA and available A-register knowledge enter main. Fourteen init calls and tail17BF6 use typed whole-callee providers, preserving RETURN/HALT/TRANSFER and declared returned-to targets. Main reaches two loop iterations with a finite observer limit: 32 ML operations, 21 whole calls, two synthetic MMIO requests, SP2000FFE0. It never runs suffix9012/return9018 as cleanup. The shared RAM0 pointer changes after the first iteration and is freshly loaded for the next normalized target. Further cases change live GP/SP/A3 and a saved-RA alias, or live S0/S1/S2 and the subsequent RAM4/MMIO addresses; actual source-ordered effects use those changes.

在明示的合成延續條件下，live GP／SP／RA 與可取得的 A-register knowledge 傳入 main。十四個 init calls 與 tail17BF6 採 typed whole-callee providers，保留 RETURN／HALT／TRANSFER 與明定 returned-to targets。Main 到兩輪 loop 後受有限 observer limit 停止：32 ML operations、21 whole calls、兩次合成 MMIO requests、SP2000FFE0；不會把 suffix9012／return9018 當 cleanup。共享 RAM0 指標在第一輪後改變，下一輪確實 fresh 讀取並規範化新 target。其他情境變動 live GP／SP／A3 與 saved-RA alias，或 live S0／S1／S2 及後續 RAM4／MMIO 位址；實際來源順序效果保留這些變動。

The dispatcher composition has an additional explicit **synthetic resident-task policy**: the loop819C whole-callee provider selects the actual ML901A implementation using a separate model with the same RAM. This is not proof that original RAM0 selects901A. Synthetic task/event registers and a conditional callback provider exercise mode-before-argument order, mode0 clearing before callback, low16 event return and fresh frame restoration. Callback HALT/TRANSFER leaves the proper prefix without dispatcher RETURN, MMIO or completed loop iteration. No V1.30 kernel or old `tf_dispatch` implementation is silently substituted.

Dispatcher 合成另有明示的 **合成 resident-task 政策**：loop819C 的 whole-callee provider 選取真正 ML901A 實作，由另一模型共用同一 RAM；這不證明原 RAM0 會選取901A。合成 task／event registers 與條件式 callback provider 核對先 mode 再 argument、mode0 在 callback 前清除、low16 event 回傳及 fresh frame 還原。Callback HALT／TRANSFER 保留正確前綴，沒有 dispatcher RETURN、MMIO 或完成的 loop iteration。未默默代入 V1.30 kernel 或舊 `tf_dispatch`。

Three mutation classes each compile and execute in both languages, then exit1 at an actual assertion: removing MRET admission reaches an invalid first main frame; caching RAM0 fails the second target check; forcing post-limit cleanup (including an invented extra observer allowance) reaches forbidden9018 RETURN. Compile failures are not counted. The sibling pre-fix composition is retained as superseded. The checker also verifies the frozen seven parent model sources/eight source inputs and formal C/C++ receipts (6 groups /1,431 checks), plus immutable reuse and prior RI composition seals. The corrected current tail gate requires full known equality; two matching partially unknown sets do not prove the same actual control target.

三類變異在兩語言都真正編譯、執行，並在實際 assertion exit1：移除 MRET admission 觸及不成立的首次 main frame；快取 RAM0 在第二個 target 檢查失敗；強行於 limit 後 cleanup（含虛構額外 observer 額度）觸及禁止的9018 RETURN。編譯失敗不計為拒絕。相鄰修正前 composition 保留並標 superseded。Checker 亦核對凍結的七份 parent model sources／八份來源 inputs、正式 C／C++ 收據（6 組／1,431 檢查），以及不可變 reuse 與先前 RI composition seals。修正後的 tail gate 僅接受全 known equality；兩組相符但部分 unknown 的可能值集合，不能證明實際控制目標相同。

Read-only replay (does not launch an executable) / 唯讀重播（不啟動 executable）：

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-runtime-loop-2026-10-21/composition-v2/check-composition.py --check
```

`--repo-root <path>` supports relocated sources. Exact final source hashes, canonical receipts, mutation reasons and limits are in `review.json`; `seal.json` binds every scope member. Fresh host builds use `verify.ps1` / `-Cpp`; mutation selectors are `bypass-admission`, `cached-RAM0`, `suffix-after-limit`. Fresh builds after sealing would intentionally change the member set and require a new revision rather than silently editing this seal.

可用 `--repo-root <path>` 指定搬移後來源。`review.json` 保存完整最終 hash、canonical receipts、變異拒絕原因與限制；`seal.json` 綁定全部 scope members。重新編譯 host 可用 `verify.ps1`／`-Cpp`，變異選項為 `bypass-admission`、`cached-RAM0`、`suffix-after-limit`。封存後新增 build 會改變 member set，應另立 revision，不可默默改舊 seal。

This reference candidate is not the installed resident. CLOCK, initializer/tail whole callees, RAM0 task, callback, MMIO/CSR/memory effects remain explicit synthetic premises. No physical IRQ/C ABI, stack/RAM capacity, coherence, Flash/BLE/OTA readiness is established. Native ROM UND stays unresolved. No network, hardware, actual UID, new BIN or target execution/emulation occurs; ROOT, D, parent sources and earlier sealed scopes are unchanged.

Reference candidate 並非已證實的實際 resident。CLOCK、initializer／tail whole callees、RAM0 task、callback、MMIO／CSR／memory effects 仍是明示合成前提。未證實實體 IRQ／C ABI、stack／RAM 容量、coherence 或 Flash／BLE／OTA 就緒。Native ROM UND 仍未解決；沒有網路、硬體、真 UID、新 BIN 或目標執行／仿真，未改 ROOT、D、parent source 或舊 sealed scopes。
