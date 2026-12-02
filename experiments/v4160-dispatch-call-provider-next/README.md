# Synthetic dispatcher call boundary

`model.py` checks the whole-image SHA-256 and the original JAL bytes at `0x14ba8`, writes link value `0x14bac` to synthetic `ra`, then invokes an explicitly supplied Python provider at target `0x17b92`. The provider may change registers and shared memory and chooses a next PC or returns `None`; no next instruction is executed. The model is not a CPU, ABI or actual implementation of the callee. Callback exceptions retain partial synthetic side effects; no hardware fault or rollback is simulated.

Static investigation of the existing source suggests `0x17b92` reads `gp+378`, conditionally clears `gp+377` and calls `0x9124`, then reads `gp+378` again. The slow path's provider and side effects remain unknown. This callback model does not attempt to establish actual reachability or prove any of those effects.

Run `python -B experiments/v4160-dispatch-call-provider-next/test_model.py` and repeat with `-O -B`. Input state and image are synthetic except for the read-only pinned image. Tests include normal and alternative returns, non-return, provider mutation, and partial effects on exceptions.
