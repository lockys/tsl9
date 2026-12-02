#!/usr/bin/env python3
"""Offline identity checks on pinned pre-existing selected links, not target execution."""
import hashlib, json, struct, sys, types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = json.loads((HERE / 'pins.json').read_text())

def need(ok, message):
    if not ok: raise ValueError(message)

def load(path, source):
    module = types.ModuleType('evidence_' + path.stem)
    module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module

class Snapshot:
    """Provide the parser's read_bytes interface from already pinned bytes."""
    def __init__(self, data):
        self.data = data

    def read_bytes(self):
        return self.data

def rejects(objects, final, case, expected, extra_units=()):
    try: verify(objects, final, case, extra_units)
    except ValueError as exc:
        need(str(exc) == expected, 'wrong rejection: '+str(exc)+'; expected '+expected)
    else: raise ValueError('accepted mutation; expected '+expected)

# owner suffix, offset, relocation type, definition unit, symbol, definition section,
# section-relative value, size, binding, type, output section and expected S.
P = 'tsl9_feature_state_records_'
E = 'tsl9_feature_external_'
ROWS = [
 ('10944',8,23,'owner',P+'provider_105c4','105c4',0,12,1,2,'target',0x105c4),
 ('10944',12,24,'owner','.Lfeature_state_records_literal_1094c','10944',8,0,0,0,'caller_a',0x1094c),
 ('10944',18,17,'callback',E+'1083c','1083c',0,12,1,2,'trampoline_a',0x1083c),
 ('10bbe',0,17,'owner',P+'provider_107c6','107c6',0,18,1,2,'trampoline_b',0x107c6),
 ('10bde',6,23,'owner',P+'provider_105c4','105c4',0,12,1,2,'target',0x105c4),
 ('10bde',10,24,'owner','.Lfeature_state_records_literal_10be4','10bde',6,0,0,0,'caller_b',0x10be4),
 ('10bde',24,45,'owner',P+'block_10bbe','10bbe',0,4,1,2,'tail',0x10bbe),
 ('105d0',4,44,'owner',P+'block_105e8','105e8',0,4,1,2,'neighbor_branch',0x105e8),
 ('105e8',2,45,'owner',P+'block_105e4','105e4',0,4,1,2,'neighbor_return',0x105e4),
]
SECTIONS = {'105c4': P+'provider_105c4', '107c6': P+'provider_107c6',
 '1083c': E+'1083c', '10944': E+'10944', '10bbe': P+'block_10bbe',
 '10bde': P+'block_10bde', '105d0': P+'provider_105d0',
 '105e8': P+'block_105e8', '105e4': P+'block_105e4'}
SELECTED = set(SECTIONS)

def units_for(case):
    return ['original' if case == 'original' else 'split', 'callback'] + ([] if case == 'original' else ['used'])

def local_identity(objects, units, name, unit, defining, ref):
    matches = [(u, s) for u in units for s in objects[u]['symbols'] if s['name'] == name]
    need(len(matches) == 1, 'local identity/multiplicity')
    need(matches[0][0] == unit and defining == unit, 'local definition owner')
    need(matches[0][1] is ref and ref['shndx'] != 0, 'local identity/multiplicity')
    return ref

def verify(objects, final, case, extra_units=()):
    units = units_for(case) + list(extra_units)
    owner = units[0]
    records = []
    # Inventory all same-suffix text sections, including those with no relocations.
    for suffix, name in SECTIONS.items():
        expected_unit = 'callback' if suffix == '1083c' else ('used' if case == 'split' and suffix == '105c4' else owner)
        matches = [(u, s) for u in units for s in objects[u]['sections']
                   if s['name'].startswith('.text.') and s['name'].rsplit('_', 1)[-1] == suffix]
        need(len(matches) == 1 and matches[0][0] == expected_unit and
             matches[0][1]['name'] == '.text.' + name and
             matches[0][1]['index'] == objects[expected_unit]['sections'].index(matches[0][1]),
             'selected section inventory/owner/index '+suffix)
    for unit in units:
        obj = objects[unit]
        for sec in obj['sections']:
            need(sec['type'] in {0,1,2,3,4,8,9,0x70000003,0x6fff4c03}, 'unknown section type')
        for rel in obj['relocations']:
            section = obj['sections'][rel['target']]
            suffix = section['name'].rsplit('_',1)[-1]
            if suffix not in SELECTED or not section['name'].startswith('.text.'): continue
            for r in rel['entries']:
                need(rel['type'] == 4 and r['addend'] == 0, 'relocation format/addend')
                matches = [x for x in ROWS if x[0:3] == (suffix,r['offset'],r['type'])]
                need(len(matches)==1, 'uncovered relocation')
                row = matches[0]
                _,_,typ,defunit,name,dsuffix,value,size,bind,stype,out,S = row
                need(r['offset'] + {17:4,23:4,24:4,44:2,45:2}[typ] <= section['size'], 'relocation bounds')
                need(unit == owner, 'unexpected relocation owner')
                ref = obj['symbols'][r['symbol_index']]
                need(ref['name']==name and ref['index']==r['symbol_index'] and
                     sum(s['name']==name for s in obj['symbols']) == 1, 'relocation symbol identity/index')
                defining = owner if defunit == 'owner' else defunit
                if case == 'split' and name == P+'provider_105c4': defining = 'used'
                if bind == 0:
                    definition = local_identity(objects, units, name, unit, defining, ref)
                else:
                    defs = [(u,s) for u in units for s in objects[u]['symbols'] if s['name']==name and s['shndx']!=0]
                    need(len(defs)==1 and defs[0][0]==defining, 'definition multiplicity/owner')
                    definition = defs[0][1]
                    if unit == defining:
                        need(ref['index']==definition['index'], 'reference definition index')
                    else:
                        need((ref['shndx'],ref['value'],ref['size'],ref['bind'],ref['type'],ref['other']) == (0,0,0,1,0,0), 'unsupported undefined reference')
                d = objects[defining]
                need(definition['index'] < len(d['symbols']) and d['symbols'][definition['index']] is definition, 'definition index')
                need(0 < definition['shndx'] < min(len(d['sections']),0xff00), 'special or undefined definition')
                sec = d['sections'][definition['shndx']]
                expected_section = '.text.'+name if bind else '.text.'+(E+'10944' if dsuffix=='10944' else P+'block_10bde')
                need(sec['name']==expected_section and sec['type']==1 and sec['flags']==6, 'definition section identity')
                need((definition['value'],definition['size'],definition['bind'],definition['type'],definition['other']) == (value,size,bind,stype,0), 'definition metadata')
                need(value+size <= sec['size'] and value < sec['size'], 'definition bounds')
                output = [s for s in final.sections if s['name']=='.out_'+out]
                need(len(output)==1 and output[0]['address']+value==S and output[0]['size']==sec['size'] and value+size<=output[0]['size'], 'linked section mapping')
                fs = [s for s in final.symbols if s['name']==name]
                need(len(fs)==1, 'linked symbol multiplicity')
                f=fs[0]
                need((f['index'],f['value'],f['size'],f['info'],f['other']) == (output[0]['index'],S,size,(bind<<4)|stype,0), 'linked symbol metadata')
                records.append({'site':suffix,'offset':r['offset'],'type':typ,'symbol_index':r['symbol_index'],'reference_unit':unit,'reference':ref,'definition_unit':defining,'definition':definition,'output_section':out,'resolved_S':S,'addend':0})
    need(len(records)==len(ROWS) and len({(r['site'],r['offset'],r['type']) for r in records})==len(ROWS), 'selected relocation coverage')
    return records

def main():
    blobs = {}
    for p, digest in PINS.items():
        data=(ROOT/p).read_bytes(); need(hashlib.sha256(data).hexdigest()==digest,'pin mismatch '+p); blobs[p]=data
    parser_path=ROOT/'experiments/v4160-105c4-addrsig-remap-next/probe.py'
    elf_path=ROOT/'analysis/v4160-irq-native-2026-10-21/compiler-review/elf32.py'
    source_by_path = {ROOT/p: data for p,data in blobs.items()}
    parser=load(parser_path, source_by_path[parser_path])
    elf=load(elf_path, source_by_path[elf_path])
    results={}
    for run in ('run-oejyaetb','run-upq1qo0p'):
        base=ROOT/'experiments/v4160-105c4-used-leaf-split-link-next'/run
        receipt=json.loads(source_by_path[base/'receipt.json'])
        need(receipt['selected_checks_passed'] is True, 'source receipt incomplete')
        objects={u:parser.inspect(source_by_path[base/(u+'.o')]) for u in ('original','split','callback','used')}
        results[run]={}
        for case in ('original','split'):
            final=elf.ELF(Snapshot(source_by_path[base/(case+'.elf')]))
            need(final.kind==2, 'linked ELF kind')
            results[run][case]=verify(objects,final,case)
            # Mutate parsed copies; each mutation must reject, including under -O.
            import copy
            for name in (P+'provider_105c4', E+'1083c'):
                row = next(r for r in results[run][case] if r['definition']['name'] == name)
                for mutation in ('cross-object duplicate', 'removed definition', 'wrong owner'):
                    bad = copy.deepcopy(objects)
                    du = row['definition_unit']; refunit = row['reference_unit']
                    sym = bad[du]['symbols'][row['definition']['index']]
                    # A synthetic non-reference unit is necessary for the two-unit original case.
                    bad['extra'] = {'sections': [], 'symbols': [], 'relocations': []}
                    need(sym['shndx'] != 0 and du != 'extra' and refunit != 'extra', 'mutation setup')
                    if mutation != 'removed definition':
                        moved = copy.deepcopy(sym); moved['index'] = 0
                        bad['extra']['symbols'].append(moved)
                    if mutation != 'cross-object duplicate': sym['shndx'] = 0
                    defs = [(u,s) for u in units_for(case)+['extra'] for s in bad[u]['symbols']
                            if s['name']==name and s['shndx'] != 0]
                    expected_units = ([du, 'extra'] if mutation == 'cross-object duplicate' else
                                      [] if mutation == 'removed definition' else ['extra'])
                    need(sorted(u for u,s in defs) == sorted(expected_units), 'mutation definition units')
                    need(all(sum(s['name']==name for s in bad[u]['symbols']) <= 1
                             for u in units_for(case)+['extra']), 'mutation reference-name uniqueness')
                    rejects(bad, final, case, 'definition multiplicity/owner', ('extra',))
            for name in ('.Lfeature_state_records_literal_1094c', '.Lfeature_state_records_literal_10be4'):
                row = next(r for r in results[run][case] if r['definition']['name'] == name)
                for mutation in ('duplicate', 'undefined', 'shadow'):
                    bad = copy.deepcopy(objects)
                    du = row['definition_unit']; sym = bad[du]['symbols'][row['definition']['index']]
                    if mutation == 'duplicate':
                        duplicate = copy.deepcopy(sym); duplicate['index'] = len(bad[du]['symbols'])
                        bad[du]['symbols'].append(duplicate)
                    elif mutation == 'undefined':
                        sym['shndx'] = 0
                    else:
                        section = copy.deepcopy(bad[du]['sections'][sym['shndx']])
                        suffix = section['name'].rsplit('_', 1)[-1]
                        section['name'] = '.text.shadow_' + suffix
                        section['index'] = len(bad[du]['sections']); bad[du]['sections'].append(section)
                    expected = {'duplicate': 'relocation symbol identity/index',
                                'undefined': 'local identity/multiplicity',
                                'shadow': 'selected section inventory/owner/index '+row['site']}[mutation]
                    rejects(bad, final, case, expected)
                # Exercise the same predicate independently: relocating a local definition
                # cannot pass the full verifier's earlier reference-name/index guard.
                bad = copy.deepcopy(objects)
                units = units_for(case); du = row['definition_unit']
                sym = bad[du]['symbols'][row['definition']['index']]
                need(local_identity(bad, units, name, du, du, sym) is sym, 'local positive control')
                other = next(u for u in units if u != du)
                section = copy.deepcopy(bad[du]['sections'][sym['shndx']])
                section['index'] = len(bad[other]['sections']); bad[other]['sections'].append(section)
                moved = copy.deepcopy(sym); moved['index'] = len(bad[other]['symbols'])
                moved['shndx'] = section['index']; bad[other]['symbols'].append(moved)
                sym['name'] = name + '.moved'
                matches = [(u, s) for u in units for s in bad[u]['symbols'] if s['name'] == name]
                need(len(matches) == 1 and matches[0][0] == other and matches[0][1] is moved and
                     moved['shndx'] > 0 and bad[other]['sections'][moved['shndx']] is section and
                     bad[other]['symbols'][moved['index']] is moved and sym['name'] != name,
                     'local wrong-owner mutation state')
                try: local_identity(bad, units, name, du, du, moved)
                except ValueError as exc:
                    need(str(exc) == 'local definition owner', 'wrong local rejection: '+str(exc))
                else: raise ValueError('accepted local wrong owner')
            for field,change in [('name','wrong'),('shndx',0xfff1),('bind',2),('value',1),('size',1),('other',1)]:
                bad=copy.deepcopy(objects); row=results[run][case][0]; symbol=bad[row['definition_unit']]['symbols'][row['definition']['index']]; symbol[field]=change
                try: verify(bad,final,case)
                except ValueError: pass
                else: raise ValueError('accepted mutation '+field)
            bad=copy.deepcopy(objects); ref=results[run][case][0]; bad[ref['reference_unit']]['symbols'][ref['symbol_index']]['name']='wrong'
            try: verify(bad,final,case)
            except ValueError: pass
            else: raise ValueError('accepted reference mutation')
            bad=copy.deepcopy(objects); obj=bad[ref['reference_unit']]
            rel=next(r for r in obj['relocations'] if obj['sections'][r['target']]['name'].endswith('10944'))
            rel['entries'].pop(0)
            try: verify(bad,final,case)
            except ValueError: pass
            else: raise ValueError('accepted missing relocation')
            bad_final=copy.deepcopy(final)
            next(s for s in bad_final.symbols if s['name']==ref['definition']['name'])['value'] += 2
            try: verify(objects,bad_final,case)
            except ValueError: pass
            else: raise ValueError('accepted linked value mutation')
    for p,data in blobs.items(): need((ROOT/p).read_bytes()==data,'source changed '+p)
    print(json.dumps({'status':'SELECTED_ONLY','runs':results,'mutations':['globals: cross-object duplicate in synthetic non-reference unit, removed definition, wrong owner; exact definition multiplicity/owner guard and mutation state checked','HI labels: duplicate, undefined, same-suffix shadow section through verify; independently tested local identity positive and one-definition wrong-owner predicate with exact guard and mutation state','name','special shndx','binding','value','size','visibility','reference name','missing relocation','linked symbol value']},indent=2))

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print('FAIL: '+type(exc).__name__+': '+str(exc),file=sys.stderr); sys.exit(1)
