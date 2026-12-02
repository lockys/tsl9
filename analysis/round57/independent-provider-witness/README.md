# R57 independent resident/provider witnesses

This bounded offline study reads only the actual R56 product315 members/224 model
inputs, its already-built native ELFs and previously retained numeric reset-layout
metadata. Product manifest is
4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08.
It reads no new original body, initialized-data payload, ROM word or RAM value.
No target is compiled/executed/emulated; no network or hardware is used.

## Findings

The two R56 native ELFs each contain20,252 executable bytes/7,050 instruction
encodings. An independent finite RV32IMAC integer-destination decoder covers all
of them with0 unknown encodings and0 bytes outside a FUNC owner. The only GP
destination is reset's LUI gp,0x20004 at offset0,encoding b7410020. Neither the
context-restore entry nor LLE saves/restores GP: software slot8 is tp and slot12
is t0. This is a statement about GP destination fields in these retained ELF
bytes, not proof that resident ROM, an unported callee, an exception mechanism or
physical hardware preserves GP. Decoder uncertainty must remain unknown if a
later artifact introduces unsupported encodings.

Three local callback chains are also checked directly in both native ELFs:

| Consumer | Local native chain | Register operands | Missing evidence |
| --- | --- | --- | --- |
|main8180|LUI s2,20000; LW a5,0(s2); adjacent JALR a5|raw a0..a7 except a5 is callback word; loop retention unknown|RAM[20000000] value/writer/ABI|
|BB IRQ|LUI a5,20000; C.LW a5,4(a5); C.JALR a5|entry raw registers, no generic IRQ ABI claim|RAM[20000004] value/writer/ABI|
|LLE IRQ|ADDI a1,gp,384; C.LW a0,0(a1);32-bit JALR ra,0(a0)|a0 is loaded callback word,a1 is provider-slot address;a2..a7 raw interrupted values|entry GP/provenance,GP+384 value/writer/ABI|

The exact LLE JALR width is4 bytes in critical-witnesses.json. All three chains lack a local null
guard. No current source direct load/store at20000008 was identified; it must not
be silently connected to GP+384. That negative covers the selected26 source
units and finite parser, not all possible indirect aliases or resident code.

Observed original reset metadata has GP=20004000,data copy[20004000,20004088)
and BSS zero[20004088,2000C950). Thus conditional GP+384 is20004180,inside BSS.
If matching valid final layout symbols and the zero loop complete, that word is
zeroed. The low RAM words20000000/4/8 are outside both observed ranges. These
conditions do not prove actual physical memory values or completion. The native
ET_REL still has unresolved final data/BSS layout symbols; a new header alone
cannot certify the original map. No data payload content is read.

Current sources have no directly resolved store to GP+384 or low0/4/8. The source
scan also has651 unresolved-base stores, so “no writer found” is strictly bounded.
An opaque ROM call or resident handoff could have effects, but no such actual
writer is established here. In particular, BSS-zero GP+384 plus a load/JALR consumer
does not supply a provider witness.

Reset writes the __tsl9_runtime_entry address to MEPC and has a4-byte JAL rd0 to
the unresolved __tsl9_rom_entry. Its original numeric handoff candidate is40000.
The following MRET,MRET,self-loop suffix is retained, but JAL rd0 is a handoff,
not a return-address call. Suffix presence does not show startup executes MRET;
the resident ROM return/entry mechanism, final symbol resolution and physical
CSR/core behavior remain unproved.

## Source inventory and coverage limits

The current26 native C sources contain247 inline-assembly blocks. A reproducible
restricted linear-expression parser records178 resident-ROM word load sites at
30 numeric slot candidates:
40038,40040,40048,4004C,40050,40058,4005C,40068,4006C,40070,40074,4007C,40080,
400C4,400C8,40130,40138,4013C,40154,40168,40174,401A0,401AC,401C0,401C4,
401CC,401D0,401EC,40200,4022C. This is not a contiguous table extent or a claim
that a loaded value is a valid function pointer. No slot content was read.

It links176 indirect transfers to those source load candidates;104 have no
intervening source label/branch/call after the pointer load. ROM base constants
may still require saved-register retention across earlier opaque calls, recorded
per load. This parser is not CFG analysis or an ABI proof. Of188 total indirect
transfers,3 are the directly bound RAM chains above and9 remain unbound by this
parser. Unknowns are not classified as absent. The GP inventory contains72 load
candidates,39 resolved stores and120 direct GP source references; actual provider
contents and indirect aliases remain unknown.

The188 count is this parser's coverage/profile count. A previously reported186
under a different parser scope is not evidence of new native implementation;
the26 R56 native sources/artifacts remain unchanged throughout this round.

All source C hashes are matched to the parent R56 native producer's compiled
inputs, and all retained ELF identities are checked. Source ROM/GP records are
pageable rather than accepted from a transport-truncated preview. Earlier broad
stdout previews were not treated as retained JSON; only the complete final pages
are evidence. Parent producer output is not presented as this worker's compilation.

## Evidence and reproduction

- gp-elf-evidence.json and audit_gp_elf.py: full executable integer-destination
  coverage on both retained R56 ELFs; unknown encodings/gaps remain explicit.
- critical-witnesses.json and bind_critical_witnesses.py: three native local
  load/transfer chains, MEPC/rd0 handoff metadata and old observed-range coverage.
- source-summary.json,source-gp.json,source-callbacks.json and source-rom0..4.json:
  guarded source scan; each ROM page has at most40 load sites and attached transfers.
- witness-minimal-schema.json: separate source/local binding, actual value evidence,
  writer evidence, reset coverage and physical callability. It supplies no pointer
  values and no readiness claim.
- decoder-countercases.json: six host-only checks detect compressed/32-bit GP
  destinations, distinguish JALR via GP from writing GP, detect a new GP writer
  in a memory-only mutant and retain unsupported encodings as unknown.

Run the Python scripts with the existing local Python and -B; they execute only
host parsing/checking. `python -B scan_sources.py --section rom --page 0` through
`--page 4` selects the complete ROM pages.
No original image or target tool is opened by these scripts.

The intended fail-closed consumer should report missing provider/value/ABI
conditions. Passing record validation or synthetic host tests cannot certify
resident ROM compatibility, real callback initialization, physical boot or OTA.
