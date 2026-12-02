# R49 independent feature orchestrator

The12assigned deep functions contain125instructions/390B: ten18B GP wrappers, AF18..AF66 and1524E..152D2. Fifteen RAM peers receive raw/boundary/binding metadata checks only, including C516 under the latest task split. The cohort contains27functions241instructions/746B,27four-byte direct edges(26rd1/1rd0) and16I-type PC pairs. TailJR ends are exact function boundaries. The existingC634..C64618B alias target is separately checked.

Confirmed contracts:

- The ten small GP wrappers freshly load ROM40048 and tailJR witha1=0. The(GPoffset,a2) pairs are(180,5),(196,3),(232,4),(240,2),(252,5),(276,5),(284,3),(288,4),(300,3),(304,4). These are raw operands, not successful memory initialization or feature meanings. No wrapper allocates a frame or supplies a synthetic return status.
- AF18 allocates16B and savesra/s0/s1. It calls ROM40048(GP192,0,4), then writesSB3 atGP193 andSH771 atGP194. A fresh ROM40080 call receives the opaque reconstructed addressAEEC. The raw return is stored toGP192 as one byte, but remains full-width ina0. After restorings0, it freshly loads ROM4022C, restoresra/s1/SP and tailJR with that same fulla0,a1=1,a2=1600. There is no handle-byte reload, validity guard or fixed success return. Opaque providers are assumed to preserve lives0/s1 as the original caller expects; resident ABI is not established.
- Main1524E uses a16B frame, savingra. It first calls fresh ROM40048(GP352,0,5), then makes26ordered JALra calls. It restoresra/SP and tail-jumps to1836C. Earlier results are not checked, and the final provider's eventual result is retained. The exact27callee order is recorded in the static receipt rather than sorted by address.
- C634 is the existing6instruction18B tail wrapper forROM40048(GP220,0,7). Its complete body must be shared through a strong hidden alias rather than copied or replaced.
- There are15RAMaddress references:14new original identities and2000BFB0. The latter shares existing2000BFB4 with signed addend-4; no duplicate storage symbol, struct or allocation is inferred. The remaining PC pair referencesAEEC only; its callback body is not inspected.

The [native report](verification.md) records actual C/C++ RED/GREEN and the20-object platform. It preserves200prior physical functions and14prior aliases, proves C634's same-body alias and the original925A call's new definition, and keeps AEEC/unknown data as explicit UND. The [static receipt](static-evidence.json) provides exact PCs/opcodes/bytes and provenance.

All work is offline static inspection and compilation of authored code. No original or reconstructed target runs or is emulated; no network or hardware interface is used. ROM effects, callback ABI/retention, state meanings, GP/RAM installation, provider/IRQ stack, final placement, bootability and OTA remain unproved. Protected constant contents and individual hashes are not read. This is an ET_REL component package, not a flashable BIN.
