#!/usr/bin/env python3
"""Fresh subprocess replay and bounded in-memory negative tests."""
import copy, importlib.util, json, os, subprocess, sys, tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('proof',H/'proof.py'); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)

def rejects(fn, message):
    try: fn()
    except ValueError as e:
        if str(e) != message: raise
    else: raise RuntimeError('mutation accepted: '+message)

class Memory:
    def __init__(self, b): self.b=b
    def read_bytes(self): return self.b

def main():
    # Synthetic flattened multi-table inventory: table-local indices are intentionally absent.
    class Mock:
        kind=1
        sections=[{'name':'', 'flags':0}, {'name':'.a', 'flags':0}]
        def data(self, section): return b''
    m=Mock()
    base={'name':'target','value':0,'size':0,'info':0,'other':0,'index':1}
    for index in (0, 0xfff1, 0xfff2):
        if p.sym(dict(base,index=index),m)[-1]!=index: raise RuntimeError('special index identity')
    if p.sym(base,m)[-1]!='.a': raise RuntimeError('section index identity')
    for index, message in ((0xffff,'unsupported SHN_XINDEX'),(0xff00,'unsupported reserved symbol index'),(0xff20,'unsupported reserved symbol index'),(0xfff0,'unsupported reserved symbol index'),(0xfff3,'unsupported reserved symbol index'),(0xfffe,'unsupported reserved symbol index'),(2,'symbol section index out of range'),(-1,'symbol section index out of range'),(0x10000,'symbol section index out of range')):
        rejects(lambda: p.sym(dict(base,index=index),m),message)
    # Reserved indices must not become section references even in a huge section list.
    huge=Mock(); huge.sections=[{'name':'fake','flags':0}]*0x10000
    rejects(lambda: p.sym(dict(base,index=0xff00),huge),'unsupported reserved symbol index')
    rejects(lambda: p.sym(dict(base,index=0xffff),huge),'unsupported SHN_XINDEX')
    for index in (0,1):  # undefined and local section-defined targets
        target=dict(base,index=index)
        m.symbols=[target]; m.relocations=[{'owner':'.a','offset':0,'type':1,'addend':0,'symbol':target}]
        p.inventory(m)
        # The second entry models an identical symbol in another symbol table.
        m.symbols.append(copy.deepcopy(target))
        rejects(lambda: p.inventory(m),'ambiguous relocation target identity')
    with tempfile.TemporaryDirectory(dir=H) as td:
        out=Path(td)/'out'
        subprocess.run([sys.executable,'-B']+['-O']*sys.flags.optimize+[str(H/'proof.py'),'--out',str(out)],check=True)
        report=json.loads((out/'receipt.json').read_text())
        if report['python_optimize'] != sys.flags.optimize: raise RuntimeError('optimization mode mismatch')
        if report['proof_sha256'] != p.sha((H/'proof.py').read_bytes()): raise RuntimeError('proof hash mismatch')
        raw=p.SOURCE.read_bytes()
        if report['source_sha256'] != p.sha(raw): raise RuntimeError('source hash mismatch')
        if set(report['results']) != {'c','c++'}: raise RuntimeError('missing language results')
        for replacement in (p.OLD.replace(b'lbu a0, 82',b'lb a0, 82'),p.OLD.replace(b'82(gp)',b'83(gp)'),p.OLD+p.OLD):
            rejects(lambda: p.transform(raw.replace(p.OLD,replacement)), 'source hash')
        # Volatile is a source contract: it may compile to the same single-load bytes.
        rejects(lambda: p.check_leaf_source(p.LEAF.replace(b'volatile unsigned',b'unsigned')), 'leaf source identity')
        rejects(lambda: p.check_leaf_source(p.LEAF.replace(b'unsigned char',b'signed char')), 'leaf source identity')
        ns={}; exec(compile(p.PARSER.read_bytes(),str(p.PARSER),'exec'),ns); ELF=ns['ELF']
        for lang in ('c','cpp'):
            orig=ELF(out/(lang+'-original.o')); derived=ELF(out/(lang+'-derived.o')); leaf=ELF(out/(lang+'-leaf.o'))
            def changed(e, offset, mask):
                b=bytearray(e.raw); b[offset]^=mask; return ELF(Memory(bytes(b)))
            def mutate(e, fn):
                result=copy.deepcopy(e); fn(result); return result
            def section_change(key, value):
                return mutate(derived, lambda e: next(s for s in e.sections if s['name']!=p.SEC and s['flags']&2 and s['size']).__setitem__(key, value))
            rejects(lambda: p.compare(orig,section_change('flags', 0)), 'nonleaf alloc section mismatch')
            rejects(lambda: p.compare(orig,section_change('name', '.mutated')), 'nonleaf alloc section mismatch')
            def function_change(action):
                def change(e):
                    f=next(s for s in e.symbols if s['info']&15==2 and s['name']!='tsl9_state_leaf_entry_10408')
                    if action=='binding': f['info'] ^= 0x10
                    elif action=='type': f['info'] ^= 1
                    elif action=='remove': e.symbols.remove(f)
                    else: e.symbols.append(copy.deepcopy(f))
                return mutate(derived, change)
            for action in ('binding','type','remove','duplicate'):
                rejects(lambda: p.compare(orig,function_change(action)), 'function symbol delta')
            def relocation_change(action):
                def change(e):
                    r=e.relocations[0]
                    if action=='addend': r['addend'] += 1
                    elif action=='owner': r['owner'] = '.mutated'
                    elif action=='type': r['type'] ^= 1
                    elif action=='target': r['symbol'] = next(s for s in e.symbols if p.sym(s,e)!=p.sym(r['symbol'],e))
                    elif action=='duplicate': e.relocations.append(copy.deepcopy(r))
                    else: e.relocations.pop(0)
                return mutate(derived, change)
            for action in ('addend','owner','type','target','duplicate','remove'):
                rejects(lambda: p.compare(orig,relocation_change(action)), 'relocation owner/target mismatch')
            def ambiguous(e):
                target=e.relocations[0]['symbol']
                duplicate=copy.deepcopy(target); e.symbols.append(duplicate)
                e.relocations[0]['symbol']=duplicate
            rejects(lambda: p.compare(orig,mutate(derived,ambiguous)), 'ambiguous relocation target identity')
            rejects(lambda: p.compare(mutate(orig,ambiguous),derived), 'ambiguous relocation target identity')
            def remove_section(e):
                next(s for s in e.sections if s['name']!=p.SEC and s['flags']&2)['flags'] &= ~2
            rejects(lambda: p.compare(mutate(orig,remove_section),mutate(derived,remove_section)), 'nonleaf alloc section count')
            def remove_reloc(e): e.relocations.pop()
            rejects(lambda: p.compare(mutate(orig,remove_reloc),mutate(derived,remove_reloc)), 'relocation count')
            section=next(s for s in derived.sections if s['flags']&4 and s['name']!=p.SEC and s['size'])
            rejects(lambda: p.compare(orig,changed(derived,section['offset'],1)),'nonleaf alloc section mismatch')
            def text_change(key, value):
                return mutate(leaf, lambda e: next(s for s in e.sections if s['name']=='.text').__setitem__(key,value))
            for key, value in (('size',1),('type',8),('flags',2),('alignment',4)):
                rejects(lambda: p.check_leaf(text_change(key,value)),'leaf .text section')
            def duplicate_text(e): e.sections.append(copy.deepcopy(next(s for s in e.sections if s['name']=='.text')))
            rejects(lambda: p.check_leaf(mutate(leaf,duplicate_text)),'duplicate section names')
            section=leaf.byname[p.SEC]
            rejects(lambda: p.check_leaf(changed(leaf,section['offset']+5,0x40)),'leaf section bytes')
            rel=next(s for s in leaf.sections if s['type']==4 and s['info']==section['index'])
            rejects(lambda: p.check_leaf(changed(leaf,rel['offset']+4,1)),'leaf relocation identity')
            rejects(lambda: p.check_leaf(changed(leaf,rel['offset']+24+4,1)),'leaf relocation identity')
        print('fresh replay and source, nonleaf, lbu and HI/LO relocation mutations rejected')
if __name__=='__main__': main()
