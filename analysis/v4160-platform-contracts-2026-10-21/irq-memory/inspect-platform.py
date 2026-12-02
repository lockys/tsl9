"""Bounded ID2966 platform evidence. Static parsing/disassembly only.

No CPU interpreter, target execution, host MMIO, network, or firmware output.
--check rederives the machine evidence without changing any file.
"""
from pathlib import Path
import argparse, copy, hashlib, importlib.util, json, runpy, struct, subprocess, sys
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
W = OUT.parents[2]
ROOT = W / 'experiments/tsl9-v4160-startup'
FW = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT = ROOT / 'build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
OLD = W / 'apk-analysis/tsl9-v4160-platform-2026-10-20'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA = lambda b: hashlib.sha256(b).hexdigest()
S = lambda n, width: n - (1 << width) if n & (1 << (width - 1)) else n


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def pinned(path, digest):
    raw = path.read_bytes()
    need(SHA(raw) == digest, 'pin: ' + str(path))
    return raw


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def ref(path):
    name=path.relative_to(W).as_posix() if path.is_relative_to(W) else str(path)
    return dict(path=name, bytes=path.stat().st_size, sha256=SHA(path.read_bytes()))


def r2_rows(start, size, firmware):
    p = subprocess.run([str(R2), '-n', '-q', '-a', 'riscv', '-b', '32', '-m', '0x8000',
                        '-c', f'pDj {size} @ {start}', '-c', 'q', str(FW)],
                       capture_output=True, encoding='utf-8', timeout=40, check=True)
    result = []
    for i in json.loads(p.stdout):
        va = i.get('addr', i.get('offset'))
        need(start <= va < start + size, 'r2 bounded address')
        raw = firmware[va - 0x8000: va - 0x8000 + i['size']]
        need(raw.hex() == i['bytes'], 'fresh r2 raw bytes')
        result.append(dict(VA=va, size=i['size'], raw_hex=raw.hex(), disassembly=i['opcode']))
    need(sum(i['size'] for i in result) == size and result[0]['VA'] == start, 'exact r2 partition')
    need(all(a['VA'] + a['size'] == b['VA'] for a, b in zip(result, result[1:])), 'no disassembly holes')
    return result


def memory_operand(raw):
    """Decode only load/store field encodings, never execute an instruction."""
    x = int.from_bytes(raw, 'little')
    if len(raw) == 4:
        op = x & 127
        if op == 3:
            return 'read', (x >> 15) & 31, S(x >> 20, 12), 1 << ((x >> 12) & 3)
        if op == 35:
            return 'write', (x >> 15) & 31, S(((x >> 25) << 5) | ((x >> 7) & 31), 12), 1 << ((x >> 12) & 3)
    q, f = x & 3, x >> 13
    if len(raw) == 2 and q == 0 and f in [2, 6]:
        off = ((x >> 5) & 1) << 6 | ((x >> 10) & 7) << 3 | ((x >> 6) & 1) << 2
        return ('read' if f == 2 else 'write'), 8 + ((x >> 7) & 7), off, 4
    if len(raw) == 2 and q == 2 and f == 2:
        off = ((x >> 12) & 1) << 5 | ((x >> 4) & 7) << 2 | ((x >> 2) & 3) << 6
        return 'read', 2, off, 4
    if len(raw) == 2 and q == 2 and f == 6:
        return 'write', 2, ((x >> 9) & 15) << 2 | ((x >> 7) & 3) << 6, 4
    return None


def contract_gate(c, fields, ios):
    """Check semantic fields against decoded source evidence, not passed flags."""
    need(c['first_poll']['counter_compare'] == fields['counter_compare'], 'source counter comparison')
    need(c['first_poll']['ready_mask'] == fields['ready_mask'], 'source ready mask')
    need(c['first_poll']['condition_stack_words_live'] is True, 'live stack conditions')
    need(c['first_poll']['fresh_post_poll_read_PC'] == 0x187bc, 'fresh status read')
    need(c['cold_tail'] == [0x18830, 0x18832, 0x187ca], 'post-return cold tail')
    need(c['same_value_writes'] == [0x187de, 0x187e2], 'two same-value writes')
    need(c['deferred_mask']['AND_PC'] == 0x187ee and c['deferred_mask']['write_PC'] == 0x187f0,
         'do not apply mask before source AND')
    need(c['deferred_mask']['value'] == fields['deferred_mask'], 'decoded AND mask')
    need([x['source_iteration_limit'] for x in c['later_polls']] == [None, None], 'source unbounded polls')
    need(c['IO_PC_order_static'] == [x['PC'] for x in ios], 'all source I/O sites/order retained')
    need(c['source_a0_return_value_defined'] is False, 'no invented result register')
    need(c['model_observer_budget_is_source_timeout'] is False, 'observer is not firmware timeout')
    need(c['physical_clock_frequency_proved'] is False, 'no frequency claim')
    need(c['IO_order_is_execution_trace'] is False, 'site order is not one runtime trace')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true'); args = ap.parse_args()
    raw = pinned(FW, '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667')
    need(len(raw) == 76800, 'source length')
    pinned(RECEIPT, 'be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29')
    receipt = load(RECEIPT); allocations = receipt['allocations']
    need(len(allocations) == 640 and receipt['modes']['c']['relocations'] == 8107, 'current640/8107')
    clockpath = OLD / 'clock-review/review.json'
    pinned(clockpath, 'aaf96bd7d21e9d30c0c068f90a8be8d5d9a5f117482f7a118da9b0fbb3d5ed2e')
    prior = load(clockpath)
    vpath = OLD / 'vector-review/vector-review.json'
    pinned(vpath, '926e3cc72e1b5e37d6a043199ea77c7bc89f33c4d075542fa05958b036ff48c4')
    vr = load(vpath)
    rows = r2_rows(0x1874a, 234, raw); bypc = {i['VA']: i for i in rows}
    need(len(rows) == 93 and SHA(raw[0x1074a:0x10834]) == 'e0debe8b77025cfb56144045a0aa7524b7a2cd2ad0bd3daa2d880408ad9758f5', '93 clock instructions')
    need([(i['VA'], i['size'], i['raw_hex']) for i in rows] ==
         [(i['VA'], i['size'], i['bytes']) for i in prior['instruction_partition']], 'independent prior partition equality')
    spec = importlib.util.spec_from_file_location('static_flow', OLD / 'vector-review/review-vectors.py')
    flow = importlib.util.module_from_spec(spec); spec.loader.exec_module(flow); flow.B = raw
    todo = [0x1874a]; visited = set(); controls = []
    while todo:
        pc = todo.pop()
        if pc in visited: continue
        need(pc in bypc, 'clock CFG remains in exact instruction partition')
        width, kind, edges, call = flow.flow(pc); need(call is None, 'clock no calls')
        visited.add(pc)
        need(kind not in ['unsupported_or_invalid', 'indirect_tail'], 'clock terminal supported')
        if kind in ['conditional_branch', 'direct_jump']:
            controls.append(dict(PC=pc, kind=kind, targets=edges))
        todo.extend(edges)
    need(visited == set(bypc), 'all234 bytes reachable including cold tail; no filled holes')
    need(len(controls) == 7 and bypc[0x1882e]['raw_hex'] == '8280', 'seven encoded controls, RET')
    # Immediate extraction is deliberately numeric, independent of r2 names/comments.
    bits = lambda pc: int.from_bytes(bytes.fromhex(bypc[pc]['raw_hex']), 'little')
    lui = lambda pc: bits(pc) & 0xfffff000
    ci = lambda pc: S(((bits(pc) >> 12) & 1) << 5 | ((bits(pc) >> 2) & 31), 6)
    fields = dict(counter_compare=(ci(0x187a0) << 12) & 0xffffffff,
                  ready_mask=lui(0x1875e), initial_CFGR_mask=lui(0x18750),
                  reset_CTLR_mask=(lui(0x18768) + ci(0x1876c)) & 0xffffffff,
                  bypass_mask=(lui(0x18774) + ci(0x18778)) & 0xffffffff,
                  initial_pll_mask=(lui(0x18780) + ci(0x18784)) & 0xffffffff,
                  deferred_mask=(lui(0x187d8) + ci(0x187dc)) & 0xffffffff,
                  pll_config_OR=lui(0x187f4), interrupt_write=lui(0x1878a),
                  pll_enable_mask=lui(0x187fe))
    need(fields == dict(counter_compare=4096,ready_mask=0x20000,initial_CFGR_mask=0xf8ff0000,
          reset_CTLR_mask=0xfef6ffff,bypass_mask=0xfffbffff,initial_pll_mask=0xff80ffff,
          deferred_mask=0xffc0ffff,pll_config_OR=0x290000,interrupt_write=0x9f0000,pll_enable_mask=0x1000000), 'all decoded masks')
    ios = []
    for row in rows:
        mem = memory_operand(bytes.fromhex(row['raw_hex']))
        if mem is None: continue
        direction, reg, offset, width = mem
        need(width == 4 and reg in [2,13,15], 'all clock memory field widths/bases')
        ios.append(dict(PC=row['VA'],direction=direction,width=width,base_register=reg,
                        address=(0x40021000 + offset) if reg != 2 else None,
                        frame_SP_offset=offset if reg == 2 else None,raw_hex=row['raw_hex']))
    mmio = [i for i in ios if i['base_register'] != 2]
    need(len(mmio) == 33, '33 source MMIO sites')
    need([(i['PC'],i['address']) for i in mmio] == [(i['VA'],i['numeric_address']) for i in prior['MMIO_accesses']], 'decoded operands agree with original numeric sites')
    c = dict(first_poll=dict(counter_compare=4096,ready_mask=0x20000,
             condition_stack_words_live=True,counter_word_frame_offset=8,status_word_frame_offset=12,
             fresh_post_poll_read_PC=0x187bc,
             conditional_bound='4096 samples only if the initialized stack counter is not externally changed; stack loads/stores remain observable'),
             cold_tail=[0x18830,0x18832,0x187ca], same_value_writes=[0x187de,0x187e2],
             deferred_mask=dict(value=0xffc0ffff,AND_PC=0x187ee,write_PC=0x187f0),
             later_polls=[dict(read_PC=0x18806,branch_PC=0x1880c,mask=0x2000000,source_iteration_limit=None),
                          dict(read_PC=0x18824,branch_PC=0x18828,mask=12,compare=8,source_iteration_limit=None)],
             IO_PC_order_static=[i['PC'] for i in ios],source_a0_return_value_defined=False,
             IO_order_is_execution_trace=False,
             model_observer_budget_is_source_timeout=False,physical_clock_frequency_proved=False,
             host_interface=dict(numeric_read32_write32=True,source_PC_tags=True,entry_SP_parameter=True,
                shared_backend_for_stack_and_MMIO=True,unknown_value_mask=True,
                unsigned_modulo_32bit_arithmetic=True,ordinary_C_ISR_ABI_assumed=False))
    contract_gate(c, fields, ios)
    mutants = [ ('counter_131072',lambda x:x['first_poll'].__setitem__('counter_compare',131072)),
                ('cached_poll_status',lambda x:x['first_poll'].__setitem__('fresh_post_poll_read_PC',0x187a2)),
                ('cached_stack_condition',lambda x:x['first_poll'].__setitem__('condition_stack_words_live',False)),
                ('omit_same_value_write',lambda x:x.__setitem__('same_value_writes',[0x187e2])),
                ('early_mask',lambda x:x['deferred_mask'].__setitem__('write_PC',0x187de)),
                ('omit_cold_tail',lambda x:x.__setitem__('cold_tail',[])),
                ('finite_PLL_timeout',lambda x:x['later_polls'][0].__setitem__('source_iteration_limit',4096)),
                ('finite_switch_timeout',lambda x:x['later_polls'][1].__setitem__('source_iteration_limit',4096)),
                ('invent_result',lambda x:x.__setitem__('source_a0_return_value_defined',True)),
                ('source_operation_loss',lambda x:x['IO_PC_order_static'].pop()) ]
    rejected = []
    for name, change in mutants:
        candidate = copy.deepcopy(c); change(candidate)
        try: contract_gate(candidate, fields, ios)
        except AssertionError as ex: rejected.append(dict(name=name,rejected=True,reason=str(ex)))
        else: raise AssertionError('semantic counterfixture accepted: '+name)
    # Every selected original capture is checked against current actual C/C++ ET_REL and witness.
    ELF = runpy.run_path(str(ROOT/'verify.py'))['ELF']; actual = {}
    selected = [(0x8038,328),(0x8448,78),(0x8498,134),(0x186aa,138),(0x18734,4),
                (0x18738,4),(0x1873c,2),(0x1873e,12),(0x1874a,234)]
    for mode in ['c','cpp']:
        opath=Path(receipt['modes'][mode]['integrated_object']); obj=ELF(opath)
        need(len(obj.relocations)==8107,'actual complete current relocation count')
        witness_path=opath.parent/'ADDRESS-WITNESS-ONLY.elf'; wit=ELF(witness_path)
        need(SHA(opath.read_bytes())==receipt['modes'][mode]['integrated_sha256'],'actual object pin')
        need(SHA(witness_path.read_bytes())==receipt['modes'][mode]['numeric_witness_sha256'],'actual witness pin')
        checks=[]
        for va,size in selected:
            owners=[(n,a) for n,a in allocations.items() if a['kind']!='RAM' and a['originalVA']<=va and va+size<=a['originalVA']+a['bytes']]
            need(len(owners)==1,'one actual storage owner')
            n,a=owners[0];s=obj.byname[n];v=wit.byname[n];off=va-a['originalVA'];data=raw[va-0x8000:va-0x8000+size]
            need(s['data'][off:off+size]==data and v['data'][off:off+size]==data and v['address']==a['originalVA'],'actual captured original bytes and VA')
            checks.append(dict(originalVA=va,bytes=size,section=n,section_offset=off,sha256=SHA(data)))
        ram=obj.byname['.bss.tsl9v4160.ram'];sym=obj.symbol['__tsl9v4160_ram'];sp=obj.symbol['__tsl9v4160_sp_address']
        need(ram['type']==8 and ram['size']==35160 and sym['index']==ram['index'] and sym['type']==1 and sym['size']==35160,'real carrier OBJECT')
        need(sp['index']==0xfff1 and sp['value']==0x20010000 and sp['type']==0 and sp['size']==0,'SP address only')
        vsym=obj.symbol['__tsl9v4160_vector_base'];vsec=obj.byname['.rodata.tsl9v4160.vector_capture']
        need(vsym['index']==vsec['index'] and vsym['value']==0 and vsym['type']==0 and vsym['size']==0,'vector base is only capture address identity')
        cr=[x for x in obj.relocations if x['section']=='.text.tsl9v4160.clock']
        need(len(cr)==7,'actual clock7 semantic control relocs')
        normalized=[]
        for rr in cr:
            symbol=obj.symbols[rr['symbol_index']];section=obj.sections[symbol['index']]
            need(section['name'] in allocations,'clock target has actual section')
            target=allocations[section['name']]['originalVA']+symbol['value']+rr['addend']
            pc=0x1874a+rr['offset'];edge=next(x for x in controls if x['PC']==pc)
            need(target==edge['targets'][0] and rr['type']==(45 if edge['kind']=='direct_jump' else 44 if pc==0x187b0 else 16),'clock semantic target exact')
            normalized.append(dict(PC=pc,type=rr['type'],target_originalVA=target))
        actual[mode]=dict(object=ref(opath),witness=ref(witness_path),captures=checks,clock_relocations=normalized,
                          RAM_NOBITS_bytes=35160,SP_is_allocated_storage=False,vector_base_is_complete_table_OBJECT=False)
    reset_rows=r2_rows(0x186aa,138,raw)
    handler_restore=r2_rows(0x8448,78,raw);handler_save=r2_rows(0x8498,134,raw)
    stubs=r2_rows(0x18734,22,raw)
    word=lambda pc:struct.unpack_from('<I',raw,pc-0x8000)[0]
    pcrel=lambda hi,lo:(hi+(word(hi)&0xfffff000)+S(word(lo)>>20,12))&0xffffffff
    addresses=dict(GP=pcrel(0x186aa,0x186ae),SP=pcrel(0x186b2,0x186b6),
                   initializer=pcrel(0x186ba,0x186be),BSS_end=pcrel(0x186e2,0x186e6),
                   vector=pcrel(0x18710,0x18714),main=pcrel(0x18724,0x18728))
    need(addresses==dict(GP=0x20004000,SP=0x20010000,initializer=0x1ab60,BSS_end=0x2000c958,vector=0x8038,main=0x9008),'reset numeric PC-relative addresses')
    # Bind every stated CSR operation to actual CSR/rs1/funct3 fields.
    for pc,csr,rs1,operation in [(0x186fa,0xbc0,5,1),(0x18700,0x804,5,1),
                               (0x1870c,0x300,5,2),(0x1871c,0x305,5,1),
                               (0x1872c,0x341,5,1),(0x844c,0x804,11,2),(0x8452,0x341,11,1)]:
        x=word(pc)
        need(x&127==0x73 and x>>20==csr and (x>>15)&31==rs1 and (x>>12)&7==operation,
             'raw CSR fields '+hex(pc))
    need(raw[0x106f8:0x106fa].hex()=='fd42' and raw[0x106fe:0x10700].hex()=='8d42','CSR input LI31/LI3')
    need((word(0x18704)&0xfffff000)+S(word(0x18708)>>20,12)==0x1888,'mstatus numeric OR input')
    need(word(0x18718)&127==0x13 and (word(0x18718)>>12)&7==6 and word(0x18718)>>20==3,'mtvec OR3')
    for pc in [0x18734,0x18738,0x18746,0x8492,0x851a]:
        need(word(pc)==0x30200073,'raw MRET '+hex(pc))
    words=list(struct.unpack_from('<82I',raw,0x38))
    need(words[0]==0x8000 and words[2:4]==[0x18738,0x1873c] and words[70:]==[0]*12,'captured vector facts')
    need(raw[0x1073e:0x1074a].hex()=='b7070020dc43829773002030','RAM4 stub original bits')
    # Exact field checks for the IRQ callback source: ADDI a1,gp,384; LW a0,0(a1).
    w=word(0x84d4);need(w&127==0x13 and (w>>7)&31==11 and (w>>15)&31==3 and S(w>>20,12)==384,'handler GP-relative source')
    need(memory_operand(raw[0x4d8:0x4da])==('read',11,0,4),'handler callback load')
    frames=dict(restore_8448=dict(range=[0x8448,0x8496],frame_bytes=128,frame_created_locally=False,
                  saved_MEPC_read_PC=0x8450,saved_MEPC_frame_offset=0,MEPC_write_PC=0x8452,
                  CSR804_set_PC=0x844c,CSR804_OR_mask=32,SP_restore_PC=0x8490,MRET_PC=0x8492,
                  frame_producer_proved=False,raw_instructions=handler_restore),
                save_8498=dict(range=[0x8498,0x851e],frame_bytes=128,frame_created_locally=True,
                  SP_decrement_PC=0x8498,callback_address_expression='GP+384',callback_numeric_address=0x20004180,
                  callback_load_PC=0x84d8,indirect_call_PC=0x84da,call_return_PC=0x84de,
                  saved_MEPC_written_locally=False,SP_restore_PC=0x8518,MRET_PC=0x851a,
                  callback_target_lifetime_proved=False,raw_instructions=handler_save),
                ordinary_C_interrupt_signature_equivalence_proved=False)
    platform=dict(reset_addresses=addresses,mtvec_written_numeric=0x803b,mtvec_mode_3_semantics_proved=False,
       csr_writes=[dict(PC=0x186fa,CSR=0xbc0,value=31,operation='write',semantics_proved=False),
                   dict(PC=0x18700,CSR=0x804,value=3,operation='write',semantics_proved=False),
                   dict(PC=0x1870c,CSR=0x300,value=0x1888,operation='OR via CSRRS',semantics_proved=False)],
       captured_vector=dict(start=0x8038,end_exclusive=0x8180,bytes=328,words=82,nonzero_words=sum(x!=0 for x in words),
         trailing_zero_words=12,last_nonzero_index=69,sha256=SHA(raw[0x38:0x180]),full_hardware_table_proved=False,actual_IRQ_count_proved=False),
       local_stubs=stubs,RAM4_callback=dict(load_PC=0x18742,call_PC=0x18744,return_PC=0x18746,
          MRET_PC=0x18746,pointer_storage_address=0x20000004,actual_pointer_value_proved=False),
       RAM=dict(carrier_start=0x20004000,carrier_end_exclusive=0x2000c958,carrier_bytes=35160,
          initialized_bytes=128,zero_fill_bytes=35032,SP_numeric=0x20010000,
          gap_after_carrier_to_SP_bytes=0x36a8,clock_word_addresses_if_this_SP=[0x2000fff8,0x2000fffc],
          gap_is_allocated_stack=False,physical_capacity_proved=False,low_RAM_ownership_proved=False),
       IRQ_frames=frames,reset_instructions=reset_rows,interrupt_interleaving_excluded=False,
       board_identity_proved=False,physical_clock_frequency_proved=False,IRQ_ABI_proved=False)
    write_relations=[
        (0x1874e,0x1875a,0xffffffff,1),(0x1875c,0x18764,0xf8ff0000,0),
        (0x18766,0x18770,0xfef6ffff,0),(0x18772,0x1877c,0xfffbffff,0),
        (0x1877e,0x18788,0xff80ffff,0),(None,0x1878e,0,0x9f0000),
        (0x18794,0x1879a,0xffffffff,0x10000),(0x187d6,0x187de,0xffffffff,0),
        (0x187e0,0x187e2,0xffffffff,0),(0x187e4,0x187ea,0xffffffff,0x400),
        (0x187ec,0x187f0,0xffc0ffff,0),(0x187f2,0x187fa,0xffffffff,0x290000),
        (0x187fc,0x18804,0xffffffff,0x1000000),(0x18810,0x18818,0xfffffffc,0),
        (0x1881a,0x18820,0xffffffff,2)]
    need({w for r,w,k,s in write_relations}=={x['PC'] for x in mmio if x['direction']=='write'},'every MMIO write expression')
    relations=[dict(read_PC=r,write_PC=w,keep_mask=k,OR_mask=s,
                   expression='(fresh_read_at_read_PC & keep_mask) | OR_mask' if r else 'OR_mask constant',
                   same_value_write=bool(r and k==0xffffffff and s==0)) for r,w,k,s in write_relations]
    # Archived primary source mapping: record local line spans, bytes and URLs, not a live lookup.
    hw=W/'apk-analysis/tsl9-function-hardware/hardware';pl=W/'apk-analysis/tsl9-function-hardware/third-round/platform'
    header=hw/'wch-ch32v20x.h';core=pl/'wch-core_riscv.h';rch=pl/'wch-ch32v20x_rcc.h'
    pinned(header,'f7afdff0cca29cea10ea104915a5a21675e49c980f07af789daf37ea80fd142b')
    pinned(core,'45c8d9ad9a1574199a3d145f6396434619ecff7282f61872625cc5504d76c35b')
    pinned(rch,'46e4d2b1ef799e7d2949cc0d8b8be4ea9ccf428cae4828001f2f26bd9c5156ee')
    pinned(hw/'wch-evaluation-reference-en.pdf','3452f99482c656a42432e0ec9f0e35d973da57f2c475855a0698a19dcbe6dfc0')
    macro_names=['RCC_BASE','RCC_HSION','RCC_HSEON','RCC_HSERDY','RCC_PLLON','RCC_PLLRDY','RCC_SW','RCC_SWS',
                 'HSE_STARTUP_TIMEOUT','RCC_PPRE1_DIV2','RCC_PLLSRC_HSE','RCC_PLLMULL12']
    text=header.read_text(encoding='utf-8').splitlines(); macros=[]
    for name in macro_names:
        found=[dict(line=i+1,text=s.strip()) for i,s in enumerate(text) if s.strip().startswith('#define '+name+' ')]
        need(len(found)==1,'unique candidate macro '+name);macros.append(dict(name=name,**found[0]))
    commit='baef0054588f4826548429ff4e7a9257d752ef2f'
    source_map=dict(schema='ID2966-platform-archived-source-map-v1',sources=[ref(header),ref(core),ref(rch),ref(hw/'official-source-manifest.json'),ref(pl/'source-manifest.json')],
       archived_primary_URLs=[f'https://raw.githubusercontent.com/openwch/ch32v20x/{commit}/EVT/EXAM/SRC/Peripheral/inc/ch32v20x.h',
                             f'https://raw.githubusercontent.com/openwch/ch32v20x/{commit}/EVT/EXAM/SRC/Core/core_riscv.h'],
       candidate_macros=macros,source_line_spans=dict(RCC_TypeDef=[461,476],memory_map=[817,824],D8W_IRQ_enum=[125,135],
          HSE_variant_macros=[19,44],PFIC=[77,120],CSR804_candidate_comment=[268,272],VTF_candidate_API=[345,359]),
       evaluation_reference=dict(PDF=ref(hw/'wch-evaluation-reference-en.pdf'),physical_page=4,
          saved_render=ref(hw/'wch-evaluation-reference-page4.png'),part_label='CH32V208WBU6',
          proves='WCH evaluation-board document uses this part; not TSL9 board/BOM evidence'),
       missing_primary_evidence=['physical TSL9 chip marking/BOM','actual board oscillator and routing','target flash/SRAM capacity or die identification',
          'actual resident implementation/ABI','mtvec mode3 and vendor exception-entry frame specification','actual clock ready/switch hardware behavior'],
       failed_datasheet_download_is_not_datasheet=True,candidate_header_is_target_identity_proof=False,network=False)
    report=dict(schema='ID2966-source-bound-platform-contract-v1',passed=True,firmware=ref(FW),baseline_receipt=ref(RECEIPT),
       source_evidence=[ref(clockpath),ref(vpath),ref(OLD/'vector-review/review-vectors.py'),ref(ROOT/'verify.py'),ref(ROOT/'src/clock.c'),ref(ROOT/'src/startup.c')],
       tools=[ref(R2)],clock=dict(start=0x1874a,end_exclusive=0x18834,bytes=234,instructions=rows,
         sha256=SHA(raw[0x1074a:0x10834]),instruction_count=93,decoded_fields=fields,
         IO_sites=ios,MMIO_site_count=33,stack_site_count=len(ios)-33,control_flow=sorted(controls,key=lambda x:x['PC']),
         MMIO_write_relations=relations,
         complete_captured_CFG=True,holes=0,no_call_instructions=True,typed_contract=c,semantic_counterfixtures=rejected),
       platform=platform,current_actual=actual,target_executed=False,emulation=False,network=False,hardware=False,
       physical_platform_compatibility_proved=False,native_BIN=False)
    for name,value in [('contract.json',report),('source-map.json',source_map)]:
        path=OUT/name;encoded=(json.dumps(value,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
        if args.check:need(path.read_bytes()==encoded,'readonly rederived '+name)
        else:path.write_bytes(encoded)
    if args.check and (OUT/'seal.json').exists():
        seal=load(OUT/'seal.json')
        need(seal['schema']=='ID2966-irq-memory-source-contract-seal-v1','seal schema')
        for name, metadata in seal['files'].items():
            path=OUT/name
            need(path.parent==OUT and path.is_file(),'bounded seal member')
            need(path.stat().st_size==metadata['bytes'] and SHA(path.read_bytes())==metadata['sha256'],'sealed member '+name)
    print(json.dumps(dict(passed=True,clock_bytes=234,instructions=93,MMIO_sites=33,stack_sites=len(ios)-33,
             semantic_counterfixtures_rejected=len(rejected),current_modes=['C11','C++17'],check=args.check,physical_platform_compatibility_proved=False)))


if __name__=='__main__': main()
