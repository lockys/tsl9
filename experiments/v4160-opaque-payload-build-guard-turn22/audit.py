#!/usr/bin/env python3
"""Static, pinned, bounded build-flow witness; never invokes the builder."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {
 'src/native/tx_candidate/full-image-payload.json': '78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a',
 'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
 'scripts/build-v4160-source-candidate.py': '4a31114cecc6576281d3fa5a8595f5946cf68d2f04a2065d18871fdda94ef229',
 'scripts/verify-conditional-full-payload-link.py': '0233f7a51d62271eaa273b3808a7f38b27fa5b398bb89de1da21bc082e9b35ab',
 'scripts/build-source-spans.py': '8336eabca9a3c157930b83a6ae387f7d9c3c0618a7ccf398c845e39681592e83',
 'experiments/v4160-six-leaf-aggregate/run-01/reference.bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
LINK = 'scripts/verify-conditional-full-payload-link.py'

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def shape(nodes):
    return [ast.dump(n, include_attributes=False) for n in nodes]

def block(body, source, reason):
    expected = shape(ast.parse(source).body)
    actual = shape(body)
    require(sum(actual[i:i+len(expected)] == expected for i in range(len(actual))) == 1, reason)

def check_flow(data):
    check_tree(ast.parse(data.decode('utf-8')))

def check_tree(tree):
    block(tree.body, "payload = json.loads((ROOT/'src/native/tx_candidate/full-image-payload.json').read_text(encoding='utf-8'))\nitems = payload['ranges']\nif payload['schema'] != 'tsl9-v4160-opaque-payload-v1' or [(x['start'], x['end']) for x in items] != [(0x14056,0x14c8a),(0x1a69c,0x1a6a0)]:\n raise ValueError('Unexpected source payload range')\nraw = [bytes.fromhex(x['hex']) for x in items]\nif any(len(b) != i['end'] - i['start'] or hashlib.sha256(b).hexdigest() != i['sha256'] for b,i in zip(raw,items)):\n raise ValueError('Payload mismatch')", 'payload source block')
    loops = [n for n in tree.body if isinstance(n, ast.For) and ast.dump(n.target) == ast.dump(ast.Name(id='mode', ctx=ast.Store())) and ast.dump(n.iter, include_attributes=False) == ast.dump(ast.parse("('c','cpp')", mode='eval').body, include_attributes=False)]
    require(len(loops) == 1, 'mode loop')
    body = loops[0].body
    block(body, "if code != raw[0]:\n raise ValueError('Reassembled dispatcher differs from carrier')\nparts=[('.tsl9_full_code','ax','tsl9_incoming_external_14056',code), ('.tsl9_full_defaults','a','tsl9_settings_default_data_1a69c',raw[1])]\nasm=[]\nfor section,section_flags,name,data in parts:\n asm += ['.section '+section+',\"'+section_flags+ '\",@progbits', '.globl '+name, name+':']\n asm += ['.byte '+','.join(str(x) for x in data[i:i+32]) for i in range(0,len(data),32)]\n asm += ['.size '+name+', .-'+name]\nsource=out/('opaque-provider-'+mode+'.s')\nsource.write_text('\\n'.join(asm)+'\\n',encoding='ascii')\nobj=out/('opaque-provider-'+mode+'.o')\nrun([tool('clang'),'--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-c',str(source),'-o',str(obj)])\nlocal=reader(obj)\nif any(local.data(local.byname[section])!=data for section,_,_,data in parts):\n raise ValueError('Opaque object differs')", 'provider block')
    block(body, "layout=(folder/'conditional.ld').read_text(encoding='utf-8')\ninsert=(' .payload_code 0x14056 : SUBALIGN(1) { KEEP(*(.tsl9_full_code)) } :NONE\\n' ' .payload_defaults 0x1a69c : SUBALIGN(1) { KEEP(*(.tsl9_full_defaults)) } :NONE\\n')\nif layout.count('SECTIONS {\\n')!=1: raise ValueError('Unexpected layout')\nldfile=out/('conditional-full-'+mode+'.ld')\nldfile.write_text(layout.replace('SECTIONS {\\n','SECTIONS {\\n'+insert),encoding='utf-8')\naggregate=base/'base/source'/('NOT-FLASHABLE-candidate-aliases-'+mode+'.o')\nflags=['--defsym='+n+'='+t+('+'+str(offset) if offset else '') for n,(t,offset,_) in aliases.items()]\ncmd=[tool('ld.lld'),'--no-undefined','--no-relax','-T',str(ldfile),str(aggregate),str(folder/'conditional-storage.o'),str(obj),*flags]", 'link injection block')
    block(body, "for omitted in range(2):\n section,section_flags,name,data=parts[1-omitted]\n negative=['.section '+section+',\"' +section_flags+ '\",@progbits', '.globl '+name, name+':']\n negative += ['.byte '+','.join(str(x) for x in data[i:i+32]) for i in range(0,len(data),32)]\n negative += ['.size '+name+', .-'+name]\n negsrc=out/('negative-'+mode+'-'+str(omitted)+'.s')\n negsrc.write_text('\\n'.join(negative)+'\\n',encoding='ascii')\n negobj=out/('negative-'+mode+'-'+str(omitted)+'.o')\n run([tool('clang'),'--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-c',str(negsrc),'-o',str(negobj)])\n negcmd=[tool('ld.lld'),'--no-undefined','--no-relax','-T',str(ldfile),str(aggregate),str(folder/'conditional-storage.o'),str(negobj),*flags,'--defsym=tsl9_boot_resident_40000=0x40000','-o',str(out/('NEGATIVE-'+mode+'-'+str(omitted)+'.elf'))]\n neg=subprocess.run(negcmd,capture_output=True,text=True)\n negmissing=set(re.findall(r'undefined symbol: ([^\\r\\n]+)',neg.stderr))\n if neg.returncode==0 or negmissing!={parts[omitted][2]}:\n  raise ValueError('Missing-section negative control failed')", 'negative link block')
    inventory = "for section,_,name,data in parts:\n owner=elf.byname['.payload_code' if section=='.tsl9_full_code' else '.payload_defaults']\n sym=symbols[name]\n if sym['index']!=owner['index'] or sym['value']!=owner['address'] or sym['size']!=len(data) or elf.data(owner)!=data:\n  raise ValueError('Payload symbol lacks actual section backing')"
    block(body, inventory, 'section inventory block')
    # These are sibling statements in the actual mode-loop body, not arbitrary
    # control-flow reachability. reader(dest), not dest.read_bytes(), is the ELF read.
    anchors = [
        "cmd=[tool('ld.lld'),'--no-undefined','--no-relax','-T',str(ldfile),str(aggregate),str(folder/'conditional-storage.o'),str(obj),*flags]",
        "dest=out/('NOT-FLASHABLE-conditional-full-'+mode+'.elf')",
        "run([*cmd,'--defsym=tsl9_boot_resident_40000=0x40000','-o',str(dest)])",
        "elf=reader(dest)", inventory,
    ]
    positions = []
    actual = shape(body)
    for source in anchors:
        wanted = shape(ast.parse(source).body)[0]
        matches = [i for i, item in enumerate(actual) if item == wanted]
        require(len(matches) == 1, 'positive link flow')
        positions.append(matches[0])
    require(positions == sorted(set(positions)), 'positive link flow')
    # Independent AST allowlist for every sibling statement in the interval,
    # including all nested statements. No unrecognised operation is permitted.
    expected = r'''cmd=[tool('ld.lld'),'--no-undefined','--no-relax','-T',str(ldfile),str(aggregate),str(folder/'conditional-storage.o'),str(obj),*flags]
strict=subprocess.run([*cmd,'-o',str(out/('STRICT-'+mode+'.elf'))],capture_output=True,text=True)
missing=set(re.findall(r'undefined symbol: ([^\r\n]+)',strict.stderr))
if strict.returncode==0 or missing!={'tsl9_boot_resident_40000'}:
 raise ValueError('Expected only resident ROM unresolved: '+str(sorted(missing)))
for omitted in range(2):
 section,section_flags,name,data=parts[1-omitted]
 negative=['.section '+section+',"' +section_flags+ '",@progbits', '.globl '+name, name+':']
 negative += ['.byte '+','.join(str(x) for x in data[i:i+32]) for i in range(0,len(data),32)]
 negative += ['.size '+name+', .-'+name]
 negsrc=out/('negative-'+mode+'-'+str(omitted)+'.s')
 negsrc.write_text('\n'.join(negative)+'\n',encoding='ascii')
 negobj=out/('negative-'+mode+'-'+str(omitted)+'.o')
 run([tool('clang'),'--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-c',str(negsrc),'-o',str(negobj)])
 negcmd=[tool('ld.lld'),'--no-undefined','--no-relax','-T',str(ldfile),str(aggregate),str(folder/'conditional-storage.o'),str(negobj),*flags,'--defsym=tsl9_boot_resident_40000=0x40000','-o',str(out/('NEGATIVE-'+mode+'-'+str(omitted)+'.elf'))]
 neg=subprocess.run(negcmd,capture_output=True,text=True)
 negmissing=set(re.findall(r'undefined symbol: ([^\r\n]+)',neg.stderr))
 if neg.returncode==0 or negmissing!={parts[omitted][2]}:
  raise ValueError('Missing-section negative control failed')
dest=out/('NOT-FLASHABLE-conditional-full-'+mode+'.elf')
run([*cmd,'--defsym=tsl9_boot_resident_40000=0x40000','-o',str(dest)])
elf=reader(dest)
symbols={x['name']:x for x in elf.symbols if x['name']}
target=symbols['tsl9_ota_entry_9c4a']
if (target['value']!=0x9c4a or target['index'] in (0,0xfff1) or target['size']==0 or elf.sections[target['index']]['flags']&6!=6):
 raise ValueError('OTA forwarding target lacks executable section backing')
ae_targets={'tsl9_ota_entry_92f2':0x92f2,'tsl9_callback_table_entry_90b0':0x90b0,'tsl9_queue_status_81aa':0x81aa,'tsl9_selector_notifications_provider_9ef0':0x9ef0,'tsl9_settings_state_inputs_provider_e20c':0xe20c,'tsl9_ota_external_13f66':0x13f66}
for name,address in ae_targets.items():
 target=symbols[name]
 if (target['value']!=address or target['index'] in (0,0xfff1) or target['size']==0 or elf.sections[target['index']]['flags']&6!=6):
  raise ValueError('Command path target lacks executable section backing: '+name)
target=symbols['tsl9_callback_external_9124']
if (target['value']!=0x9124 or target['index'] in (0,0xfff1) or target['size']==0 or elf.sections[target['index']]['flags']&6!=6):
 raise ValueError('Dispatcher continuation target lacks executable section backing')
target=symbols['tsl9_events_13ba6']
if (target['value']!=0x13ba6 or target['index'] in (0,0xfff1) or target['size']==0 or elf.sections[target['index']]['flags']&6!=6):
 raise ValueError('Dispatcher target lacks executable section backing')
target=symbols['tsl9_secondary_message_dispatch_entry_1400c']
if (target['value']!=0x1400c or target['index'] in (0,0xfff1) or target['size']==0 or elf.sections[target['index']]['flags']&6!=6):
 raise ValueError('Command path target lacks executable section backing')
''' + inventory
    require(actual[positions[0]:positions[-1] + 1] == shape(ast.parse(expected).body), 'positive link interval')

def reject(data, old, new, expected):
    require(data.count(old) == 1, 'mutation anchor')
    changed = data.replace(old, new, 1)
    try:
        check_flow(changed)
    except ValueError as e:
        require(str(e) == expected, 'wrong mutation rejection: ' + str(e))
        return str(e)
    raise ValueError('mutation accepted: ' + expected)

def mutation_checks(data):
    # Mutate the parsed pinned source itself; never execute or write it.
    import copy
    original = ast.parse(data.decode('utf-8'))
    def mode_body(tree):
        return next(n.body for n in tree.body if isinstance(n, ast.For)
                    and isinstance(n.target, ast.Name) and n.target.id == 'mode')
    def index(body, source):
        wanted = shape(ast.parse(source).body)[0]
        return shape(body).index(wanted)
    run = "run([*cmd,'--defsym=tsl9_boot_resident_40000=0x40000','-o',str(dest)])"
    read = 'elf=reader(dest)'
    results = {}
    mutants = {
        'import_alias': 'if True:\n import other as cmd',
        'except_alias': 'try:\n pass\nexcept Exception as cmd:\n pass',
        'function_name': 'def cmd():\n pass',
        'method_mutation': 'cmd.clear()',
        'slice_delete': 'del cmd[:]',
        'element_assignment': 'cmd[0]=other',
    }
    for name in ('command', 'read', 'order', 'cmd_rebind', 'dest_rebind', 'elf_rebind', *mutants):
        tree = copy.deepcopy(original)
        body = mode_body(tree)
        r, e = index(body, run), index(body, read)
        if name == 'command':
            body[r] = ast.parse("run([*other,'--defsym=tsl9_boot_resident_40000=0x40000','-o',str(dest)])").body[0]
        elif name == 'read':
            body[e] = ast.parse('elf=reader(other)').body[0]
        elif name == 'order':
            body[r], body[e] = body[e], body[r]
        elif name in mutants:
            body.insert(r, ast.parse(mutants[name]).body[0])
        else:
            var = name.split('_')[0]
            body.insert(e + 1, ast.parse(var + '=other').body[0])
        expected = 'positive link flow' if name in ('command', 'read', 'order') else 'positive link interval'
        try:
            check_tree(tree)
        except ValueError as exc:
            require(str(exc) == expected, 'wrong mutation rejection: ' + str(exc))
            results[name] = str(exc)
        else:
            raise ValueError('mutation accepted: ' + name)
    return results

def audit():
    files = {p: (ROOT / p).read_bytes() for p in PINS}
    for p, b in files.items():
        require(digest(b) == PINS[p], 'pin: ' + p)
    manifest = json.loads(files['src/source-build-manifest.json'])
    require(manifest['schema'] == 'tsl9-source-build-v1' and manifest['opaque']['curated_unit'] == 'src/native/receive/opaque_allowed_gaps.c', 'manifest opaque unit')
    doc = json.loads(files['src/native/tx_candidate/full-image-payload.json'])
    ranges = doc['ranges']
    require(doc['schema'] == 'tsl9-v4160-opaque-payload-v1' and [(x['start'], x['end']) for x in ranges] == [(0x14056,0x14c8a),(0x1a69c,0x1a6a0)], 'ranges')
    reference = files['experiments/v4160-six-leaf-aggregate/run-01/reference.bin']
    require(len(reference) == 76800, 'reference size')
    for item in ranges:
        raw = bytes.fromhex(item['hex'])
        require(len(raw) == item['end'] - item['start'] and digest(raw) == item['sha256'], 'range digest')
        require(raw == reference[item['start']-0x8000:item['end']-0x8000], 'reference slice')
    data = files[LINK]
    check_flow(data)
    negatives = {
      'path': reject(data, b"ROOT/'src/native/tx_candidate/full-image-payload.json'", b"ROOT/'src/native/tx_candidate/other-image-payload.json'", 'payload source block'),
      'section_flag': reject(data, b"('.tsl9_full_code','ax','tsl9_incoming_external_14056',code)", b"('.tsl9_full_code','a','tsl9_incoming_external_14056',code)", 'provider block'),
      'remove_conditional': reject(data, b"    if code != raw[0]:\r\n        raise ValueError('Reassembled dispatcher differs from carrier')\r\n", b'', 'provider block'),
    }
    negatives.update(mutation_checks(data))
    for p, b in files.items():
        require((ROOT / p).read_bytes() == b, 'input changed: ' + p)
    return {'local_checks_passed': True, 'pins': PINS, 'negative_checks': negatives, 'ranges': [[hex(x['start']),hex(x['end'])] for x in ranges], 'scope': 'pinned static AST and reference slices only'}

def main():
    result = {'passed': False, 'local_checks_passed': False}
    try:
        result.update(audit())
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as e:
        result['error'] = str(e)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
