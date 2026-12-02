# Conditional RAM attribution boundary

The final dispatcher evidence link consumes a combined ET_REL object, not the separately compiled `conditional_storage.c` object. The earlier `ld.lld -r` combines the stripped aggregate, the TX object and the conditional RAM object; the subsequent link checks the resulting symbol's section, address and size. Those output properties alone do not identify which input object defined the symbol: a substituted provider can have the same layout.

A diagnostic attribution must bind the selected RAM object bytes and absence of competing definitions before that partial link, then bind its combined output at the final-link handoff. The meaningful negative control substitutes a distinct provider with identical RAM symbol and section shape into the actual link; a placement-only failure is not that control. Input digest equality is relative to a selected reference, not independent provenance. Pre/post checks reduce ordinary file drift but are not atomic with the linker's reads.

These conditions concern offline synthetic link inputs only. They do not prove physical RAM ownership, ABI compatibility, runtime reachability or a flashable image. The existing parent metadata comparisons remain fail-closed.
