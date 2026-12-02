# POST download script 獨立審閱

**PASS：沒有 blocking bug。** 本次為唯讀靜態 code review；未執行下載 script、HTTP POST 或其他網路操作。另只在本機執行 URI predicate，沒有建立連線。parent 規劃的 HTTP mock 實測不屬於此份審閱已驗證結果。

審閱 `scripts/download-tsl-firmware.ps1`，SHA256 `ccaabc16566562a61caad7c17926409d3a8b16b048c175340c3750805ddc25e4`。

| 要求 | 靜態核對 |
|---|---|
| 固定正式端點 | 正式路徑只有 `https://www.iffrc.com/ffkj/user/`；不能用參數指定另一個正式服務。沒有 certificate validation override，使用 HttpClientHandler 預設 TLS 檢查。 |
| 實際回傳 ID | 在指定 receipt 的 `options` 中要求恰好一筆相同 FirmwareID，之後才讀 UID／建 request。D 的預設 receipt 存在且含 22 筆實際返回 ID；版本 label 只作 basename metadata，未用猜測版本文字產生 ID。 |
| UID | 正式模式以 SecureString 隱藏輸入，要求 24 位 hex；BSTR 在 finally 清除。UID 不放在 URL、標準輸出、receipt、檔名或錯誤文字。建 request 必然需要在記憶體暫存 UID；清空變數不是 managed memory 全面抹除的證明。 |
| 有界請求 | 一次明示 `SendAsync`，固定 GetFirmware／ver 30；沒有 retry loop、枚舉、login 或 completion action。`AllowAutoRedirect=false`，非 HTTP 200 直接停止。這是一次 application attempt，不能當成底層 transport packet／server receive 次數的獨立證據。 |
| 限時與大小 | HttpClient 與 CancellationTokenSource 均 30 秒；token 同時傳給 send、取得 stream 與每次 read。Content-Length 及實際累積 bytes 都限制 262144。 |
| 回應 | UTF-8 嚴格解碼；恰好一個 `接收OK`，必須在字串末尾。至多移除 marker 前一個 CRLF；其餘資料只能 1..96 行、每行 2048 hex 字元，CRLF 分行。每行轉為 1024B，逐 byte XOR `0xB7`。沒有任意 prefix／header 猜測或寬鬆錯誤頁回退。 |
| 輸出與錯誤 | 全部 decode 驗證完成才保存；HTTP raw body 只有通過 HEX+marker 檢查才寫入。catch 只輸出固定 reason／stage／status／attempts、exception type／HResult／socket error code，未輸出 exception Message、request body 或任意 server response。 |
| 保存 | 每次以新 GUID 建 `ID-ID-GUID` 目錄；四個 payload 檔案以 CreateNew 保存且 readback 比 SHA256；receipt.json 也使用 CreateNew。receipt 記錄 catalog hash、output hashes、一次 application attempt 與未證明硬體／OTA 的界限。 |
| MockUri | 只接受 HTTP、可由 IPAddress.TryParse 解出的 literal loopback，禁止 userinfo／query／fragment；proxy 關閉；固定合成 UID，不讀取使用者真 UID。 |

## 本機 URI predicate 核對

直接重用 script 中的 URI 判斷式，驗證 HTTP `127.0.0.1` 與 `[::1]` 通過；`localhost`、HTTPS loopback、userinfo、query、fragment、`192.0.2.1` 全部拒絕。測試未使用 HttpClient 或 socket。

## 非阻擋建議與操作界限

- 首次審閱建議的 `receipt.json` CreateNew 已由 parent 修正並重新唯讀核對；目前所有輸出都以 CreateNew 寫入。新 GUID 配合 no-clobber 支持一般操作不覆寫既有下載；不主張能對抗惡意本機競爭操作。
- W 目前沒有預設 `firmware-downloads/.../server-options-receipt.json`，直接照 EXAMPLE 在 W 執行會在網路之前停止。D 的既有 receipt 已存在，若 script 交付至 D 的 `scripts/`，預設相對路徑成立；W 測試須給 `-OptionsReceipt`。
- catalog 是本機可指定的可信輸入，script 會核 membership 並保存該 receipt hash，但沒有密碼學驗證 receipt 的伺服器來源，也沒有硬編碼不可變的 22-ID allowlist。這不影響既有 D receipt 的本次核對。
- 嚴格要求 terminal marker 是此 script 刻意採用的接受條件，較舊 VB6 helper「可移除任意位置 marker、甚至可無 marker」保守。未宣稱涵蓋所有歷史伺服器回應格式。
- downloaded／decoded 僅表示第一階段資料與本機 hash 核對；沒有執行、燒錄、硬體適用性、實體安全或 OTA 接受度證明。

## 固定輸入收據

D catalog：`firmware-downloads/legacy-options-2026-10-20/evidence/server-options-receipt.json`，SHA256 `40c40c16d9ff623c8c5556da7568c6a647bbf7ef09c1b2fe09213da8d1559e01`。

返回 ID：2389、2349、2527、2580、2581、2492、2410、2603、2590、2815、2816、2601、2613、2833、2841、2869、2873、2914、2966、2946、2958、2963。與先前已保存的 all-returned-options 取證屬同一份 catalog lineage；本次未聯絡正式服務。
