# Local CF96 byte projection experiment

`project.py` reads the pinned full reference BIN and pinned local evidence, checks
54 contiguous records against the 178-byte `[0xcf96, 0xd048)` image window,
and prints a deterministic JSON projection containing only addresses, sizes,
and bytes. It does not create or overwrite an output file. Exit code 2 means
incomplete diagnostic, not whole-image acceptance. Invalid arguments exit 1;
input or validation exceptions are not caught and ordinarily produce a Python
traceback and exit 1. Do not parse that traceback as a stable error protocol.
The input evidence and this experiment are local and may not be present on remote main.

```sh
python experiments/v4160-cf96-projection-local/test_project.py
python -O experiments/v4160-cf96-projection-local/test_project.py
python experiments/v4160-cf96-projection-local/project.py
```

The evidence hash identifies the exact input, not its provenance or publication
rights. Boundaries come from that evidence, not an independent decoder; a test
shows that a synthetic repartition with a recomputed evidence pin is accepted.
This projection is not a replacement for the original evidence; it does
not preserve disassembly, validate instruction decoding or control flow, prove
ABI or C equivalence, or establish complete BIN reconstruction. Reads have byte
limits, but may block on special or remote files. Publication requires review
of the extracted firmware-derived bytes and all required dependencies.
