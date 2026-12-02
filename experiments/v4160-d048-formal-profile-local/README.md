# D048 offline local diagnostic (incomplete)

`probe.py` compares selected linked section bytes at `0xd048` with the pinned
76,800-byte reference (assuming image base `0x8000`). It checks the stated
Clang/LLD executable digests, but not their dependencies, environment, or the
entire ELF. It uses the local manifest profile and reports its digest rather
than proving remote Git membership. It does not execute target code.

On this machine, all three existing absolute-address C variants, in C11 and
C++17 under the manifest `queue-consumer-a0-a5` flags, linked as
`37c50020034555f48280`, unlike the reference `17f5ff1f0345d5ef8280`.
These volatile integer-to-pointer reads depend on the target implementation's
address conversion and on a valid accessible object; matching code bytes alone
would not establish these assumptions or the original function's ABI.

The separate `symbolic.c` test appends `-mcmodel=medany -fno-pic` to that
profile and links an **artificial absolute symbol** at `0x2000bf45`; C11 and
C++17 each produced the reference ten bytes. Changing the witness to
`0x2000bf46` yielded `17f5ff1f0345e5ef8280`, not the reference. These are
observations from this environment, not independent checks of the original
data owner, private ABI, memory layout or reachability. The appended flags
are not the unmodified formal profile.

A further local run compiles the existing reconstructed `reset_data.c` with
its `runtime-reset` profile and uses GC plus a linker-script alias inside the
RAM output section at offset `0x7f45`. Both languages produce the same ten
reference bytes; offset `0x7f46` differs. Using the local bounded ELF reader,
the observed `.ram` is NOBITS, address `0x20004000`, size 35160; the alias
and carrier symbols both point to that section, with alias value `0x2000bf45`.
The leaf object's selected relocations are type 23 at offset 0 against
`d048_witness`, and type 24 at offset 4 against `.Lpcrel_hi0`, both addend 0.
The diagnostic checks those selected facts, relocation symbol indices,
selected symbol metadata, input digests and the exact carrier positive/negative
byte controls. The reader executes the same bytes whose digest was checked;
the tool executables and environment remain vulnerable to replacement after
their checks. The two earlier cases use a separate lightweight section parser.
This is not a comprehensive or independently reviewed ELF validation. This
reconstructed carrier and chosen alias are not evidence
of the original data owner. Discarded sections,
private ABI and complete image are not validated.

The separate test checks all 14 printed cases, including the integer-pointer,
absolute-symbol and carrier byte results. The diagnostic itself only enforces
carrier byte controls; its other results are observations, not integration
proof. A diagnostic that reaches the end exits 2 with `INCOMPLETE_FAIL_CLOSED`;
uncaught exceptions normally exit 1. Neither code means successful firmware
acceptance. Consumers must also parse and validate the JSON status and all cases;
a process interruption or unusual runtime failure is not classified by this convention.
Compiler errors may omit captured stderr. No formal source or full image was
changed or validated.

This local diagnostic defaults to a Windows NDK 27.1.12297006 executable path
under `C:\Users\locky\AppData\Local\Android\Sdk\ndk`. Set `TSL9_NDK_BIN`
to the directory containing `clang.exe` and `ld.lld.exe` to change that path;
only the exact Windows executable digests pinned in the script are accepted. The
path is resolved to an absolute directory; an empty override is rejected.
This does not establish support for other hosts or toolchain versions. Resource
headers, other toolchain dependencies, Python and the inherited
environment are not pinned. Local input pins alone do not prove Git membership;
publication requires independently verifying every dependency against the
remote tree. At GitHub `main` commit `c2a59c4eeb060067ee5783afa7ba5a460d442d85`,
the remote Git blob identities for the manifest, `reset_data.c`, and bounded
ELF reader matched the local files (`a4f5b767f84bcbc3a77297d18276b806c0085285`,
`74cbbaaf5b02c729a1acd82ccad58c56d95c25c5`, and
`255271d3b26cce70147f9c21f38ebd2627eba778`, respectively). The reference BIN
Git blob identity also matched (`e6cd0db8bd7d460a16967a5df9eadb42b04fa00d`,
76,800 bytes). The required `experiments/v4160-d048-c-variants-turn14/leaf.c`
was absent at that commit;
this diagnostic and `symbolic.c` were also local. This partial inventory is
not a clean-checkout replay or a guarantee about later branch tips. A temporary
subset copied from these local inputs passed the then-current nine tests in normal and
optimized Python; the four published dependencies were checked by Git blob
identity against the remote tree, but the subset was not fetched from GitHub.

Run `python -B experiments/v4160-d048-formal-profile-local/test_probe.py`
and repeat with `python -O -B`: ten tests check missing-tool exit behavior, absolute and relative tool-path overrides, empty override and digest rejection, carrier results, rejection of a missing second carrier object,
source/reader-digest rejection before compilation, synthetic malformed section headers,
and simulated parsed relocation/symbol records. A separate test compiles C and
C++ objects and mutates offset, type, addend and symbol-index bytes of RELA
entries, plus selected symbol metadata bytes. It checks the out-of-range index
is rejected by the parser and the other listed mutations by the relocation
guard after parsing. Both symbolic
ABS and carrier paths validate the object before linking; this is not an atomic
snapshot against concurrent modification. These finite mutations do not prove
guard or ELF validation completeness. The relocation guard checks selected
metadata, not the relocated instruction bytes. Linked `.leaf` comparisons are
section-only: section flags and loadable executable mapping are not established.
Nine one-bit mutations per language and each of the two offsets on actual
linked carrier ELF cover RAM section type/address/size, leaf bytes, and selected
alias/carrier symbol fields. These tests check rejection by parser or validator
combined, not the specific rejecting stage. Other offsets are rejected. This
finite set does not establish full linked-ELF validation.
