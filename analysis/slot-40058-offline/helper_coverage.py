"""Reproducible candidate-byte coverage; conditional offline model, not hardware."""
import json
import random
import helper_reference as ref
import rv32_helper as cpu

CONDITIONAL = {'bnez', 'beqz', 'bltu', 'bleu', 'beq'}

# Direct helper inputs exercising two-digit quotient corrections. These are
# not claimed to be reachable through the APP's call chain.
CORRECTION_WITNESSES = (
    (0x6a00c2caa2e2f7bc, 0x8aabe717),  # 6df96 taken
    (0x31867d6ca398c225, 0x9704dd83),  # 6dfc8 taken
)


def seeds():
    yield from CORRECTION_WITNESSES
    maximum = (1 << 64) - 1
    values = {0, 1, maximum, 799, 800, 1599, 1600, 1601}
    for bit in (8, 16, 31, 32, 48, 63):
        values.update((1 << bit) + delta for delta in (-1, 0, 1))
    yield from ((n, d) for n in sorted(values) for d in sorted(values))
    rng = random.Random(40058)
    yield from ((rng.getrandbits(64), rng.getrandbits(64)) for _ in range(3000))
    yield from ((rng.getrandbits(64), rng.choice((0, 1, 1600, 0xffffffff))) for _ in range(3000))
    yield from ((rng.getrandbits(64), rng.getrandbits(rng.randrange(1, 65))) for _ in range(3000))


def collect():
    ops, table = ref.load()
    code = b''.join(bytes.fromhex(ops[pc]['bytes']) for pc in sorted(ops))
    branches = {}
    leaders = {cpu.START}
    for pc, ins in ops.items():
        parts = ins['opcode'].replace(',', '').split()
        op = parts[0]
        if op in CONDITIONAL or op == 'j':
            target = int(parts[-1], 0)
            if target not in ops:
                raise ValueError('branch target is not an instruction boundary')
            leaders.add(target)
            if pc + ins['size'] in ops:
                leaders.add(pc + ins['size'])
            if op in CONDITIONAL:
                branches[pc] = (target, pc + ins['size'])
        elif op == 'ret' and pc + ins['size'] in ops:
            leaders.add(pc + ins['size'])
    pcs, edges, witnesses = set(), set(), {}
    count = 0
    for n, d in seeds():
        trace = set()
        got = cpu.run(n, d, code, table, trace=trace, edges=edges)
        if got != ref.run(n, d, (ops, table)) or (d and (got[0] | got[1] << 32) != n // d):
            raise AssertionError((n, d, got))
        for pc in trace:
            witnesses.setdefault(pc, (n, d))
        pcs.update(trace)
        count += 1
    blocks = sorted(leaders)
    missing_branches = [(pc, label, target) for pc, targets in sorted(branches.items())
                        for label, target in zip(('taken', 'fallthrough'), targets)
                        if (pc, target) not in edges]
    report = {'seeds': count, 'instructions': len(ops), 'covered_instructions': len(pcs),
              'blocks': len(blocks), 'covered_blocks': sum(pc in pcs for pc in blocks),
              'branch_outcomes': 2 * len(branches), 'covered_branch_outcomes': 2 * len(branches) - len(missing_branches),
              'uncovered_instructions': [{'pc': hex(pc), 'opcode': ops[pc]['opcode']} for pc in sorted(set(ops) - pcs)],
              'uncovered_blocks': [hex(pc) for pc in blocks if pc not in pcs],
              'uncovered_branch_outcomes': [{'pc': hex(pc), 'opcode': ops[pc]['opcode'], 'outcome': label, 'target': hex(target)} for pc, label, target in missing_branches]}
    return report, witnesses, code, table


if __name__ == '__main__':
    print(json.dumps(collect()[0], indent=2))
