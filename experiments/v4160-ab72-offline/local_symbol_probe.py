#!/usr/bin/env python3
"""Survey local-symbol changes caused by splitting AB72; not an ELF verifier."""
import json
import re
from collections import Counter
import aggregate_split_probe as split


def projection(elf):
    counts=Counter(s['name'] for s in elf.sections)
    split.need(len(elf.symbol_tables)==1,'expected one symbol table')
    split.need(counts['.target_ab72']==0 and
               counts[split.ORIGINAL_SECTION]+counts[split.LEAF_SECTION]==1,
               'ambiguous target section mapping')
    rows=[]
    for s in elf.symbols:
        if s['info']>>4!=0 or s['info']==4:  # ignore nonlocals and local STT_FILE
            continue
        index=s['index']
        if index==0: section='<UND>'
        elif index>=0xff00:
            split.need(index in (0xfff1,0xfff2),'unsupported reserved symbol section')
            section='<SPECIAL:%04x>'%index
        else:
            split.need(index<len(elf.sections),'symbol section bounds')
            section=elf.sections[index]['name']
            split.need(counts[section]==1,'ambiguous symbol section '+section)
            if section in (split.ORIGINAL_SECTION,split.LEAF_SECTION): section='.target_ab72'
        name=s['name']
        if s['info']==0 and re.fullmatch(r'\$[xd]\.[0-9]+',name): name=name[:2]
        rows.append((name,section,s['value'],s['size'],s['info'],s['other']))
    return Counter(rows)


EXPECTED_ADDED=Counter({('$d','.comment',0,0,0,0):1,
                        ('$d','<SPECIAL:fff1>',0,0,0,0):1,
                        ('.Lpcrel_hi0','.target_ab72',0,0,0,0):1})


def compare(old,new):
    split.need(not old-new and new-old==EXPECTED_ADDED,'unexpected local-symbol delta')


def experiment():
    cases={}
    def observe(mode,baseline,candidate,work,ELF,linker,mapping):
        old,new=projection(ELF(baseline)),projection(ELF(candidate))
        compare(old,new)
        def entries(delta):
            return [{'symbol':list(row),'count':count} for row,count in sorted(delta.items())]
        cases[mode]={'baseline_count':sum(old.values()),'candidate_count':sum(new.values()),
                     'baseline_only':entries(old-new),'candidate_only':entries(new-old)}
        return cases[mode]
    result=split.experiment(placed_observer=observe)
    return {'passed':False,'isolated_checks_passed':result['isolated_checks_passed'],
            'cases':cases,'limitations':['not a complete symbol identity or ELF equivalence check',
                                         'local STT_FILE omitted; mapping-label ordinals normalized',
                                         'saved baseline and compiler dependency provenance incomplete']}


if __name__=='__main__':
    print(json.dumps(experiment(),indent=2)); raise SystemExit(1)
