"""Synthetic c776 -> c6a8 -> dispatcher/getter/branch, not a CPU or device."""
import ctypes as C
from hashlib import sha256
import sys
import unittest
from unittest import mock

import test_bridge as bridge
import test_dispatch_entry as dispatch

DIR = bridge.ROOT/'experiments/v4160-record-dispatch-entry-next'
# These legacy test helpers use absolute sibling imports. Restore sys.modules
# after loading them so discovery order does not alter unrelated test modules.
with mock.patch.dict(sys.modules, {'test': dispatch.entry_test}):
    getter = bridge.load('bridge_getter_helper', DIR/'test_81aa.py')
    with mock.patch.dict(sys.modules, {'test_81aa': getter}):
        branch = bridge.load('bridge_branch_helper', DIR/'test_next_12a14.py')
        with mock.patch.dict(sys.modules, {'test_next_12a14': branch}):
            predicate = bridge.load('bridge_predicate_helper', DIR/'test_predicate_821e.py')
        after = bridge.load('bridge_after_helper', DIR/'test_after_821e.py')

MASK = 0xffffffff


def invoke_predicate(lib, initial, mem, telemetry=None):
    events=[]; errors=[]
    stats=telemetry if telemetry is not None else {}
    stats.update(calls=0,suppressed=0)
    @predicate.READ
    def read(_ctx,address,size):
        stats['calls'] += 1
        if errors:
            stats['suppressed'] += 1
            return 0
        try:
            if any(((address+i)&MASK) not in mem.bytes for i in range(size)): raise KeyError(address)
            value=mem.read(address,size); events.append((address,size,value)); return value
        except Exception as exc:
            errors.append(exc); return 0
    state=predicate.State(*initial)
    lib.predicate_821e(C.byref(state),read,None)
    if errors: raise errors[0]
    return state,events


def invoke_after(lib, initial, mem, telemetry=None):
    events=[]; errors=[]
    stats=telemetry if telemetry is not None else {}
    stats.update(calls=0,suppressed=0)
    @after.MEM
    def access(_ctx,address,size,write,value):
        stats['calls'] += 1
        if errors:
            stats['suppressed'] += 1
            return 0
        try:
            if not write and any(((address+i)&MASK) not in mem.bytes for i in range(size)): raise KeyError(address)
            if write:
                mem.write(address,size,value)
                out=value & ((1<<(8*size))-1)
            else: out=mem.read(address,size)
            events.append((address,size,write,out)); return out
        except Exception as exc:
            errors.append(exc); return 0
    state=after.State(*initial)
    lib.after_821e(C.byref(state),access,None)
    if errors: raise errors[0]
    return state,events


class DispatchGetterBridge(unittest.TestCase):
    def test_live_record_to_getter_and_branch(self):
        image = bridge.IMAGE.read_bytes()
        self.assertEqual(sha256(image).hexdigest(), bridge.DIGEST)
        code = image[0xc776-0x8000:0xc798-0x8000]
        erows = dispatch.entry_test.decode(image[0x12a08-0x8000:0x12a14-0x8000])
        grows = getter.decode(image[0x81aa-0x8000:0x81b0-0x8000])
        brows = branch.decode(image[0x12a14-0x8000:0x12a26-0x8000])
        self.assertEqual(erows, dispatch.entry_test.EXPECTED)
        self.assertEqual(grows, [('lbu', 10, 3, 167), ('jr', 1)])
        self.assertEqual(brows, branch.EXPECTED)
        prows=predicate.decode(image[0x821e-0x8000:0x8248-0x8000])
        self.assertEqual([row[2] for row in prows],predicate.EXPECTED)
        atable=after.decode(image)
        mutated=bytearray(image[0x81aa-0x8000:0x81b0-0x8000]); mutated[2] ^= 0x10
        self.assertNotEqual(getter.decode(mutated), grows)
        mutated=bytearray(image[0x12a14-0x8000:0x12a26-0x8000]); mutated[6] ^= 4
        self.assertNotEqual(branch.decode(mutated), brows)
        for cpp in (False, True):
            with self.subTest(cpp=cpp), dispatch.RetryingTempDirectory() as tmp:
                libs = []
                try:
                    elib = dispatch.entry_test.compile_dll(tmp, cpp); libs.append(elib)
                    glib = getter.build(tmp, cpp); libs.append(glib)
                    nlib = branch.build(tmp, cpp); libs.append(nlib)
                    plib = predicate.build(tmp, cpp); libs.append(plib)
                    alib = after.build(tmp, cpp); libs.append(alib)
                    # Last case aliases getter with the first entry store.
                    for byte, half, alias, target, flag, slot, tag in (
                            (0,1,False,0x821e,0x88,2,0),
                            (0,2,False,0x12a5e,0,2,0),
                            (7,2,False,0x821e,0,3,0),
                            (0x80,2,False,0x821e,0,2,0),
                            (0xff,2,False,0x821e,0,2,5),
                            (0,0x101,False,0x12a5e,0,2,0),
                            (0,2,True,0x821e,0,2,0),
                            (7,2,'target',0x821e,0,2,0)):
                        with self.subTest(byte=byte, half=half, alias=alias, flag=flag, slot=slot, tag=tag):
                            obj, p = 0x2000c290, 0x20004000
                            gp = p - 220
                            addr = (gp + 167) & MASK
                            sp = addr + 8 if alias is True else (0x40070 if alias == 'target' else 0x20008000)
                            data = {obj+i:v for i,v in enumerate((half & 255,half >> 8,1,0,0,0,0,0x85,0xac))}
                            data[addr] = byte
                            data[obj+11] = tag
                            ptr=0x20005000
                            bridge.put32(data,(gp+84)&MASK,ptr)
                            data[ptr+4]=flag; data[(gp+193)&MASK]=slot
                            bridge.put32(data, 0x4004c, 0x1235)
                            regs = [0]*32
                            regs[1],regs[2],regs[3],regs[8],regs[10] = 0x12345679,sp,gp,0xaabbccdd,0xdeadbeef
                            mem = bridge.SharedMemory(data)
                            state,pc,kind = bridge.entry.execute(code,0xc776,regs,mem)
                            self.assertEqual((pc,kind),(0x1234,'jalr'))
                            mem.write32(p,0x12340600); mem.write32(p+4,0x605a)
                            state,pc,kind = bridge.entry.execute(code,0xc78a,state,mem)
                            self.assertEqual((pc,kind),(0xc6a8,'jump'))
                            state,pc,kind = bridge.decode.execute(image,state,mem)
                            self.assertEqual((pc,kind),(0x12a08,'tail'))
                            expected_regs=regs[:]
                            expected_regs[10:16]=[obj,0xdeadbeef,7,1,3,0xaf]
                            self.assertEqual(state,expected_regs)
                            upstream=dict(data)
                            bridge.put32(upstream,(sp-4)&MASK,0x12345679)
                            bridge.put32(upstream,p,0x12340600); bridge.put32(upstream,p+4,0x605a)
                            upstream.update({obj+4:0x34,obj+5:0x12,obj+6:0x5a,obj+8:0xaf})
                            self.assertEqual(mem.bytes,upstream)
                            self.assertEqual(mem.events,[('read',0x4004c,4,0x1235),
                                ('write',(sp-4)&MASK,4,0x12345679),('write',p,4,0x12340600),
                                ('write',p+4,4,0x605a),('read',(sp-4)&MASK,4,0x12345679)] +
                                [('read',p,4,0x12340600)]*3 + [('read',p+4,4,0x605a),
                                ('write',obj+4,1,0x34),('write',obj+5,1,0x12),('write',obj+6,1,0x5a),
                                ('read',p+4,4,0x605a),('read',obj+2,1,1),('read',p+4,4,0x605a),
                                ('read',obj+8,1,0xac),('write',obj+8,1,0xaf)])
                            initial = (state[2],state[8],state[1],state[10])
                            expected_memory = dict(mem.bytes)
                            self.assertEqual(initial,(sp,0xaabbccdd,0x12345679,obj))
                            self.assertEqual([expected_memory[obj+i] for i in range(9)],
                                             [half & 255,half >> 8,1,0,0x34,0x12,0x5a,0x85,0xaf])
                            expected_entry, stores = dispatch.entry_test.oracle(erows,initial,expected_memory)
                            self.assertEqual(expected_entry,((sp-48)&MASK,obj,0x12a14,obj,0x81aa))
                            self.assertEqual(stores,[((sp-8)&MASK,4,0xaabbccdd),((sp-4)&MASK,4,0x12345679)])
                            actual_entry, actual_stores = dispatch.invoke_entry(elib,initial,mem)
                            self.assertEqual((actual_entry,actual_stores,mem.bytes),
                                             (expected_entry,stores,expected_memory))
                            expected_byte = 0xdd if alias is True else byte
                            self.assertEqual(expected_memory[addr], expected_byte)
                            load_events=[]; errors=[]
                            @getter.LOAD
                            def load(_ctx, address):
                                try:
                                    if address not in mem.bytes: raise KeyError(address)
                                    value=mem.read(address,1); load_events.append((address,value)); return value
                                except Exception as exc:
                                    errors.append(exc); return 0
                            gs = getter.State(state[3],actual_entry[2],actual_entry[3],actual_entry[4])
                            glib.getter_81aa(C.byref(gs),load,None)
                            if errors: raise errors[0]
                            self.assertEqual((gs.gp,gs.ra,gs.a0,gs.pc,load_events),
                                             (gp,0x12a14,expected_byte,0x12a14,[(addr,expected_byte)]))
                            before=(actual_entry[0],actual_entry[1],gs.ra,gs.gp,gs.a0,state[14],state[15],gs.pc)
                            expected,reads=branch.oracle(brows,before,expected_memory)
                            read_events=[]; errors=[]
                            @branch.READ
                            def read16(_ctx,address):
                                try:
                                    if address not in mem.bytes or ((address+1)&MASK) not in mem.bytes: raise KeyError(address)
                                    value=mem.read(address,2); read_events.append(('read16',address,value)); return value
                                except Exception as exc:
                                    errors.append(exc); return 0
                            ns=branch.State(*before)
                            nlib.next_12a14(C.byref(ns),read16,None)
                            if errors: raise errors[0]
                            got=tuple(getattr(ns,n) for n,_ in branch.State._fields_)
                            self.assertEqual((got,read_events,mem.bytes),(expected,reads,expected_memory))
                            if expected_byte:
                                explicit=((sp-48)&MASK,obj,0x12a26,gp,0,3,0xaf,0x821e)
                            elif half == 1:
                                explicit=((sp-48)&MASK,obj,0x12a26,gp,0,1,1,0x821e)
                            else:
                                explicit=((sp-48)&MASK,obj,0x12a14,gp,0,half,1,0x12a5e)
                            self.assertEqual((got,got[-1]),(explicit,target))
                            self.assertEqual(read_events, [] if expected_byte else [('read16',obj,half)])
                            if target != 0x821e:
                                continue  # No predicate call on the rejecting branch.
                            pin=(gp,got[2],got[4],got[5],got[6],got[7])
                            pexpected,pevents=predicate.oracle(prows,pin,expected_memory)
                            ps,pactual=invoke_predicate(plib,pin,mem)
                            pgot=tuple(getattr(ps,n) for n,_ in predicate.State._fields_)
                            self.assertEqual((pgot,pactual,mem.bytes),(pexpected,pevents,expected_memory))
                            value = int(not (flag & 8) and slot < 3)
                            explicit_p=[((gp+84)&MASK,4,ptr),(ptr+4,1,flag)]
                            if not flag & 8: explicit_p.append(((gp+193)&MASK,1,slot))
                            self.assertEqual((ps.a0,ps.pc,pactual),(value,0x12a26,explicit_p))
                            ain=(got[0],got[1],ps.ra,ps.a0,state[11],state[12],ps.a5,ps.pc)
                            expected_after_memory=expected_memory.copy()
                            if (flag == 0x88 and alias is False) or (tag == 5 and alias is False):
                                # Inject before a reached operation; successful callback
                                # events and sparse bytes must retain only the prefix.
                                class PathFailure(Exception): pass
                                class PathFaultMemory(bridge.SharedMemory):
                                    def __init__(self,data,fail_at,error):
                                        super().__init__(data); self.count=0
                                        self.fail_at=fail_at; self.error=error
                                    def read(self,address,size):
                                        self.count+=1
                                        if self.count==self.fail_at: raise self.error
                                        return super().read(address,size)
                                if flag == 0x88:
                                    # A failed flag read returns zero to native C, so
                                    # it attempts the otherwise skipped third read.
                                    pred_reads=[('read',(gp+84)&MASK,4,ptr),('read',ptr+4,1,0x88)]
                                    for index in (1,2):
                                        error=PathFailure('predicate short circuit')
                                        fault=PathFaultMemory(expected_memory,index,error); stats={}
                                        with self.assertRaises(PathFailure) as caught:
                                            invoke_predicate(plib,pin,fault,stats)
                                        self.assertIs(caught.exception,error)
                                        self.assertEqual(stats,{'calls':3,'suppressed':3-index})
                                        self.assertEqual(fault.events,pred_reads[:index-1])
                                        self.assertEqual(fault.bytes,expected_memory)
                                    return_reads=[('read',(sp-4)&MASK,4,0x12345679),
                                                  ('read',(sp-8)&MASK,4,0xaabbccdd)]
                                    for index in (1,2):
                                        error=PathFailure('continuation return')
                                        fault=PathFaultMemory(expected_memory,index,error); stats={}
                                        with self.assertRaises(PathFailure) as caught:
                                            invoke_after(alib,ain,fault,stats)
                                        self.assertIs(caught.exception,error)
                                        self.assertEqual(stats,{'calls':2,'suppressed':2-index})
                                        self.assertEqual(fault.events,return_reads[:index-1])
                                        self.assertEqual(fault.bytes,expected_memory)
                                else:
                                    # Failed nonzero tag returns zero and takes the
                                    # indirect path, whose remaining accesses are suppressed.
                                    error=PathFailure('continuation tag')
                                    fault=PathFaultMemory(expected_memory,1,error); stats={}
                                    with self.assertRaises(PathFailure) as caught:
                                        invoke_after(alib,ain,fault,stats)
                                    self.assertIs(caught.exception,error)
                                    self.assertEqual(stats,{'calls':7,'suppressed':6})
                                    self.assertEqual(fault.events,[])
                                    self.assertEqual(fault.bytes,expected_memory)
                            if byte==0x80 and alias is False:
                                # The second predicate read is missing. The C callback is
                                # invoked again but must not perform the table read.
                                missing_bytes=expected_memory.copy(); del missing_bytes[ptr+4]
                                failed_predicate=bridge.SharedMemory(missing_bytes)
                                stats={}
                                with self.assertRaises(KeyError) as caught:
                                    invoke_predicate(plib,pin,failed_predicate,stats)
                                self.assertEqual(caught.exception.args,(ptr+4,))
                                self.assertEqual(stats,{'calls':3,'suppressed':1})
                                self.assertEqual(failed_predicate.events,[('read',(gp+84)&MASK,4,ptr)])
                                self.assertEqual(failed_predicate.bytes,missing_bytes)
                                # Fail the second continuation write after the first
                                # has committed; later accesses must be suppressed.
                                class FailingMemory(bridge.SharedMemory):
                                    def __init__(self, data):
                                        super().__init__(data); self.write_attempts=[]
                                    def write(self,address,size,value):
                                        self.write_attempts.append((address,size,value))
                                        if len(self.write_attempts)==2: raise RuntimeError('second write rejected')
                                        super().write(address,size,value)
                                failed_after=FailingMemory(expected_memory)
                                stats={}
                                with self.assertRaisesRegex(RuntimeError,'second write rejected'):
                                    invoke_after(alib,ain,failed_after,stats)
                                self.assertEqual(stats,{'calls':7,'suppressed':2})
                                self.assertEqual(failed_after.write_attempts,[((sp-28)&MASK,2,0),((sp-36)&MASK,4,half)])
                                self.assertEqual(failed_after.events,[('read',obj+11,1,0),('read',obj,2,half),
                                    ('read',obj+2,1,1),('write',(sp-28)&MASK,2,0)])
                                partial=expected_memory.copy()
                                partial[(sp-28)&MASK]=0; partial[(sp-27)&MASK]=0
                                self.assertEqual(failed_after.bytes,partial)
                                # A callback implementation can mutate a byte and then
                                # raise; it is not an atomic write or a logged success.
                                class PartialMemory(bridge.SharedMemory):
                                    def __init__(self, data):
                                        super().__init__(data); self.count=0
                                    def write(self,address,size,value):
                                        self.count+=1
                                        if self.count==2:
                                            self.bytes[address&MASK]=value & 255
                                            raise RuntimeError('partial write rejected')
                                        super().write(address,size,value)
                                partial_mem=PartialMemory(expected_memory); stats={}
                                with self.assertRaisesRegex(RuntimeError,'partial write rejected'):
                                    invoke_after(alib,ain,partial_mem,stats)
                                self.assertEqual(stats,{'calls':7,'suppressed':2})
                                partial[(sp-36)&MASK]=half & 255
                                self.assertEqual(partial_mem.bytes,partial)
                                self.assertEqual(partial_mem.events,[('read',obj+11,1,0),('read',obj,2,half),
                                    ('read',obj+2,1,1),('write',(sp-28)&MASK,2,0)])
                                # Exercise every callback position, before side effects,
                                # against the same post-predicate memory snapshot.
                                class InjectedError(Exception): pass
                                class FaultMemory(bridge.SharedMemory):
                                    def __init__(self,data,fail_at,error):
                                        super().__init__(data); self.count=0; self.fail_at=fail_at; self.error=error
                                    def check(self):
                                        self.count+=1
                                        if self.count==self.fail_at: raise self.error
                                    def read(self,address,size):
                                        self.check(); return super().read(address,size)
                                    def write(self,address,size,value):
                                        self.check(); return super().write(address,size,value)
                                pre_events=[('read',(gp+84)&MASK,4,ptr),('read',ptr+4,1,flag),
                                            ('read',(gp+193)&MASK,1,slot)]
                                indirect_events=[('read',obj+11,1,0),('read',obj,2,half),('read',obj+2,1,1),
                                    ('write',(sp-28)&MASK,2,0),('write',(sp-36)&MASK,4,half),
                                    ('write',(sp-26)&MASK,1,1),('read',0x4004c,4,0x1235)]
                                for index in range(1,4):
                                    error=InjectedError('predicate read')
                                    fault=FaultMemory(expected_memory,index,error); stats={}
                                    with self.assertRaises(InjectedError) as caught:
                                        invoke_predicate(plib,pin,fault,stats)
                                    self.assertIs(caught.exception,error)
                                    self.assertEqual(stats,{'calls':3,'suppressed':3-index})
                                    self.assertEqual(fault.events,pre_events[:index-1])
                                    self.assertEqual(fault.bytes,expected_memory)
                                for index in range(1,8):
                                    error=InjectedError('continuation access')
                                    fault=FaultMemory(expected_memory,index,error); stats={}
                                    with self.assertRaises(InjectedError) as caught:
                                        invoke_after(alib,ain,fault,stats)
                                    self.assertIs(caught.exception,error)
                                    self.assertEqual(stats,{'calls':7,'suppressed':7-index})
                                    prefix=indirect_events[:index-1]
                                    self.assertEqual(fault.events,prefix)
                                    partial=expected_memory.copy()
                                    for op,address,size,stored in prefix:
                                        if op=='write':
                                            for i in range(size): partial[(address+i)&MASK]=(stored>>(8*i))&255
                                    self.assertEqual(fault.bytes,partial)
                            aexpected,aevents=after.oracle(atable,ain,expected_after_memory)
                            ast,actual_events=invoke_after(alib,ain,mem)
                            agot=tuple(getattr(ast,n) for n,_ in after.State._fields_)
                            self.assertEqual((agot,actual_events,mem.bytes),(aexpected,aevents,expected_after_memory))
                            if not value:
                                self.assertEqual((ast.sp,ast.s0,ast.ra,ast.pc),(sp,0xaabbccdd,0x12345679,0x12345678))
                                self.assertEqual(actual_events,[((sp-4)&MASK,4,0,0x12345679),
                                                                ((sp-8)&MASK,4,0,0xaabbccdd)])
                            elif tag:
                                self.assertEqual((ast.a0,ast.ra,ast.pc),(obj,0x12a6c,0x16b7c))
                                self.assertEqual(actual_events,[(obj+11,1,0,tag)])
                            else:
                                target_word = half if alias == 'target' else 0x1235
                                self.assertEqual((ast.a0,ast.a1,ast.ra,ast.pc),
                                                 ((sp-25)&MASK,obj+3,0x12a50,target_word & ~1))
                                self.assertEqual(actual_events,[(obj+11,1,0,0),(obj,2,0,half),
                                    (obj+2,1,0,1),((sp-28)&MASK,2,1,0),
                                    ((sp-36)&MASK,4,1,half),((sp-26)&MASK,1,1,1),
                                    (0x4004c,4,0,target_word)])
                finally:
                    kernel=C.WinDLL('kernel32',use_last_error=True)
                    kernel.FreeLibrary.argtypes=[C.c_void_p]; kernel.FreeLibrary.restype=C.c_int
                    failures=[]
                    for lib in reversed(libs):
                        if not kernel.FreeLibrary(lib._handle): failures.append('FreeLibrary failed')
                    if failures:
                        current=sys.exc_info()[1]
                        if current is None: raise OSError('; '.join(failures))
                        current.add_note('; '.join(failures))


if __name__ == '__main__':
    unittest.main()
