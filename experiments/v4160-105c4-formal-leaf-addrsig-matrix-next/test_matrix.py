import copy, importlib.util, json, struct, unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('matrix',HERE/'matrix.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class Controls(unittest.TestCase):
    def test_source_pin_and_deltas(self):
        b=m.pinned(m.LEAF); v=m.variants(b)
        self.assertEqual(v['exact'],b)
        self.assertEqual(v['used'].replace(b'__attribute__((used)) ',b'',1),b)
        self.assertTrue(v['pointer'].startswith(b)); self.assertTrue(v['wrong'].startswith(b))
        self.assertEqual(v['pointer'].replace(b'__attribute__((used)) ',b'',1),v['pointer_nonused'])
        self.assertEqual(v['mutant'].replace(b'p[3] == 5',b'p[3] == 4'),b)
        with self.assertRaises(ValueError): m.variants(b.replace(b'p[3] == 4',b'p[3] == 5'))
    def test_real_and_discrepancies(self):
        run=m.run(); report=json.loads((HERE/run/'receipt.json').read_text())
        for rows in report['cases'].values():
            m.check(rows)
            for label in rows:
                for field,value in [('bind',2),('type',1),('other',2),('value',1),('size',11),('shndx',0)]:
                    bad=copy.deepcopy(rows); bad[label]['provider'][field]=value
                    with self.subTest(label=label,provider=field), self.assertRaises(ValueError): m.check(bad)
                for field,value in [('index',0),('name','.text'),('type',8),('flags',2),('address',4),('link',1),('info',1),('entsize',1),('align',4),('size',13),('raw','00'*12)]:
                    bad=copy.deepcopy(rows); bad[label]['provider_section'][field]=value
                    with self.subTest(label=label,section=field), self.assertRaises(ValueError): m.check(bad)
                for field,value in [('name','.other'),('type',1),('flags',0),('address',4),('size',999),('link',0),('info',1),('align',4),('entsize',1),('raw','ff')]:
                    bad=copy.deepcopy(rows); bad[label]['addrsig_section'][field]=value
                    with self.subTest(label=label,addrsig=field), self.assertRaises(ValueError): m.check(bad)
                bad=copy.deepcopy(rows); bad[label]['code_hex']='00'*12
                with self.subTest(label=label,field='slice'), self.assertRaises(ValueError): m.check(bad)
            for label,field,value in [('exact','code_hex','00'),('mutant','code_hex',rows['exact']['code_hex']),('pointer','relocations',[]),('wrong','relocations',[]),('used','addrsig_entries',[])]: 
                bad=copy.deepcopy(rows); bad[label][field]=value
                with self.assertRaises(ValueError): m.check(bad)
            for field,value in [('type',2),('flags',2),('size',8),('align',8),('raw','01000000')]:
                bad=copy.deepcopy(rows); sec=next(s for s in bad['pointer']['allocated_sections'] if s['name']=='.sdata'); sec[field]=value
                with self.subTest(section=field), self.assertRaises(ValueError): m.check(bad)
            for field,value in [('type',2),('offset',1),('addend',1),('symbol_index',0)]:
                bad=copy.deepcopy(rows); bad['pointer']['relocations'][0]['entries'][0][field]=value
                with self.subTest(entry=field), self.assertRaises(ValueError): m.check(bad)
            for field,value in [('target',3),('type',9),('link',0)]:
                bad=copy.deepcopy(rows); bad['pointer']['relocations'][0][field]=value
                with self.subTest(relocation=field), self.assertRaises(ValueError): m.check(bad)
            for field,value in [('name','.rela.text'),('type',9),('flags',0),('info',3),('link',0),('entsize',8)]:
                bad=copy.deepcopy(rows); bad['pointer']['relocations'][0]['section'][field]=value
                with self.subTest(relocation_section=field), self.assertRaises(ValueError): m.check(bad)
            bad=copy.deepcopy(rows); bad['pointer']['relocations'][0]['entries'][0]['symbol']['name']='other_leaf'
            with self.assertRaises(ValueError): m.check(bad)
        ns={'__name__':'parser','__file__':str(m.PARSER)}
        exec(compile(m.pinned(m.PARSER),'<parser>','exec'),ns)
        for lang,rows in report['cases'].items():
            raw=(HERE/run/lang/'pointer'/'input.o').read_bytes(); obj=ns['inspect'](raw)
            provider=next(s for s in obj['symbols'] if s['name']==m.NAME)
            text=obj['sections'][provider['shndx']]; symtab=obj['sections'][obj['symtab_index']]
            symoff=symtab['offset']+16*provider['index']; shoff=struct.unpack_from('<I',raw,32)[0]; textoff=shoff+40*text['index']
            mutations=[(symoff+12,'B',0x22),(symoff+12,'B',0x11),(symoff+13,'B',2),
                       (symoff+4,'I',1),(symoff+8,'I',11),(symoff+14,'H',1),
                       (textoff,'I',0),(textoff+4,'I',8),(textoff+8,'I',2),(textoff+8,'I',4),
                       (textoff+12,'I',4),(textoff+20,'I',11),(textoff+24,'I',obj['symtab_index']), (textoff+28,'I',1),
                       (textoff+32,'I',4),(textoff+36,'I',1),(text['offset'],'B',0)]
            for offset,fmt,value in mutations:
                bad=bytearray(raw); struct.pack_into('<'+fmt,bad,offset,value)
                with self.subTest(lang=lang,offset=offset,value=value), self.assertRaises(ValueError):
                    changed=copy.deepcopy(rows); changed['pointer']=m.summarize(ns['inspect'](bad)); m.check(changed)
            sec=obj['sections'][obj['addrsig']['section']]; entry=obj['addrsig']['entries'][0]
            sigo=shoff+40*sec['index']
            for delta,value in [(0,0),(4,1),(8,0),(12,4),(20,1),(24,0),(28,1),(32,4),(36,1)]:
                bad=bytearray(raw); struct.pack_into('<I',bad,sigo+delta,value)
                with self.subTest(lang=lang,addrsig_header=delta), self.assertRaises(ValueError):
                    changed=copy.deepcopy(rows); changed['pointer']=m.summarize(ns['inspect'](bad)); m.check(changed)
            bad=bytearray(raw); bad[sec['offset']+entry['offset']]=0  # valid index, wrong symbol
            altered=ns['inspect'](bad); changed=copy.deepcopy(rows); changed['pointer']=m.summarize(altered)
            with self.assertRaises(ValueError): m.check(changed)
            bad=bytearray(raw); shoff=struct.unpack_from('<I',raw,32)[0]
            struct.pack_into('<I',bad,shoff+40*sec['index']+24,0)
            altered=ns['inspect'](bad)  # parser deliberately permits unlinked signatures
            with self.assertRaisesRegex(ValueError,'unlinked addrsig'): m.summarize(altered)
            self.assertEqual(report['matrix_sha256'],m.sha((HERE/'matrix.py').read_bytes()))
            for label,row in rows.items():
                self.assertEqual(row['depfile_sha256'],m.sha((HERE/run/lang/label/'input.d').read_bytes()))
    def test_bad_elf(self):
        ns={'__name__':'parser','__file__':str(m.PARSER)}
        exec(compile(m.pinned(m.PARSER).decode(),'<parser>','exec'),ns)
        with self.assertRaises(ValueError): ns['inspect'](b'not ELF')
    def test_wrong_pin(self):
        old=m.PINS[m.LEAF]; m.PINS[m.LEAF]='0'*64
        try:
            with self.assertRaises(ValueError): m.pinned(m.LEAF)
        finally: m.PINS[m.LEAF]=old

if __name__=='__main__': unittest.main()
