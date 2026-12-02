# RED snapshot

The initial GP stub compiled successfully. The synthetic C fixture ran 6 groups / 93 checks and failed 72 (see result.json and frozen inputs). No original code was executed.

During implementation the raw-clock-unknown fixture assertion was corrected: entry memory reads necessarily precede ROM124, so total trace length is not one. The final fixture instead requires one clock call, no 8BB0 timestamp read, and no writes, alongside the exact 81BA / 7fffffff missing-knowledge boundary. This is a test expectation correction, not a changed native callback contract. Frozen RED inputs remain unchanged.
