"""R76 bounded static consumer audit; no compiler, original carrier or target execution.

Inputs are retained R75 code, the R76 relocation frontier and five existing C
sources. ELF selection is metadata-only (headers, names, symbols and RELA).
No pointed-to payload, initializer, original target body or ROM is selected.
"""
import argparse, collections, hashlib, json, pathlib, re, struct, sys

OWN = pathlib.Path(__file__).resolve().parent
R = OWN.parent
W = R.parents[2]
P = R.parent / 'seventy-fifth-round'
SRC = P / 'model-root/experiments/tsl9-contract-model/src'
GUARDS = []

def digest(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def pin(p, expected=None, prefix=None):
    p = pathlib.Path(p)
    b = p.read_bytes()
    selected = b if prefix is None else b[:prefix]
    h = hashlib.sha256(selected).hexdigest()
    assert expected is None or h == expected, (str(p), h)
    GUARDS.append(dict(path=str(p), bytes=len(selected), sha256=h,
                       mode='whole-file' if prefix is None else 'append-only-prefix'))
    return b

def load(p, expected=None):
    return json.loads(pin(p, expected).decode('utf-8-sig'))

def hx(n):
    return f'0x{n:X}'

class MetadataELF:
    """Only ELF metadata sections may be selected; never reads code/data contents."""
    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.selected = []
        h = self.read(0, 52)
        assert h[:6] == b'\x7fELF\x01\x01'
        assert struct.unpack_from('<HH', h, 16) == (1, 243)
        off = struct.unpack_from('<I', h, 32)[0]
        size, count, names = struct.unpack_from('<HHH', h, 46)
        assert size == 40
        b = self.read(off, count * size)
        self.sections = [struct.unpack_from('<10I', b, x * size) for x in range(count)]
        assert self.sections[names][1] == 3
        strings = self.meta(names)
        self.names = [self.string(strings, s[0]) for s in self.sections]
        self.tables = {}
        for i, s in enumerate(self.sections):
            if s[1] != 2:
                continue
            assert s[9] == 16 and self.sections[s[6]][1] == 3
            b, strings = self.meta(i), self.meta(s[6])
            rows = []
            for off in range(0, len(b), 16):
                name, value, size, info, other, section = struct.unpack_from('<IIIBBH', b, off)
                rows.append(dict(name=self.string(strings, name), value=value,
                                 size=size, type=info & 15, binding=info >> 4,
                                 visibility=other & 3, section=section))
            self.tables[i] = rows
        self.symbols = [s for rows in self.tables.values() for s in rows]

    def read(self, off, size):
        with self.path.open('rb') as f:
            f.seek(off)
            b = f.read(size)
        assert len(b) == size
        return b

    @staticmethod
    def string(data, off):
        return data[off:data.index(0, off)].decode('ascii')

    def meta(self, i):
        s = self.sections[i]
        assert s[1] in (2, 3, 4), ('non-metadata selection rejected', i, s[1])
        self.selected.append(i)
        return self.read(s[4], s[5])

    def named(self, name):
        rows = [s for s in self.symbols if s['name'] == name]
        assert len(rows) == 1, (name, rows)
        return rows[0]

    def relocs(self, groups):
        bases = {g['section']: g['planned_original_va'] for g in groups}
        result = []
        for i, s in enumerate(self.sections):
            if s[1] != 4:
                continue
            assert s[9] == 12
            b = self.meta(i)
            for off in range(0, len(b), 12):
                place, info, addend = struct.unpack_from('<IIi', b, off)
                sym = self.tables[s[6]][info >> 8]
                base = bases.get(self.names[s[7]])
                result.append(dict(site=None if base is None else base + place,
                                   type=info & 255, addend=addend, symbol=sym,
                                   source_section=s[7], offset=place))
        return result

def source_rows(name, lo, hi):
    p = SRC / name
    expected = {
        'target_dispatch_control.c': '10d7f7b2229269bacbf5e1cd57131639c4e40fa2cba02285fbbb26b2e47e5410',
        'target_scheduler_gpio.c': '602929787807f4ef8ff0535b60768d08c825c436d3a46da736bdc73c159e3a8b',
        'target_ble_platform.c': '2042092e74e7fc1e1d737898070ddafbe094f802d9df20a22639b66f9996fd57',
        'target_rf_queue.c': '6a95043ad397bb51ab45118f216f6b8623223f5cfedd85c83da39e48f58b68ab',
        'target_mode_setup.c': 'c3cff16f28dd68dc3ef14cb7256cf419c9e498fac1f8180a61804220a218ff24',
    }[name]
    text = pin(p, expected).decode('utf-8-sig')
    result = {}
    for line, s in enumerate(text.splitlines(), 1):
        m = re.search(r'"(.*?) # original (?:0x)?([0-9a-f]+)\\n"', s)
        if m and lo <= int(m[2], 16) < hi:
            pc = int(m[2], 16)
            assert pc not in result
            result[pc] = dict(pc=pc, opcode=m[1], path=str(p), line=line)
    return result

def assert_rows(rows, expected):
    for pc, opcode in expected.items():
        assert rows[pc]['opcode'] == opcode, (hx(pc), rows.get(pc), opcode)
    return [rows[pc] for pc in expected]

# Every positive witness is a static *code-consumer* path, not execution proof.
# tuple: HI, terminal direct transfer, argument register, intermediate in-body
# jumps (the graph independently verifies the whole path, not just adjacency).
WITNESSES = {
    0x103EC: (0x1075C, 0x10766, 'a0', 'direct-106b8'),
    0x10442: (0x107C8, 0x107D2, 'a0', 'direct-106b8'),
    0x1044E: (0x10848, 0x10852, 'a0', 'direct-106b8'),
    0x1046A: (0x1089A, 0x108A4, 'a0', 'direct-106b8'),
    0x1055C: (0x10724, 0x1072C, 'a0', 'scheduler'),
    0x17AC6: (0x180B2, 0x180C2, 'a0', 'scheduler'),
    0xA20E: (0xA02E, 0xA036, 'a0', 'scheduler'),
    0xA2F2: (0xA55E, 0xA4B4, 'a0', 'scheduler'),
    0xA3F4: (0xA4A4, 0xA4B4, 'a0', 'scheduler'),
    0xA400: (0xA4F2, 0xA4B4, 'a0', 'scheduler'),
    0xA9F4: (0xAC2A, 0xAC3A, 'a0', 'scheduler'),
    0xA9FE: (0xAE22, 0xAE42, 'a4', 'aa6c-scheduler'),
    0xAA0E: (0xADF4, 0xAE14, 'a4', 'aa6c-scheduler'),
    0xB072: (0xB434, 0xB43E, 'a0', 'scheduler'),
    0xB480: (0xBF30, 0xBF38, 'a0', 'scheduler'),
    0xD3B2: (0xD4FC, 0xD504, 'a0', 'scheduler'),
    0xD62E: (0xDA8A, 0xDA9A, 'a1', 'd798-scheduler'),
    0xD63A: (0xDADA, 0xDAEA, 'a1', 'd798-scheduler'),
    0xD646: (0xDB18, 0xDB28, 'a1', 'd798-scheduler'),
    0xD652: (0xDB5E, 0xDB6E, 'a1', 'd798-scheduler'),
    0xDF44: (0xE09E, 0xE0A6, 'a0', 'scheduler'),
    0xECEA: (0xEE9A, 0xEEA4, 'a0', 'scheduler'),
    0xED9A: (0xEF04, 0xEF0E, 'a0', 'scheduler'),
    0xF31C: (0xF312, 0xF304, 'a0', 'scheduler'),
    0xF9D4: (0xFCF2, 0xFCFE, 'a0', 'scheduler'),
    0xFA14: (0xFD16, 0xFCFE, 'a0', 'scheduler'),
    0xFBF6: (0xFB5C, 0xFB68, 'a0', 'scheduler'),
}

def writes_register(row, reg):
    op = row['opcode']
    mnemonic = op.split()[0]
    # This limited checker rejects unknown instructions on selected paths.
    if mnemonic in ('sb', 'sh', 'sw', 'j', 'beqz', 'bnez', 'beq', 'bne',
                    'bltu', 'bleu', 'blt', 'bge', 'bgeu', 'ble'):
        return False
    if mnemonic in ('jal', 'jalr', 'jr', 'ret'):
        return True  # no intervening call or indirect transfer accepted
    assert mnemonic in ('addi', 'mv', 'li', 'lui', 'lw', 'lbu', 'lhu', 'lb',
                        'lh', 'srli', 'slli', 'srai', 'andi', 'ori', 'xori',
                        'and', 'or', 'xor', 'add', 'sub', 'mul', 'divu',
                        'snez', 'seqz', 'sltu', 'sltiu', 'auipc'), op
    return op.split(None, 1)[1].split(',')[0] == reg

def code_path(body, start, end, reg):
    rows = {r['addr']: r for r in body['rows']}
    graph = collections.defaultdict(list)
    for a, b in body['edges']:
        graph[a].append(b)
    queue = collections.deque([(start, [])])
    visited = set()
    while queue:
        pc, prefix = queue.popleft()
        if pc in visited:
            continue
        visited.add(pc)
        r = rows[pc]
        if pc == end:
            return [rows[x] for x in prefix + [pc]]
        if writes_register(r, reg):
            continue
        for nxt in graph[pc]:
            queue.append((nxt, prefix + [pc]))
    raise AssertionError(('no non-clobbering CFG path', hx(body['start']), hx(start), hx(end), reg))

def direct(row):
    raw = bytes.fromhex(row['bytes'])
    word = int.from_bytes(raw, 'little')
    pc = row['addr']
    if len(raw) == 4:
        assert word & 127 == 0x6F
        x = (((word >> 31) & 1) << 20 | ((word >> 12) & 255) << 12 |
             ((word >> 20) & 1) << 11 | ((word >> 21) & 1023) << 1)
        imm = x - (1 << 21) if x & (1 << 20) else x
        return dict(site=pc, bytes=4, rd=(word >> 7) & 31, target=(pc + imm) & 0xFFFFFFFF)
    assert len(raw) == 2 and word & 3 == 1 and word >> 13 in (1, 5)
    x = (((word >> 12) & 1) << 11 | ((word >> 11) & 1) << 4 |
         ((word >> 9) & 3) << 8 | ((word >> 8) & 1) << 10 |
         ((word >> 7) & 1) << 6 | ((word >> 6) & 1) << 7 |
         ((word >> 3) & 7) << 1 | ((word >> 2) & 1) << 5)
    imm = x - 4096 if x & 2048 else x
    return dict(site=pc, bytes=2, rd=1 if word >> 13 == 1 else 0,
                target=(pc + imm) & 0xFFFFFFFF)

def analyze():
    GUARDS.clear()
    pin(sys.executable, 'adccb8817dc234c555a7cd465fd0f99b05e0238a395c3778a89c3e55e8a45e2f')
    # Original task phase only; later scope append does not expand this review.
    pin(R / 'SCOPE.md', 'd8b034119202f12e96d0e80f24f81ba077ba50e5e6e583b788ca11416cf5b8b3', 2252)
    frontier = load(R / 'unresolved-frontier.json', 'af4f29035823d19f70aaff856a261a05c243b93af0eba500339817d4bc66490a')
    capture = load(P / 'code-final-capture.json', 'e610a3e4159c19c0f098e76aa10da3e00c0a92363f5a388d433bf335de27d472')
    receipt = load(P / 'memory-c.json', '066c4dcd8178da72f00a03865e71e2747b17531015ba2d33b936a403d3f4f8e4')
    assert capture['passed'] and receipt['passed'] and frontier['passed']
    pin(receipt['object'], '812570814d475466e569670c8b989bb49eb39cb0403fcb461f9613c7c45a49ae')
    elf = MetadataELF(receipt['object'])
    relocs = elf.relocs(receipt['groups'])
    by_site = collections.defaultdict(list)
    for r in relocs:
        by_site[r['site']].append(r)
    assert len([s for s in elf.symbols if not s['section'] and s['name']]) == 70
    assert len(relocs) == 4333
    bodies = capture['callbacks']
    def owner(pc):
        matches = [b for b in bodies if b['start'] <= pc < b['end_exclusive']]
        assert len(matches) == 1, hx(pc)
        return matches[0]
    def rows_at(entry):
        b = next(b for b in bodies if b['start'] == entry)
        return {r['addr']: dict(pc=r['addr'], opcode=r['opcode'], raw=r['bytes']) for r in b['rows']}

    def reference_consumer(body, hi, register):
        # A lookup/cancel use is deliberately not a positive code witness.
        roles = {
            (0x106B8,'a0'):'direct-callback-106b8',
            (0x10642,'a3'):'direct-callback-10642',
            (0x10A3A,'a3'):'shared-tail-block-to-10642',
            (0x9102,'a0'):'scheduler-register',
            (0x908E,'a0'):'scheduler-cancel-lookup-only',
            (0xAA6C,'a4'):'conditional-aa6c-scheduler',
            (0xD798,'a1'):'conditional-d798-scheduler',
            (0xD76C,'a0'):'conditional-d76c-scheduler',
        }
        choices=[]
        for row in body['rows']:
            if row['type'] not in ('call','jmp'):
                continue
            transfer=direct(row)
            role=roles.get((transfer['target'],register))
            if role is None:
                continue
            try:
                path=code_path(body,hi+8,row['addr'],register)
            except AssertionError as e:
                if str(e).find('no non-clobbering CFG path') < 0:
                    raise
                continue
            choices.append((len(path),row['addr'],path,transfer,role))
        assert choices, ('no bounded consumer for reference',hx(hi),register)
        _,_,path,transfer,role=min(choices,key=lambda x:x[:2])
        return dict(role=role,transfer=transfer,
                    nonclobbering_path=[dict(pc=x['addr'],opcode=x['opcode']) for x in path],
                    positive_code_evidence=role!='scheduler-cancel-lookup-only')

    control = source_rows('target_dispatch_control.c', 0x10642, 0x106EC)
    scheduler = source_rows('target_scheduler_gpio.c', 0x9102, 0x922E)
    runner = source_rows('target_ble_platform.c', 0x8FF8, 0x9058)
    cancel = source_rows('target_rf_queue.c', 0x908E, 0x9102)
    copy = source_rows('target_mode_setup.c', 0x19944, 0x199FC)
    common = {
        'direct': assert_rows(control, {0x106B8:'addi sp, sp, -16', 0x106BA:'mv a5, a0',
                 0x106BC:'mv a0, a1', 0x106BE:'sw s0, 8(sp)', 0x106C0:'sw ra, 12(sp)', 0x106C2:'jalr a5'}),
        'secondary_direct': assert_rows(control, {0x10646:'mv s0, a0',0x10648:'mv a0, a4',
                 0x1064E:'sw a1, 12(sp)',0x10650:'mv s1, a2',0x10652:'jalr a3'}),
        'scheduler': assert_rows(scheduler, {0x9110:'auipc s2, %pcrel_hi(__tsl9_scheduler_slots)',
                 0x9114:'addi s2, s2, %pcrel_lo(.Lsgpio_pair_9102_14)',0x9144:'sw a0, 4(a5)',
                 0x9146:'sb zero, 0(a5)',0x914A:'sw a3, 8(a5)',
                 0x9166:'auipc a5, %pcrel_hi(__tsl9_scheduler_slots)',
                 0x916A:'addi a5, a5, %pcrel_lo(.Lsgpio_pair_9102_100)',
                 0x917A:'lw a2, 4(a4)',0x917C:'bne a2, a0, .Lsgpio_9102_91dc',
                 0x91FA:'sw a0, 4(a5)',0x91FC:'sb s0, 0(a5)',0x9200:'sw s4, 8(a5)',
                 0x922A:'li a0, 1'}),
        'event_runner': assert_rows(runner, {0x9012:'auipc a5, %pcrel_hi(__tsl9_scheduler_slots)',
                 0x9016:'addi a5, a5, %pcrel_lo(.Lble_pair_8ff8_26)',0x901C:'add a5, a5, a4',
                 0x901E:'lw a3, 4(a5)',0x9020:'beqz a3, .Lble_8ff8_9038',
                 0x9022:'lbu a4, 0(a5)',0x9026:'lw a0, 8(a5)',0x902E:'sw zero, 4(a5)',
                 0x9032:'sw zero, 8(a5)',0x9036:'jalr a3'}),
        'cancellation': assert_rows(cancel, {0x9090:'auipc a5, %pcrel_hi(__tsl9_scheduler_slots)',
                 0x90A4:'lw a3, 4(a5)',0x90A6:'bne a3, a0, .Ltsl9_r43_908e_90ee',
                 0x90DC:'sw zero, 4(s1)',0x90E0:'sw zero, 8(s1)'}),
        'aa6c': assert_rows(rows_at(0xAA6C), {0xAA72:'beq a0, a2, 0xaac0',0xAA88:'beqz a2, 0xaab0',
                 0xAAB0:'li a3, 0',0xAAB2:'li a2, 1000',0xAAB6:'li a1, 0',
                 0xAAB8:'mv a0, a4',0xAABA:'jal ra, 0x9102',0xAABE:'j 0xaaa0'}),
        'd798': assert_rows(rows_at(0xD798), {0xD798:'lbu a4, 356(gp)',0xD79C:'addi a4, a4, -7',
                 0xD79E:'andi a4, a4, 255',0xD7A2:'li a3, 1',0xD7A4:'bltu a3, a4, 0xd7c4',
                 0xD7C6:'mv a0, a1',0xD7C8:'li a3, 0',0xD7CA:'li a2, 250',
                 0xD7CE:'li a1, 0',0xD7D2:'jal ra, 0x9102'}),
        'd76c': assert_rows(rows_at(0xD76C), {0xD76C:'lbu a5, 356(gp)',0xD770:'addi a5, a5, -7',
                 0xD772:'andi a5, a5, 255',0xD776:'li a4, 1',0xD778:'bleu a5, a4, 0xd794',
                 0xD77E:'li a3, 0',0xD780:'li a2, 250',0xD784:'li a1, 0',0xD788:'jal ra, 0x9102'}),
        'copy_source': assert_rows(copy, {0x19944:'xor a5, a1, a0',0x1994A:'add a4, a0, a2',
                 0x1995C:'lbu a3, 0(a1)',0x19962:'addi a1, a1, 1',0x19964:'sb a3, -1(a5)',
                 0x19994:'lw t2, 0(a1)',0x19998:'lw t0, 4(a1)'}),
    }
    aa_call = direct(next(r for r in owner(0xAABA)['rows'] if r['addr'] == 0xAABA))
    assert aa_call == dict(site=0xAABA, bytes=4, rd=1, target=0x9102)
    wrapper=owner(0x10A3A)
    tail=next(r for r in wrapper['rows'] if r['addr']==0x10A3A)
    assert direct(tail)==dict(site=0x10A3A,bytes=4,rd=0,target=0x10642)
    common['10642_shared_tail_block']=dict(owner=wrapper['start'],row=tail)
    # Shared numeric point and same section-relative alias; not an allocation.
    point = next(x for x in receipt['memory_aliases'] if x['name'] == '__tsl9_scheduler_slots')
    sym = elf.named('__tsl9_scheduler_slots')
    assert point['origin'] == 0x2000BE08 and sym['value'] == point['offset']
    assert sym['size'] == 0 and sym['type'] == 0 and sym['section']
    for pc in (0x9110, 0x9166, 0x9012, 0x9090):
        r = next(x for x in by_site[pc] if x['type'] == 23)
        assert r['symbol'] == sym and r['addend'] == 0

    selected = [s for s in frontier['symbols'] if s['classification'].startswith('application interval')]
    assert len(selected) == 28 and sum(len(s['sites']) for s in selected) == 54
    result = []
    for symbol in selected:
        assert len(symbol['original_targets']) == 1 and not symbol['covered_current_code']
        target = symbol['original_targets'][0]
        actual = elf.named(symbol['name'])
        assert actual['section'] == 0
        references = []
        for st in symbol['sites']:
            pc = st['site']
            rows = {r['addr']:r for r in st['canonical_context']}
            hi, lo = rows[pc], rows[pc + 4]
            a, b = [int.from_bytes(bytes.fromhex(x['bytes']), 'little') for x in (hi, lo)]
            assert hi['size'] == lo['size'] == 4
            assert a & 127 == 0x17 and b & 0x707F == 0x13
            rd = (a >> 7) & 31
            assert ((b >> 7) & 31) == ((b >> 15) & 31) == rd
            low = b >> 20
            low -= 4096 if low & 2048 else 0
            calculated = (pc + (a & 0xFFFFF000) + low) & 0xFFFFFFFF
            assert calculated == target, (hx(pc),hx(calculated),hx(target))
            hr = next(x for x in by_site[pc] if x['type'] == 23)
            lr = next(x for x in by_site[pc + 4] if x['type'] == 24)
            assert hr['symbol']['name'] == symbol['name'] and not hr['symbol']['section'] and hr['addend'] == st['addend'] == 0
            assert lr['source_section'] == hr['source_section'] == lr['symbol']['section']
            assert lr['symbol']['value'] + lr['addend'] == hr['offset']
            own = None
            consumer = None
            if target != 0x199FC:
                body = owner(pc)
                original = {r['addr']: r for r in body['rows']}
                assert original[pc] == hi and original[pc+4] == lo
                own = dict(start=body['start'], end_exclusive=body['end_exclusive'],
                           capture_pointer=f"/callbacks/{bodies.index(body)}")
                consumer=reference_consumer(body,pc,{10:'a0',11:'a1',13:'a3',14:'a4'}[rd])
            references.append(dict(hi=pc, lo=pc+4, register=rd, raw_hi=hi['bytes'], raw_lo=lo['bytes'],
                                   calculated_target=calculated, native_hi_type=23, native_lo_type=24,
                                   own_anchor=True, addend=hr['addend'], caller=own,
                                   retained_consumer=consumer,
                                   frontier_pointer=f"/symbols/{frontier['symbols'].index(symbol)}/sites/{symbol['sites'].index(st)}"))
        if target == 0x199FC:
            assert_rows({r['addr']:dict(pc=r['addr'],opcode=r['opcode']) for r in symbol['sites'][0]['canonical_context']},
                        {0x1297A:'li a2, 110',0x12986:'addi a0, sp, 16',0x12988:'jal ra, 0x19944'})
            witness = dict(kind='copy-source-data', argument='a1', consumer=0x19944,
                           direct_site=0x12988, raw_count=110,
                           code_consumer_proved=False, content_selected=False,
                           limit='Actual retained byte/word loads use a1 as source; no bytes, object allocation or target ABI inferred.')
        else:
            hp, terminal, reg, kind = WITNESSES[target]
            assert any(x['hi']==hp for x in references)
            body = owner(hp)
            path = code_path(body, hp+8, terminal, reg)
            transfer = direct(path[-1])
            expected = {'direct-106b8':0x106B8,'scheduler':0x9102,
                        'aa6c-scheduler':0xAA6C,'d798-scheduler':0xD798}[kind]
            assert transfer['target'] == expected
            witness = dict(kind=kind, hi=hp, argument=reg, caller=body['start'],
                           nonclobbering_cfg_path=[dict(pc=r['addr'], opcode=r['opcode']) for r in path],
                           terminal=transfer, code_consumer_proved=True,
                           ultimate_indirect_site=0x106C2 if kind=='direct-106b8' else 0x9036,
                           scope='candidate-entry admission only; no candidate body selected')
            if kind == 'aa6c-scheduler':
                witness['intermediate'] = dict(entry=0xAA6C, move=0xAAB8, transfer=aa_call,
                    conditions='At AA72 the compared byte differs from incoming a2, and at AA88 incoming a2==0; otherwise cancellation/return paths exist.')
            if kind == 'd798-scheduler':
                witness['intermediate'] = dict(entry=0xD798, move=0xD7C6, direct_site=0xD7D2,
                    conditions='((LBU(GP+356)-7)&255)>1; bytes7/8 take the non-registration branch. Caller passes reference in a1.')
                witness['alternate'] = dict(entry=0xD76C, direct_site=0xD788,
                    conditions='Same byte gate; incoming a0 is retained to scheduler on the registration path.')
        result.append(dict(symbol=symbol['name'], target=target, undefined=True,
                           references=references, witness=witness,
                           original_target_checks=symbol['original_target_checks']))

    counts = collections.Counter(x['witness']['kind'] for x in result)
    assert counts == {'direct-106b8':4,'scheduler':17,'aa6c-scheduler':2,'d798-scheduler':4,'copy-source-data':1}
    ref_counts=collections.Counter(r['retained_consumer']['role'] for s in result
                                  for r in s['references'] if r['retained_consumer'])
    assert sum(ref_counts.values())==53 and ref_counts['scheduler-cancel-lookup-only']==16
    output = dict(schema='r76-independent-consumer-contract/v1', passed=True, sealed=False,
        scope='28 application-interval address UND; retained caller evidence only',
        target_ready=False, input_guards=GUARDS.copy(),
        counts=dict(symbols=28, references=54, code_candidates=27, unproved_code_candidates=0,
                    data_counterexamples=1, kinds=dict(counts), memory_undefined=70,
                    metadata_relocations=4333, reference_consumer_roles=dict(ref_counts),
                    positive_reference_paths=37, lookup_only_paths=16, data_paths=1),
        shared_scheduler_point=dict(origin=point['origin'], name=point['name'],
            symbol_type='NOTYPE', symbol_bytes=0, section=elf.names[sym['section']],
            value=sym['value'], allocation_or_extent_proved=False),
        common_consumer_evidence=common, records=result,
        elf_metadata_sections_selected=sorted(set(elf.names[i] for i in elf.selected)),
        findings=[],
        checker_corrections=[dict(initial_assertion='10A3A is a separate one-instruction function',
            failure='StopIteration before evidence output; no input/producer modification',
            correction='Retained capture places10A3A inside109DC..10A9A. Treat it as a shared tail block, not a new entry or body.')],
        limitations=[
            '27 references prove a static code-consumer path, not candidate instruction boundaries or actual invocation.',
            'A cancellation lookup alone proves address comparison, not executable use; every admitted candidate also has a positive JALR or registration witness.',
            'Scheduler registration can fail when slots are full, be cancelled, be replaced, or never receive an event. ROM task/event behavior remains opaque.',
            'The runner loads the stored callback before clearing a mode-zero slot; actual memory/provider validity, concurrent mutation and ABI are unproved.',
            'Returning-call/control-flow abstraction and retained source equality do not prove feasibility, termination, hardware timing, success or C-callable prototypes.',
            'No code bytes at any of the27 candidate entries, no199FC payload bytes, original carrier, initialized data or ROM contents are selected.',
            'Only the original2252-byte R76 SCOPE prefix is guarded; later admissions/captures are outside this review.',
            'No compiler/linker/native producer/host suite/target execution/emulation/network/hardware is invoked.'
        ])
    return output

def save_evidence():
    output = analyze()
    dest = OWN / 'evidence.json'
    dest.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,symbols=28,references=54,code_candidates=27,
                          excluded_data='0x199FC',evidence_bytes=dest.stat().st_size,
                          evidence_sha256=digest(dest)),ensure_ascii=False))

def seal():
    evidence = json.loads((OWN/'evidence.json').read_text('utf-8'))
    assert evidence == analyze(), 'current evidence/input guards must match exactly'
    members=[]
    for name in ('analyze.py','evidence.json','README.md'):
        p=OWN/name
        members.append(dict(file=name,path=str(p),bytes=p.stat().st_size,sha256=digest(p)))
    audit=dict(schema='r76-independent-consumer-seal/v1',sealed=True,passed=True,
               target_ready=False,findings=[],scope_phase='retained-R75-consumers/original-R76-scope-prefix',
               result=evidence['counts'],members=members,input_guards=evidence['input_guards'],
               no_self_hash=True,non_generated_files=4)
    p=OWN/'final-audit.json'
    assert not p.exists(), 'single seal only'
    p.write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    readback=json.loads(p.read_text('utf-8'))
    for row in readback['members']:
        q=pathlib.Path(row['path']);assert q.stat().st_size==row['bytes'] and digest(q)==row['sha256']
    assert len(list(OWN.iterdir()))==4
    print(json.dumps(dict(sealed=True,files=4,final_audit_bytes=p.stat().st_size,
                          final_audit_sha256=digest(p)),ensure_ascii=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    seal() if args.seal else save_evidence()
