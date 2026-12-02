# Sensitive-data audit scope and results

[繁體中文](privacy-audit.zh-TW.md)

The complete tracked HEAD at `2f15d25bee22c1c192e2cf9c8bdf545116c29236`, its latest commit and all history reachable from local refs were inspected offline. No analysis files were transmitted and no candidate credentials were tested against a service.

| Scope | Actual coverage |
| --- | --- |
| Complete original HEAD | 3081 files, including the original APK, expanded members, embedded wxapkg and BINs;4962 scanned payloads |
| Latest original commit | 96 changed files;zero pattern findings |
| Reachable local history | 39 commits,2915 unique blobs,4796 scanned payloads;all113 historical candidates match reviewed HEAD contexts,zero unmatched contexts |
| New Morphe import | 63 source/documentation files,375285 bytes;zero pattern findings |

The117 initial HEAD candidates were classified from actual contents:50 UID-shaped matches are instruction/data hex or explicit synthetic test values;17 named-secret matches are SDK fields,types,authentication-strategy labels or API-operation names;6 MAC-shaped matches are placeholders;7 VIN-shaped matches are formatting/numeric constants or DEX encoding coincidences. The37 email-shaped matches come from third-party metadata,maintainer contacts,compiler identifiers or vendor SDK literals. External ownership and service validity were not tested.

No confirmed tokens,API credentials,private keys or actual user UID/VIN/MAC were found within this scope. Reports retain locations/types/classifications without matched values. Before the new push,the actual new commit is scanned again:changed-file findings must be zero,and all existing findings must have been classified.

One email-shaped literal in the Tencent SDK has an unproved role and personal identity;the original APK remains unchanged.This uncertainty and historical Git emails are explicit residuals,so this is not a claim of zero sensitive or personal data whatsoever.

**Historical Git author/committer email metadata remains,including two non-noreply identities;history was not rewritten.** Existing Git settings are preserved as requested;directory consolidation creates no new commit.SDK identifiers and maintainer-contact strings distributed in the original APK remain.This audit does not establish that the repository contains no personal data whatsoever.

The Morphe import excludes its original`.git`,attachments,APKs/BINs,downloaded tools,build outputs,signing keys,hardware captures and`local.properties`.Private Drive delivery links and personal-home defaults were removed from the imported copy;the canonical local project is unchanged.[Import inventory](../tsl9-morphe/import-source-inventory.json)

The [offline audit script](../scripts/audit-sensitive-data.py) can repeat the pattern scan.Full local receipts are`exports/privacy-audit-head-2f15d25.json`,`exports/privacy-audit-history-2f15d25.json`and`exports/privacy-audit-morphe-import-final.json`;they are excluded from source publication.Classification and hashes are recorded in the local delivery/publication receipts.

Patterns and manual classification cannot prove that encrypted,obfuscated or nonmatching data contains no secret.History coverage includes objects reachable from local refs,not deleted or unreachable remote objects.No APK execution,hardware connection,credential testing or Git-history cleanup occurred.
