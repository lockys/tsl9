# R24 fixed-input port contract

Target: original fixed Runtime base0x8000, 76800 bytes; all locations refer to this exact SHA, not the user's installedV4.1.60 dump.

A128: gp180 priority can dispatch four CEBA stores; otherwise raw nonzero stores its low byte into gp187 before config reads. cfg4 high2 controls gp188; cfg9 low2 controls gp186, including explicit ROM56 low-bit use. rawzero decrements gp187, toggles only at transition to0, then selects B574 BF0C request from gp188/gp186 and optional gp182 gate.

A212: capture mode and selector, call A128 for selector bit0, then use the captured bit1. 8214(2) precedes rawzero check. Fresh cfg3 low4==15 prevents duration activation. Otherwise wrapping raw*1000, increment low2(gp184), writegp183=1, schedule9E8E. Other modes call10692, treating rawzero as1, writeBFB4=1 and schedule1049A.

The module has no RAM arrays, heap, IO or automatically successful providers. Callback-backed reads receive exact needed masks; ROM56 requires only its consumed bit. Scalar return remains unknown where native code defines no stable result. A returned schedule scalar is ignored; HALT/TRANSFER stops after the correct SRAM prefix.
