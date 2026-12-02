"""Bounded VC-BB a0=0 model, under explicit sequential/dependency assumptions.

State and records are mutable; hooks may mutate either. No firmware is executed.
The model omits stack traffic and faults and leaves opaque call results symbolic.
"""

def run(state, get_record, call_155d0, call_10dcc, slot_40058):
    # state is a bytearray covering at least 25 bytes, little-endian RV32.
    def word(off):
        return int.from_bytes(state[off:off + 4], 'little')
    a0 = 0
    if word(4) == 0:
        return a0
    if state[1]:
        state[1] = 0
        state[24] = 0
        call_10dcc(state)
        return slot_40058(state[0], 8, 32, state)
    for i in range(42):
        # Real code reloads the table pointer and key each iteration.
        current_key = word(4)
        record = get_record(i, state)
        key = int.from_bytes(record[2:6], 'little')
        if key == current_key:
            a0 = call_155d0(record[1 if state[10] else 0], state)
            a0 = slot_40058(state[0], 16, 160, state)
    return a0
