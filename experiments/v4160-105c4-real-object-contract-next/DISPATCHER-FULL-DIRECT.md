# Directly linked dispatcher fragments

`dispatcher_full_direct.py` compiles the 85 existing source fragments for each
C/C++ profile, retains their actual relocatable objects and links all of them
together at fixed addresses. Unlike the older byte-carrier construction, this
is a direct co-link of those objects. The 85 contiguous sections cover
`[0x14056, 0x14c8a)` (3,124 bytes); each linked section matches its separately
compiled/linked counterpart and the original BIN. Both diagnostic ELFs have no
`PT_LOAD` and are not flashable images.

The experiment inventories global definitions and undefined references, rejects
weak symbols, duplicate definitions and witness/definition collisions, and
requires the strict undefined inventory. Eight references into the dispatcher
are expressed as section-backed linker aliases with checked addresses and
section ownership. The other 61 external symbol names remain numerical
witnesses derived from the existing fragments' independent links; they do not
prove provider ownership. Multiple names can refer to the same address.

For both profiles, removing one fragment, omitting all external witnesses, and
changing an internal alias are detected. The test passed in normal Python and
under `-O`; the overall diagnostic deliberately reports `passed: false` and
exits 1.

The fragments still include local-label-plus-addend branches that can cross
section boundaries without symbolic target ownership. Their original shared
register/stack frame is assumed; runtime behavior, the external providers,
installed ROM and ABI are not established. The experiment has not inserted
the objects into the selected full-image graph. Sources are hashed before and
after the run, but the toolchain's entire transitive dependency closure is not
pinned; matching bytes is not a provenance or hardware guarantee.
