# 封存文件用語勘誤

原`materialized-review/README.md`（SHA256 `ca78795ee06fdb07ea0b77b8a1320837dbdc019699f966d1d9ba47fac566d1a5`）最後段以「既有15個有限表／528 expressions」稱呼前層證據。

正確分類是：前層13張relative tables，加上8520的兩個self-PC有限域，共15個有限分派域；相對表expressions總數為528。不能把15個domain全稱為15張table。

本輪新增1AB04的一張relative table（6 expressions），因此目前14張relative tables＋兩個self-PC域＝16個有限分派域，relative expressions為534。這些是靜態已證的有限路徑域，不是實際硬體執行次數或任意入口安全證明。

此勘誤只校正文句分類。原producer README／seal、machine proofs、source／plan、standalone與ROOT receipts均不改，保存原封存雜湊；最終獨立review與本層文件採上述分類。
