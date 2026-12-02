# Finite instruction-level regression cases

These are deductions for reviewing the seven retained bodies. They are not
original/rebuilt-target execution, simulation or physical tests.

| Case | Required observable instruction contract | Incorrect rewrite rejected |
| --- | --- | --- |
|112BE mask3|The mask2 branch runs before mask1 and returns1 after111D2(1) and the BFCF store.|Process all set bits or choose mask1 first.|
|112BE mask0x20 only|No recognized branch; return0.|Return the untouched unknown mask.|
|112BE mask8 and raw task0x12345678|The ROM40058 a0 operand after13AF0 is the preserved complete task0x12345678.|Reload a task byte or truncate input a0 to8 bits.|
|196B0 bit31 only|The low16 sign check does not select bit15; no recognized event, return0.|Use the sign of the complete32-bit mask for the first branch.|
|196B0 mask0x80002000|Bit13 branch; first ROM401EC a0 is0x80002001 from the preceding XOR1. Final mask result is0x80000000.|Forward original task to ROM401EC or truncate the mask to16 bits.|
|111D2 selector2 with a matched record|It follows the S!=1 selected-byte action and ROM40058 path.|Treat every nonzero selector as the exact S==1/255 path.|
|111D2 BFC8 word0|The unframed early RET preserves raw selector a0.|Force a status0 or restore a frame that was never created.|
|10C16 first halfword non-sentinel, second sentinel, third non-sentinel|Return1; third test is not needed.|Count occupied/non-sentinel entries throughout all three records.|
|10C48 BFDC nonzero|Clear BFDD first, then use the no-frame tail to JR10CE6, skipping SP+=32.|Merge both tail paths under an unconditional frame epilogue.|
|133FA active condition|Write C790 byte1 before scheduling13156, then force1 regardless of scheduler scalar.|Make it a pure predicate or return scheduler status.|
|13AF0 length0xFFFFFFFF|The allocation operand wraps to0, while a nonzero allocation return permits header255 and raw copy length0xFFFFFFFF.|Clamp the copy or infer a successful/bounded allocation.|
|13AF0 scheduler result0|Return0 without a local release call.|Free on zero by guessing a success convention.|
|13AF0 scheduler result nonzero|Tail ROM40068(Q); overall raw scalar comes from that tail call.|Return the scheduler result or force0 after release.|

The future ELF checker compares every unrelocated instruction byte, including
all branch destinations, stack adjustments, store/read order and live-register
assignments above. Only independently proved JAL/HI/LO immediate fields may be
normalized, with their opcode/register bits and exact relocation binding checked.
