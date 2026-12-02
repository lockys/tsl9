"""Finite original-code admission contract, not a native integration verdict."""
import argparse
import importlib.util
import json
from collections import Counter, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
OLD = Path('apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21')
RECEIPT = Path('experiments/tsl9-v4160-startup/build/data-anchor-extension-a137702d5f1041ec919699a600e75a60/verification.json')
RECEIPT_SHA = 'b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515'
ENTRIES = (0xb0d0, 0x11442, 0x119c8, 0x17476, 0x174ee, 0x1979a, 0x197be, 0x197f0, 0x1995c)


def build(workspace):
    parser_path = workspace / OLD / 'integration-review/elf_review.py'
    s = importlib.util.spec_from_file_location('conditional_runtime_elf', parser_path)
    h = importlib.util.module_from_spec(s)
    s.loader.exec_module(h)
    need, sha = h.need, h.sha
    inputs = {}

    def read(path):
        p = Path(path)
        if not p.is_absolute(): p = workspace / p
        raw = p.read_bytes()
        inputs[str(p)] = dict(path=str(p), bytes=len(raw), sha256=sha(raw))
        return raw

    def load(path): return json.loads(read(path))
    need(sha(read(parser_path)) == 'a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e', 'Pinned-pure-ELF-parser')
    prior_path = workspace / OLD / 'integration-review'
    prior = load(prior_path / 'review.json')
    need(sha(read(prior_path / 'review.json')) == '8c296e90ef4897a99e9036c15c30cdc3adfaf66ec5cc838235feb078faa23ace', 'Authoritative-actual600-independent-review')
    seal = load(prior_path / 'final-audit.json')
    need(sha(read(prior_path / 'final-audit.json')) == '02bc3ca59723e48fa5fb4f7e5d16f420b00876aafc80517055bb6fd3e376440a' and seal['passed'] and seal['sealed'], 'Actual600-final-seal')
    for item in seal['members']:
        raw = read(prior_path / item['path'])
        need(len(raw) == item['bytes'] and sha(raw) == item['sha256'], 'Every-prior-member-including-transitive-parser')
    need(sha(read(RECEIPT)) == RECEIPT_SHA, 'Actual600-receipt-authority')
    receipt = load(RECEIPT)
    alloc = receipt['allocations']
    spec = load('experiments/tsl9-v4160-startup/evidence/conditional-dispatcher-integration.json')
    addresses = dict(spec['expected_undefined_symbols'])
    for key in ('new_providers', 'existing_code_views', 'existing_data_anchors'):
        addresses.update({n: v['originalVA'] for n, v in receipt[key].items()})

    def contains(pc, kind=None):
        return [dict(section=n, originalVA=a['originalVA'], offset=pc-a['originalVA'], bytes=a['bytes'], kind=a['kind']) for n, a in alloc.items() if (kind is None or a['kind'] == kind) and a['originalVA'] <= pc < a['originalVA']+a['bytes']]

    def normalize(e, r):
        s = r['symbol']
        if s['index'] == 0:
            if not s['name']:
                need((s['value'],s['size'],s['type'],s['binding'],s['other'])==(0,0,0,0,0), 'Only-real-null-ELF-symbol-is-zero-base-not-a-provider')
                value=0
            else:
                need(s['name'] in addresses, 'Every-original-UND-has-recorded-address-role')
                value = addresses[s['name']]
        elif s['index'] == h.SHN_ABS: value = s['value']
        else: value = alloc[e.sections[s['index']]['name']]['originalVA'] + s['value']
        return value + r['addend']

    def counter_digest(counter):
        return sha(json.dumps(sorted([list(k)+[v] for k, v in counter.items()]), separators=(',', ':')).encode())

    modes = {}
    objects = {}
    for mode in ('c', 'cpp'):
        meta = receipt['modes'][mode]
        read(meta['integrated_object'])
        e = h.ELF32(meta['integrated_object'])
        wp = workspace / RECEIPT.parent / mode / 'ADDRESS-WITNESS-ONLY.elf'
        read(wp)
        witness = h.ELF32(wp)
        need(sha(e.raw) == meta['integrated_sha256'] == prior['modes'][mode]['object_sha256'], 'Actual600-object-matches-independent-predecessor')
        need(sha(witness.raw) == meta['numeric_witness_sha256'] == prior['modes'][mode]['numeric_witness_sha256'], 'Actual600-numeric-witness-pinned')
        storage = []
        for name, a in alloc.items():
            s = e.bysection[name]
            need((s['size'], s['flags']) == (a['bytes'], a['flags']), 'Actual-allocation-size-and-flags')
            storage.append((name, s['type'], s['flags'], s['align'], s['size'], sha(s['data'])))
        def symbols(binding):
            return Counter((e.sections[x['index']]['name'], x['name'], x['type'], x['binding'], x['other'], x['size'], x['value']) for x in e.symbols if bool(x['binding']) == binding and x['index'] not in (0, h.SHN_ABS) and e.sections[x['index']]['flags'] & 2)
        globals_, locals_ = symbols(True), symbols(False)
        semantic = Counter((r['section'], r['offset'], r['type'], normalize(e, r)) for r in e.relocations)
        need(len(alloc) == 600 and sum(semantic.values()) == 6679 and e.und() == set(spec['expected_undefined_symbols']) and len(e.und()) == 23, 'Current-authoritative600-6679-23-not-new-integration')
        for name in e.und():
            s = e.symbol(name)
            need((s['type'], s['size'], s['binding'], s['other'], s['value']) == (0, 0, 1, 0, 0), 'All-canonical-frontier-metadata-preserved')
        indirect = Counter()
        for n, a in alloc.items():
            if a['kind'] != 'code': continue
            data = e.bysection[n]['data']; off = 0
            while off < len(data):
                width = 4 if int.from_bytes(data[off:off+2], 'little') & 3 == 3 else 2
                need(off+width <= len(data), 'Every-current-code-instruction-fits')
                jump = h.indirect(a['originalVA']+off, width, int.from_bytes(data[off:off+width], 'little'))
                if jump: indirect[jump['kind']] += 1
                off += width
        modes[mode] = dict(object_sha256=sha(e.raw), numeric_witness_sha256=sha(witness.raw), allocations=len(alloc), file_backed_sections=sum(a['kind'] != 'RAM' for a in alloc.values()), code_bytes=sum(a['bytes'] for a in alloc.values() if a['kind'] == 'code'), RO_bytes=sum(a['bytes'] for a in alloc.values() if a['kind'] == 'RO'), storage_metadata_sha256=sha(json.dumps(sorted(storage), separators=(',', ':')).encode()), global_identities=sum(globals_.values()), global_multiset_sha256=counter_digest(globals_), full_local_identities=sum(locals_.values()), named_locals=sum(v for k, v in locals_.items() if k[1]), unnamed_SECTION_locals=sum(v for k, v in locals_.items() if not k[1] and k[2] == 3), local_multiset_sha256=counter_digest(locals_), semantic_RELA=sum(semantic.values()), semantic_multiset_sha256=counter_digest(semantic), true_named_UND=len(e.und()), indirect_counts=dict(indirect))
        objects[mode] = e
    need(modes['c'] == modes['cpp'], 'Both-language-baseline-metadata-and-bytes-equal')
    e = objects['c']

    triage_path = workspace / OLD / 'body-triage/triage.json'
    triage = load(triage_path)
    old_seal = load(workspace / OLD / 'body-triage/final-audit.json') if (workspace / OLD / 'body-triage/final-audit.json').exists() else load(workspace / OLD / 'body-triage/seal.json')
    # The predecessor review already seals this triage; retain its actual digest here.
    need(any(x['path'] == str(triage_path) and x['sha256'] == sha(read(triage_path)) for x in prior['inputs']), 'Retained-original-triage-exactly-prior-admitted-input')
    rows = {x['va']:x for x in triage['instructions']}
    graphs = {g['entry']:g for g in triage['graphs']}
    selected = {}
    graph_report = []
    controls = []
    unknowns = []
    for entry in ENTRIES:
        g = graphs[entry]; need(not any(g[k] for k in ('old_storage_stop_edges', 'outside_edges', 'unsupported', 'r2_mismatches', 'instruction_conflicts')), 'Original-graph-is-finite-with-no-unrepresented-terminal')
        reached = set(); pending = deque([entry]); terminal = []
        while pending:
            pc = pending.popleft()
            if pc in reached: continue
            need(pc in rows, 'Every-reachable-instruction-present-with-no-distance-cutoff')
            x = rows[pc]; raw = bytes.fromhex(x['raw_hex']); width = len(raw)
            need(width == x['bytes'] == (4 if int.from_bytes(raw[:2], 'little') & 3 == 3 else 2), 'Original-instruction-width-from-bits')
            reached.add(pc)
            d = h.direct(pc, width, int.from_bytes(raw, 'little')); j = h.indirect(pc, width, int.from_bytes(raw, 'little'))
            if d:
                typ, target = d
                call = typ == 17 and (int.from_bytes(raw, 'little') >> 7) & 31 != 0 or typ == 45 and int.from_bytes(raw, 'little') & 0xe003 == 0x2001
                kind = 'direct_call' if call else 'conditional_branch' if typ in (16, 44) else 'direct_jump'
                successors = [pc+width] if call else [target, pc+width] if typ in (16, 44) else [target]
                controls.append(dict(sourcePC=pc, target=target, kind=kind, relocation_type=typ, entry=entry))
            elif j:
                kind = {'indirect-call':'indirect_call', 'non-return-indirect-jump':'indirect_tail', 'return-via-ra':'return'}[j['kind']]
                successors = [pc+width] if kind == 'indirect_call' else []
                if kind != 'return': unknowns.append(dict(sourcePC=pc, entry=entry, kind=kind, target_register=j['target_register'], original_target_domain_closed=False))
                if not successors: terminal.append(dict(PC=pc, kind=kind))
            else: kind='linear'; successors=[pc+width]
            need(kind == x['flow'] and successors == x['successors'], 'Independent-raw-control-and-successor-equivalence')
            pending.extend(successors)
        need(reached == {x['va'] for x in g['instructions']}, 'Each-original-root-exact-reachable-set')
        for pc in reached:
            need(pc not in selected or selected[pc] == rows[pc], 'No-conflicting-shared-instructions')
            selected[pc] = rows[pc]
        graph_report.append(dict(entry=entry, reachable_bytes=sum(rows[pc]['bytes'] for pc in reached), instruction_starts=len(reached), ranges=g['ranges'], terminal_coverage=terminal, raw_direct_sites=sum(x['entry']==entry for x in controls), unknown_indirect_sites=sum(x['entry']==entry for x in unknowns), canonical_remains_UND=True, original_ROM_entry_or_C_ABI_proved=False))
    pcs = sorted(selected); fragments=[]
    for pc in pcs:
        x=selected[pc]
        if fragments and fragments[-1]['end_exclusive']==pc:
            fragments[-1]['end_exclusive']+=x['bytes'];fragments[-1]['bytes']+=x['bytes']
        else:fragments.append(dict(originalVA=pc,end_exclusive=pc+x['bytes'],bytes=x['bytes']))
    for f in fragments:
        raw=b''.join(bytes.fromhex(selected[pc]['raw_hex'])for pc in pcs if f['originalVA']<=pc<f['end_exclusive']);need(len(raw)==f['bytes'],'No-padding-or-hole-in-physical-union');f['sha256']=sha(raw)
        overlaps=[n for n,a in alloc.items()if max(f['originalVA'],a['originalVA'])<min(f['end_exclusive'],a['originalVA']+a['bytes'])]
        need(not overlaps,'No-existing600-allocated-storage-overlap');f['old_allocation_overlaps']=overlaps
    need(len(pcs)==1303 and sum(f['bytes']for f in fragments)==3992 and len(fragments)==6 and len(controls)==291 and len(unknowns)==46,'Exact-original-nine-entry-union-not-a-body-span-guess')
    visited_bytes={pc+i for pc,x in selected.items()for i in range(x['bytes'])}
    need(set(range(0x17476,0x174ee))<=visited_bytes,'174EE-span-gap-contains-actual17476-visited-instructions')
    direct_dependencies=[]
    for target in sorted({c['target']for c in controls if c['target']not in selected}):
        storage=contains(target,'code');providers=[]
        for n,p in receipt['new_providers'].items():
            if p['originalVA']==target:
                s=e.symbol(n);need(s['index']not in(0,h.SHN_ABS),'Every-old-provider-has-actual-section-storage');providers.append(dict(name=n,type=s['type'],size=s['size'],other=s['other'],section=e.sections[s['index']]['name'],value=s['value']))
        need(bool(storage)==bool(providers),'Every-reused-direct-target-has-a-real-existing-symbol-not-address-membership')
        direct_dependencies.append(dict(target=target,sourcePCs=sorted({c['sourcePC']for c in controls if c['target']==target}),current_code_storage=storage,current_true_providers=providers,requires_new_original_CFG_or_explicit_unprovided_obligation=not bool(providers)))
    missing=[d['target']for d in direct_dependencies if not d['current_true_providers']]
    need(len(direct_dependencies)==28 and len(missing)==18 and 0x19764 in missing,'Original-nine-entry-direct-frontier-is-not-closed')

    pairs=[]
    for p in triage['normal_PCREL_pairs']:
        if p['highPC']not in selected:continue
        hi=bytes.fromhex(selected[p['highPC']]['raw_hex']);lo=bytes.fromhex(selected[p['lowPC']]['raw_hex']);hw=int.from_bytes(hi,'little');lw=int.from_bytes(lo,'little')
        need(hw&0x7f==0x17 and (lw>>15)&31==(hw>>7)&31,'Every-AUIPC-own-base-register')
        need(p['low_type'] in ('I','S') and (lw&0x7f==0x23 if p['low_type']=='S' else lw&0x7f in(0x03,0x13,0x67)), 'Original-pair-I-or-S-schema-matches-opcode')
        imm=h.signed(lw>>20,12)if p['low_type']=='I' else h.signed(((lw>>25)<<5)|((lw>>7)&31),12)
        target=(p['highPC']+h.signed(hw&0xfffff000,32)+imm)&0xffffffff
        need(target==p['target'],'Every-own-HI-LOW-numeric-address-from-raw-bits')
        storage=contains(target)
        pairs.append(dict(highPC=p['highPC'],lowPC=p['lowPC'],low_type=p['low_type'],target=target,current_storage=storage,address_storage_available=bool(storage),opaque_read_extent_proved=False,do_not_create_new_RO_from_ROM_argument_only=True))
    need(len(pairs)==63,'Exact63-normal-pairs-no-901A-double-admission')
    literal=[p for p in pairs if p['target']<0x20000000 and p['target']!=0x9508]
    need(len(literal)==17 and sum(bool(p['current_storage'])for p in literal)==9 and sum(not p['current_storage']for p in literal)==8,'17-literal-arguments-9-existing-address-carriers-8-unprovided')
    need(all(p['current_storage'][0]['section']=='.rodata.tsl9v4160.observed_fragment_1a547'for p in literal if p['current_storage']),'Nine-addresses-inside-actual191B-carrier-not-nine-new-read-domains')

    # Reopen current captured contexts and check retained text against actual bytes.
    old_rows={}
    def gather(x):
        if isinstance(x,dict):
            if all(k in x for k in('va','raw_hex','disassembly')):old_rows.setdefault(x['va'],x)
            for v in x.values():gather(v)
        elif isinstance(x,list):
            for v in x:gather(v)
    for pin in triage['old_CFG_pins']:
        need(sha(read(pin['path']))==pin['sha256'],'Retained-old-captured-context-pin');gather(load(pin['path']))
    contexts=[]
    for lo,hi in[(0xb124,0xb134),(0x1253c,0x12552),(0x1262e,0x1263e),(0x17608,0x17618),(0x17644,0x1765c),(0x19a74,0x19aee),(0x19b1a,0x19b36),(0x18e98,0x18f56)]:
        out=[]
        for pc in sorted(old_rows):
            if not lo<=pc<hi:continue
            row=old_rows[pc];storage=contains(pc,'code');need(len(storage)==1,'Every-positive-existing-context-is-captured-code');s=storage[0];raw=bytes.fromhex(row['raw_hex']);need(e.bysection[s['section']]['data'][s['offset']:s['offset']+len(raw)]==raw,'Positive-context-original-bits-match-current600');out.append(dict(PC=pc,raw_hex=row['raw_hex'],disassembly=row['disassembly']))
        need(out,'Nonempty-bounded-positive-context');contexts.append(dict(start=lo,end_exclusive=hi,rows=out))
    behavior=[
        dict(entry=0xb0d0,role='Conditional state-counter/event-mask consumer',source_use='B128/B12C materializes B0D0; B124 loads nominal resident40080 slot; B130 passes it; returned ID stored B132.',effects='B0D0 tests input a1 bit0. B0E2/B0EC read/increment three gp-relative bytes while values<=2; B0F6 returns a1 XOR1 on that path.',effect_PCs=[0xb0d0,0xb0e2,0xb0e6,0xb0ec,0xb0f6],value='Preserves original bounded counter-update and event-bit behavior; not merely a prologue-shaped decode.'),
        dict(entry=0x11442,role='Conditional flag/event dispatcher',source_use='12506 captured initializer materializes11442 later in its resident-registration path; retained original reference is in the opaque ledger.',effects='1144A/1146E/11480/1149A/114C4 select flag branches. True direct references11356 and13CDC plus rawRAM stores are retained. 114B0..114BC loads nominal40058 pointer and calls it with selected arguments.',effect_PCs=[0x1144a,0x11454,0x11476,0x11490,0x114ac,0x114bc,0x114d0,0x114d8],value='Reconstructs the exact conditional state transitions and unresolved/real callee edges rather than replacing them with a guessed callback.'),
        dict(entry=0x119c8,role='Conditional BLE-related task/message processing graph',source_use='12546/1254A materializes119C8,1253C loads nominal40080 slot,1254E passes pointer,12550 stores returned taskID.',effects='119EA selects bit15 branch;119EE..119FC obtains and reads returned message;11A00..11A10 tests message byte176 and halfword fields. The entire912-instruction graph retains actual message parsing, RAM states, direct callees and32 open indirect calls.',effect_PCs=[0x119ea,0x119ee,0x119f4,0x119fc,0x11a00,0x11a08,0x11a10,0x12046,0x1205e],value='Largest requested original subsystem body2878B; saving only44B would omit its concrete parsing/state/ROM-call logic. Literal argument read extents stay unknown.'),
        dict(entry=0x17476,role='Conditional task/event flag handler',source_use='1760C/17610 materializes17476;17608 loads nominal40080 slot;17614 passes pointer;17616 stores returned ID.',effects='17486 selects signed16-bit flag branch and4006C/40068 calls;174A6 tests bit0 then4001D0/4001CC pointer calls;174E4 directly calls173EE captured in the same batch.',effect_PCs=[0x17486,0x17490,0x17496,0x174b4,0x174d2,0x174e4],value='Captures event-dependent resident interaction and concrete shared clean-up body;174EE span gap is legitimately covered by these120 visited bytes.'),
        dict(entry=0x174ee,role='Conditional record-installed message/result handler',source_use='17644/17648 materializes174EE and1764C stores it at stack+16;17654/1765A passes the record to nominal401C4 resident slot.',effects='174EE..17538 filters a0/a1 and payload bytes1..3, branches to17442 decrement/check state and173EE completion;17420 slot+4 t1 load,17424 null guard,17438 tail to t1;17474 separate tail through40058.',effect_PCs=[0x174ee,0x1750a,0x17512,0x17522,0x17534,0x17420,0x17424,0x17438,0x17474],value='Preserves real packet-field checks, state clearing and both unresolved tails across disjoint root-local ranges; no gap padding.'),
        dict(entry=0x1979a,role='Conditional BLE-config record hook argument adapter',source_use='19A76/19A7A computes1979A;19A7E stores stack+72;the same actual record is passed onward to nominal400A4 slot.',effects='1979A/1979E load nominal4004C pointer.197A6 converts incoming a1 to four-times count;197AA/197AC reorder source/destination-like registers;197AE indirect call;returns zero.',effect_PCs=[0x1979a,0x1979e,0x197a6,0x197aa,0x197ac,0x197ae],value='Reconstructs concrete original argument adaptation without claiming resident4004C is memcpy or that width/count establishes a read domain.'),
        dict(entry=0x197be,role='Conditional flash-controller operation record hook',source_use='19A80/19A84 computes197BE;19A88 stores stack+76 in original BLE-config record.',effects='197C8/197CE/197D8/197DC call actual18E98/18EC4/18EF2/18EB6. Their original captured MMIO operations write keys45670123/CDEF89AB to40022004/24, configure40022010/address40022014, perform busy-polled writes and relock.197E2 calls missing19764.',effect_PCs=[0x197c8,0x197ce,0x197d8,0x197dc,0x197e2],value='Directly useful flash programming chain backed by original MMIO bits and real existing bodies; this is not a hardware-model confirmation or a demonstrated OTA path.'),
        dict(entry=0x197f0,role='Conditional BLE-config record hook with peripheral save/configure/poll/restore',source_use='19A92/19A96 computes197F0;19A9E stores stack+60 in original BLE-config record.',effects='19818..1984C saves40021000 and40012400 register values;1986E..198E6 invokes concrete peripheral-related direct targets and polls198CA result;198EA..1994A restores saved registers.19814 calls8520 with stack+32/zero/32 arguments;9124 and19124 are real old providers.',effect_PCs=[0x19814,0x19818,0x1982c,0x1986e,0x198ca,0x198d6,0x198ea,0x1994a],value='Preserves full364B original peripheral interaction, including nontermination/poll risks; names/physical peripheral identity and original resident ABI remain unproved.'),
        dict(entry=0x1995c,role='Conditional task-event/resident timer interaction',source_use='19B26/19B2A materializes1995C;19B1E loads nominal40080 pointer;19B2E passes it and19B34 saves returned taskID.',effects='1996C and19996/199C2 discriminate signed16-bit flag branches;199A8 calls real197B8 six-byte body;199AC..199BC and199CC..199DC issue40058 calls using taskID bytegp+388 and different parameters.',effect_PCs=[0x1996c,0x19996,0x199a8,0x199ac,0x199bc,0x199c2,0x199dc],value='Retains concrete event-bit/taskID behavior and original direct six-byte dependency, while callback register preservation and timer semantics remain unknown.')
    ]
    for item in behavior:
        item['evidence']=[dict(PC=pc,raw_hex=selected[pc]['raw_hex'],disassembly=selected[pc]['disassembly'])for pc in item['effect_PCs']]
        item['admit_conditional_machine_storage']=True;item['canonical_closure_allowed']=False;item['C_function_signature_allowed']=False;item['original_callability_or_ROM_ABI_proved']=False
    need(selected[0x12046]['raw_hex']=='83c70a00'and selected[0x1204a]['raw_hex']=='93151a00'and selected[0x12050]['raw_hex']=='be95'and selected[0x12052]['raw_hex']=='b3859503'and selected[0x1205c]['raw_hex']=='e295','Actual-first-u8-before-read-index-context')
    pointer_domain=dict(sourcePC=0x12046,u8_initial_domain=[0,255],formula='0x1A638 + 6 * (2*s4 + fresh_u8)',first_iteration_s4=0,first_iteration_offset_max=6*255,maximum_first_iteration_pointer=0x1a638+6*255,later_iteration_s4_domain=[0,3],later_maximum_pointer_if_callee_returns_and_preserves_expected_s4_s5=0x1a638+6*(2*3+255),image_end_exclusive=0x1ac00,passed_pointer_can_exceed_retained_image=True,actual_outside_image_read_proved=False,a2_value6_is_proved_ROM_read_width=False,later_store_zero_does_not_bound_initial_read=True)
    consumer_dir=workspace/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers'
    consumer=load(consumer_dir/'review.json');storage_map=load(consumer_dir/'storage-map.json')
    need(sha(read(consumer_dir/'review.json'))=='df41679c12e84c6877c34cc166ccb80642bc96a75eea3922c48e8c45ef298d2b' and sha(read(consumer_dir/'storage-map.json'))=='cf5e975f39baa4ae93d16e0d07ac84aad0980f50408b23631ff49a63c0284e46', 'Frozen-independent-consumer-and-address-map')
    need(sha(read(consumer_dir/'review-literals.py'))=='9d8c870954a1f77963252790a12f734ce56b2c746f6a80ee8e025d4cc381e1b6', 'Independent-consumer-checker-pin')
    existing_points=[]
    for x in storage_map['existing_storage_point_views']:
        sym=e.symbol(x['OBJECT_symbol']);sec=e.sections[sym['index']]
        need((sym['type'],sym['size'],sym['binding'],sym['other'],sec['name'],sec['flags'],sec['type'])==(1,191,1,0,x['section'],2,1) and sha(sec['data'])==x['section_source_sha256'], 'Actual-old191B-OBJECT-symbol-type-size-bind-other-and-bytes')
        need(x['address']==alloc[sec['name']]['originalVA']+sym['value']+x['offset'],'Only-real-old-OBJECT-plus-offset-address-identity')
        existing_points.append(dict(address=x['address'],OBJECT_symbol=sym['name'],type=1,size=sym['size'],binding=sym['binding'],other=sym['other'],section=sec['name'],offset=x['offset'],sha256=sha(sec['data']),opaque_callee_read_extent_closed=False))
    need(len(existing_points)==9 and consumer['covered_RO_address_count']==9 and consumer['uncovered_RO_address_count']==8 and storage_map['new_finite_carriers']==0,'Consumer-agrees-address-carriers-do-not-prove-extent')
    canonical=[]
    for x in triage['current_use_ledger']:
        s=e.symbol(x['name']);need((s['index'],s['type'],s['size'],s['binding'],s['other'])==(0,0,0,1,0),'Every-original16opaque-canonical-stays-UND')
        refs=[dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],type=r['type'],normalized_target=normalize(e,r))for r in e.relocations if r['symbol']['name']==s['name']]
        need(refs and all(r['type']==23 and r['normalized_target']==x['originalVA']for r in refs),'Current-original16opaque-materializations-not-invocation-proof')
        canonical.append(dict(name=s['name'],address=x['originalVA'],type=0,size=0,binding=1,other=0,UND=True,references=refs))
    engine=read('experiments/tsl9-v4160-startup/verify-data-anchor-extension.py')
    need(sha(engine)=='53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe','Frozen-existing-engine-has-not-changed')
    out=dict(schema='ID2966-independent-nine-conditional-runtime-reconstruction-contract-v1',passed=True,integration_passed=None,scope_complete=True,baseline_receipt=str(workspace/RECEIPT),baseline_receipt_sha256=RECEIPT_SHA,baseline=modes,entries=list(ENTRIES),entry_contracts=behavior,original_graphs=graph_report,physical_union_fragments=fragments,original_conditional_instruction_starts=len(pcs),original_conditional_unique_bytes=sum(f['bytes']for f in fragments),original_control_sites=len(controls),original_normal_pairs=len(pairs),original_unknown_indirect_sites=unknowns,actual_old600_overlap=[],direct_dependencies=direct_dependencies,required_missing_direct_target_entries=missing,PCREL_address_obligations=pairs,literal_address_identity_vs_extent=dict(total_literal_bases=17,existing191B_carrier_addresses=9,outside_current_storage=8,new_read_domains_proved=0,reuse_existing_address_storage_is_not_unknown_ROM_read_extent_closure=True),first_1A638_pointer=pointer_domain,current_captured_positive_contexts=contexts,current_known_entry_evidence='Original materializations/record stores remain evidence of pointer supply only; no original resident invocation/ABI is claimed.',required_native_admission_gates=['Keep all23 old UND names and all16 opaque canonical NOTYPE0/size0/default-visible identities real UND, even at a captured private label VA.','Private conditional entry labels only GLOBAL NOTYPE0/size0/default visibility; storage declarations, no C signatures or original FUNC assertion.','Emit3992 original visited bytes once in6 unions; include17476 only through its real120B graph; no padding, duplicate storage or next-symbol boundary guesses.','Retain every direct edge through real section provider or explicit unresolved dependency.18 missing targets need their own finite original CFG/native closure before claiming direct closure; further successors are not implicitly authorized providers.','Preserve all old600 allocation records/bytes/type/flags, full global/local/bind/other/size/value multisets,6679 semantic RELA,534 relative words,27 RAMviews,2codeviews,1anchor and6fixed layout contracts.','63 original HI/LOW pairs require real source bytes and own-HI relocation anchors.9 addresses in old191B may reuse actual OBJECT+offset but remain opaque extent obligations;8 absent literals remain real unresolved obligations with no invented carriers.','Recompute combined-current direct/linear/materialized/relative/selfPC ingress for anchor1AB58,10630/local read domains and every new conditional fragment after all added direct closure bodies are final.','Expose all46 original open indirect transfers and any successor additions; no slotwriter/alias/IRQ/lifetime or callee-preservation ABI proof is supplied by ordinary control decoding.','Actual negatives must reject canonical accidental definition/alias, FUNC/ABS/type/size/other promotion, extra storage, missing/changed controls and ownHI/LOW or RAM-offset mistakes.'],new_engine_model_required=False,new_native_integration_receipt_available=False,original_C_ABI_proved=False,original_ROM_carrier_available=False,canonical_contracts_closed=0,native_BIN=False,target_ready=False,target_executed=False,emulation=False,network=False,hardware=False,ROOT_written=False,D_written=False,inputs=sorted(inputs.values(),key=lambda x:x['path']))
    out.update(actual_canonical_opaque_matrix=canonical,existing_RO_point_identities=existing_points,independent_consumer_proof_sha256=sha(read(consumer_dir/'review.json')),independent_storage_map_sha256=sha(read(consumer_dir/'storage-map.json')),frozen_engine_sha256=sha(engine),engine_source_gates=dict(provider_type_size_checked_at=363,frontier_by_explicit_symbol_set_at=323),baseline_snapshot_dependency_frontier_not_a_claim_about_future_native_stage=True)
    out['inputs']=sorted(inputs.values(),key=lambda x:x['path'])
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=W);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
    if a.write and (HERE/'final-audit.json').exists():raise ValueError('Refuse-sealed-contract-write')
    r=build(a.workspace.resolve());raw=(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    if a.write:(HERE/'contract.json').write_bytes(raw)
    elif (HERE/'contract.json').read_bytes()!=raw:raise ValueError('Readonly-byte-exact-contract')
    if a.check and (HERE/'final-audit.json').exists():
        import hashlib
        seal=json.loads((HERE/'final-audit.json').read_bytes())
        if not seal['passed']or not seal['sealed']:raise ValueError('Final-contract-seal')
        for x in seal['members']:
            b=(HERE/x['path']).read_bytes()
            if len(b)!=x['bytes']or hashlib.sha256(b).hexdigest()!=x['sha256']:raise ValueError('Every-sealed-contract-member')
    import hashlib
    print(json.dumps(dict(passed=True,integration_passed=None,readonly_byte_exact=bool(a.check),contract_sha256=hashlib.sha256(raw).hexdigest(),bytes=r['original_conditional_unique_bytes'],instructions=r['original_conditional_instruction_starts'],ranges=len(r['physical_union_fragments']),missing_direct_entries=len(r['required_missing_direct_target_entries']))))


if __name__=='__main__':
    try:main()
    except Exception as error:print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
