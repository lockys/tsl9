"""Read actual complete native objects and LLVM logs, without linking or executing."""
import hashlib
from pathlib import Path
import readers
import contracts

KEYS = ('PC', 'op', 'rd', 'rs1', 'rs2', 'immediate', 'target', 'memory_width')


def inspect(root, path, log=None):
    reader, fields, llvm, ctx, prior_ir = readers.context(root)
    e = ctx['ELF'](path)
    functions = [f for f in e.symbols if f['info'] & 15 == 2 and f['size']]
    allocations = [s for s in e.sections if s['flags'] & 2 and s['size']]
    names = set(prior_ir.HELPERS + [prior_ir.WRITE, prior_ir.TIMER])
    readers.need(e.kind == 1 and e.flags == 1 and len(functions) == len(allocations) == 8
                 and {f['name'] for f in functions} == names, 'RV32/RVC ET_REL with every genuine function/allocation')
    readers.need(all(f['info'] == 18 and f['other'] == 0 and f['value'] == 0
                     and f['size'] == e.sections[f['index']]['size'] for f in functions)
                 and {f['index'] for f in functions} == {s['index'] for s in allocations}
                 and all(s['type'] == 1 and s['flags'] == 6 for s in allocations), 'Eight complete GLOBAL FUNC code allocations, no hidden data')
    readers.need(not any(s['name'] and s['index'] == 0 for s in e.symbols)
                 and not any(s['info'] >> 4 and s['index'] == 0xfff1 for s in e.symbols), 'UND0/global ABS0; no fabricated provider')
    parsed = reader.parse_sections(Path(log).read_text(), llvm) if log is not None else None
    facts, machine, blobs = [], {}, {}
    for f in functions:
        name, section = f['name'], e.sections[f['index']]
        blob = e.function_bytes(f)
        rows = fields['rows'](blob, 0, ctx)
        if parsed is not None:
            readers.need([{k: v for k, v in x.items() if k != 'offset'} for x in rows] == parsed[section['name']],
                         'Every raw instruction operand agrees with complete LLVM text ' + name)
        machine[name], blobs[name] = rows, blob
        facts.append(dict(name=name, bytes=len(blob), instructions=len(rows), code_sha256=hashlib.sha256(blob).hexdigest(),
                          own_written_GPRs=sorted({x['rd'] for x in rows if x['rd'] not in (None, 0)}),
                          stack_accesses=[{k: x[k] for k in KEYS} for x in rows if x['memory_width'] and x['rs1'] == 2]))
    if parsed is not None:
        readers.need(set(parsed) == {s['name'] for s in allocations}, 'Full LLVM allocation coverage')
    refs = []
    for r in e.relocations:
        readers.need(r['symbol']['name'] in names and r['symbol']['index'] not in (0, 0xfff1)
                     and r['addend'] == 0 and r['type'] in (17, 19), 'Real defined provider entry and admitted CALL/JAL relocation')
        refs.append(dict(owner=r['owner'], offset=r['offset'], type=r['type'], target=r['symbol']['name'], addend=r['addend']))
    quarter = '.text.' + contracts.QUARTER
    write = '.text.' + prior_ir.WRITE
    readers.need([r['target'] for r in refs if r['owner'] == quarter] == contracts.CALLEES
                 and all(r['type'] == 17 for r in refs if r['owner'] == quarter), 'Five actual quarter JAL providers agree with declarations')
    write_targets = ['tsl9_flash_unlock_18e98', 'tsl9_flash_erase_18ec4', 'tsl9_flash_program_18ef2', 'tsl9_flash_lock_18eb6', prior_ir.TIMER]
    readers.need([r['target'] for r in refs if r['owner'] == write] == write_targets
                 and all(r['type'] == 19 for r in refs if r['owner'] == write) and len(refs) == 10, 'Five genuine C CALL_PLT providers; no other relocations')
    for r in refs:
        name = r['owner'].removeprefix('.text.')
        row = next(x for x in machine[name] if x['PC'] == r['offset'])
        if r['type'] == 17:
            readers.need(row['op'] == 'jal' and row['rd'] == 1, 'ASM call actually writes RA')
        else:
            nextrow = next(x for x in machine[name] if x['PC'] == r['offset'] + 4)
            readers.need(row['op'] == 'auipc' and row['rd'] == 1 and nextrow['op'] == 'jalr'
                         and nextrow['rd'] == nextrow['rs1'] == 1, 'Actual C CALL_PLT has genuine AUIPC/JALR RA pair')
    result = dict(object_sha256=readers.sha(path), functions=facts, global_functions=8,
                  allocated_bytes=sum(s['size'] for s in allocations), instructions=sum(f['instructions'] for f in facts),
                  UND=0, RELA=len(refs), global_ABS=0, relocations=refs, every_allocated_instruction_decoded=True,
                  LLVM_full_operand_comparison=parsed is not None)
    return result, machine, blobs, fields, ctx, prior_ir
