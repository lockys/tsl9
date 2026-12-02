# R75 six non-raw reference obligations

Read-only review of the delivered R74 product, 415 members /270 model inputs; manifest `82a1333084cbc78f0ec5781cb4835d1aa2dfa88717df2a5d5643e8e711ea054d`. Evidence is current source, verified caller/consumer receipts, layout intervals, and ELF symbol/relocation tables. No original carrier/canonical, referenced contents, new data, compiler, target execution, emulator, network or hardware was used. `target_ready=false`.

All six references remain genuine GLOBAL/NOTYPE UND in the actual R74 ELF. Their eight HI20 references and eight matching LO12_I anchors are verified. None is within any current code interval; no existing body can currently supply an interior-symbol alias for them.

| Reference | Observed consumer | Evidence-supported classification |
|---|---|---|
|1041A|107B2 moves incoming a0 to a1;107B4 loads1041A into a0;107BC tails to106B8.106BA saves the pointer in a5;106BC moves a1 to a0;106C2 JALR a5.|Necessary indirect-call entry candidate. No original body, extent or full prototype proved.|
|1051C|14F46,14FFC,1509C load1051C into a0;14F4E/15004 call and150A6 tails to106B8, with a1=s0. The same106C2 JALR consumes that pointer.|Necessary indirect-call entry candidate. Two callers branch on raw return; no semantic label or data interpretation is proved.|
|104AE|10620..10630 pass a0=104AE,a1=1,a2=20,a3=0 to9102.|Conditional scheduled-code entry candidate via the retained registration/execution path below.|
|152D2|153CC..153DA pass a0=152D2,a1=0,a2=20,a3=0 to9102.|Conditional scheduled-code entry candidate; registration path itself is guarded.|
|99C6|16108..1611A pass a0=99C6,a1=0,a2=1000,a3=0 to9102.|Conditional scheduled-code entry candidate.|
|199FC|1297A..12988 set a2=110,a1=199FC,a0=sp+16 and call19944. The retained19944 primitive reads from a1 and writes destination bytes/words, with wrap/alignment paths.|Only copy-source use is proved. No code-consumer evidence; keep opaque data/address, without reading the110-byte source or fabricating a replacement.|

The scheduler witness is local instruction dataflow.9102 uses the existing scheduler point, stride12 and15 slots. On successful available-slot paths,9144 or91FA stores incoming a0 at slot+4;914A or9200 stores the payload at slot+8. The retained8FF8 event consumer derives the same slot point and stride, loads a3 from slot+4 at901E, tests it at9020, loads a0 from slot+8 at9026, and JALR a3 at9036. If the repeat byte is zero,902E/9032 clear the pointer and payload before the call. This proves a conditional code-pointer consumer; it does not prove that any caller ran, obtained a slot, received ROM events, or actually invoked a target. Other raw registers are not a recovered C ABI.

104AE,152D2 and99C6 equal exclusive ends of already supplied1049A..104AE,1524E..152D2 and9936..99C6. They are not covered by those functions.199FC is beyond the supplied19944..199FA body. Proximity, an inclusive-end bug, or an extern byte-array declaration cannot establish a binding.1041A and1051C also lie in uncovered code-layout gaps; no gap extent is inferred to be a function.

The five code-consumer-supported entries justify a separate bounded, code-only scope decision:1041A,1051C,104AE,152D2,99C6. They were not read here. Establish reachable instruction boundaries, overlapping/shared entries, direct dependencies and exact body identity before implementation. In particular104AE and1051C are distinct referenced entries but must not be assumed to be two independent complete functions merely from their addresses.199FC is not justified as a code root by current evidence.

Future implementations must close the exact six current reference names. Defining only `tsl9_runtime_unported_<address>` does not close a differently named reference. Where a genuine body is later proved at a code entry, an exact strong alias or the original reference symbol as the entry can preserve current caller bytes. No alias may be placed at an uncovered/exclusive-end address today.199FC requires a separately justified data/provisioning evidence decision, not a code stub, zero array, or success bypass.

The package has six non-build files. `references.json` fixes the finite claims. `audit.py` independently checks current input hashes, code interval coverage, eight actual ELF pair sites, retained verified body/call metadata and instruction witnesses; it runs only host metadata countercases. `reference-evidence.json`, `validation.json` and `final-audit.json` retain exact inputs and seal the package. No function body at the six target addresses or protected payload was read. Once sealed, files are not changed.
