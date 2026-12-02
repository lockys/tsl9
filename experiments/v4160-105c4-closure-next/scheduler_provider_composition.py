"""Bounded offline composition of entry and synthetic provider continuations."""
from copy import deepcopy

import entry9124_probe as entry
import post_provider_probe as post


def run(raw, registers, memory, provider):
    return _execute(raw, registers, memory, provider, entry.SHA256)


def _execute(raw, registers, memory, provider, expected_hash):
    """provider(snapshot) returns {return_pc, registers, memory}; exceptions abort.

    Full register and RAM replacement is intentional: no ABI is assumed. The
    returned PC must be the link address, otherwise continuation is forbidden.
    """
    first = entry._execute(raw, registers, memory, expected_hash, True)
    stages = [dict(kind='entry', pc=first['pc'], registers=first['registers'].copy(),
                   memory=first['memory'].copy(), events=first['events'][:], trace=first['trace'][:])]
    current = first
    for _ in range(2):
        pc, ins = current['pc'], current['instruction']
        if ins[0] != 'jalr':
            raise ValueError('boundary instruction')
        if ins[1] == 0:
            return dict(stages=stages, stop=current)
        if pc not in (0x91b4, 0x922e):
            return dict(stages=stages, stop=current)
        # Check the actual encoding, including rd, rs1, immediate and length.
        decoded = entry.decode(raw, pc) if pc == 0x91b4 else post.decode(raw, pc)
        entry.check(ins == decoded and decoded[0] == 'jalr' and decoded[1] != 0, 'call instruction')
        r, m = current['registers'].copy(), current['memory'].copy()
        target = (r[decoded[2]] + decoded[3]) & entry.MASK & ~1
        entry.check(target == current['target'], 'call target')
        link = (pc + decoded[-1]) & entry.MASK
        r[decoded[1]] = link
        call = dict(kind='link', pc=pc, instruction=decoded, target=target, link=link,
                    registers=r.copy(), memory=m.copy())
        stages.append(call)
        response = provider(dict(call, registers=r.copy(), memory=m.copy()))
        entry.check(isinstance(response, dict) and response.get('return_pc') == link, 'abnormal provider return')
        rr, mm = response.get('registers'), response.get('memory')
        entry.check(isinstance(rr, (list, tuple)) and len(rr) == 32 and
                    all(isinstance(v, int) and 0 <= v <= entry.MASK for v in rr) and rr[0] == 0, 'registers')
        entry.check(isinstance(mm, dict) and all(isinstance(a, int) and 0 <= a <= entry.MASK and
                    isinstance(v, int) and 0 <= v <= 255 and not 0x8000 <= a < 0x8000 + len(raw)
                    for a, v in mm.items()), 'memory')
        stages.append(dict(kind='provider-return', pc=link, registers=list(rr), memory=mm.copy()))
        current = post._execute(raw, pc, rr, mm, expected_hash)
        stages.append(dict(kind='continuation', pc=current['pc'], registers=current['registers'].copy(),
                           memory=current['memory'].copy(), events=current['events'][:], trace=deepcopy(current['trace'])))
    return dict(stages=stages, stop=current)
