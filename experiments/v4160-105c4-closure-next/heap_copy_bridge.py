"""Conditional, bounded first-copy model; not an ISA emulator or boot proof."""
from hashlib import sha256
import json
import reference_40068 as ref

ROOT = ref.ROOT
SRC, DST, LAST = 0x402b0, 0x20000040, 0x20002e70
HEAP, HEAP_END = 0x20000110, 0x200001e4
SEED = 0x40280
# Original loader argument setup/call and the copied helper, not reconstructed code.
LOADER = bytes.fromhex('37360020b70500203705040098c7130606e7938505041305052b9720f91fe780601c')
HELPER = bytes.fromhex('6373b60082801c419105110523aef5fec5bf')
HEAP_HASH = 'a510cc84e9173549d7f5b68da894f5b5ba9109bcd0c2601653bbdf0f5c964c50'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def at(raw, addr, size):
    off = addr - ref.BASE
    require(off >= 0 and size >= 0 and off + size <= len(raw), 'carrier range')
    return raw[off:off + size]


class Memory:
    """Explicitly mapped bytes; failed word reads/writes do not partially access a word."""
    def __init__(self):
        self.data = {}

    def map(self, start, data):
        require(start >= 0 and start + len(data) <= 0x100000000, 'map range')
        for i, b in enumerate(data):
            require(start + i not in self.data, 'map overlap')
            self.data[start + i] = b

    def read(self, start, size):
        require(size >= 0 and start >= 0 and start + size <= 0x100000000, 'read range')
        require(all(start + i in self.data for i in range(size)), 'unmapped read')
        return bytes(self.data[start + i] for i in range(size))

    def write(self, start, data):
        require(start >= 0 and start + len(data) <= 0x100000000, 'write range')
        require(all(start + i in self.data for i in range(len(data))), 'unmapped write')
        for i, b in enumerate(data):
            self.data[start + i] = b


def copy_words(mem, src, dst, last):
    # Narrow, aligned, non-wrapping model of the observed helper's unsigned BLEU loop.
    require(all(0 <= x <= 0xffffffff and x % 4 == 0 for x in (src, dst, last)), 'alignment/range')
    count = 0 if dst > last else (last - dst) // 4 + 1
    require(count <= 11828 // 4 and src + count * 4 <= 0x100000000 and dst + count * 4 <= 0xffffffff, 'copy bound/wrap')
    for i in range(count):
        word = mem.read(src + 4 * i, 4)
        mem.write(dst + 4 * i, word)
    return count


def inspect_structure(raw):
    """Mutation-test API: no identity guarantee; production calls after identity check."""
    require(at(raw, 0x6de30, len(LOADER)) == LOADER, 'loader instructions')
    require(at(raw, SEED, len(HELPER)) == HELPER, 'helper instructions')
    require(at(raw, 0x40068, 4) == bytes.fromhex('ba310400'), 'slot instructions')
    require(at(raw, 0x431f8, 8) == bytes.fromhex('97d0fb1fe78080f1'), 'jalr instructions')
    return ref._inspect_bytes(raw)


def check_heap_evidence(evidence, heap):
    matches = [x for x in evidence['selected_functions'] if x.get('name') == 'tsl9_candidate_heap_release_20000110']
    require(len(matches) == 1, 'heap evidence selection')
    item = matches[0]
    require(item['start'] == HEAP and item['end'] == HEAP_END and item['source_start'] == 0x40380 and item['source_end'] == 0x40454 and item['original_sha256'] == HEAP_HASH, 'heap evidence metadata')
    require(len(heap) == 212 and sha256(heap).hexdigest() == HEAP_HASH, 'heap evidence digest')
    pos = HEAP
    for op in item['operations']:
        data = bytes.fromhex(op['bytes'])
        require(op['addr'] == pos and op['source_flash_PC'] == 0x40380 + pos - HEAP, 'heap evidence address')
        require(op['size'] == len(data) and len(data) > 0 and pos + len(data) <= HEAP_END, 'heap evidence size')
        require(data == heap[pos - HEAP:pos - HEAP + len(data)], 'heap evidence bytes')
        pos += len(data)
    require(pos == HEAP_END, 'heap evidence continuity')


def bridge(raw):
    ref.inspect(raw)  # production identity check before mutation-test structural API
    structure = inspect_structure(raw)
    mem = Memory()
    mem.map(SEED, at(raw, SEED, 0x30))
    mem.map(SRC, at(raw, SRC, LAST - DST + 4))
    mem.map(0x20000010, bytes(0x30))
    mem.map(DST, bytes(LAST - DST + 4))
    # Seed is a separate half-open startup copy; same shared memory supplies helper.
    for i in range(0, 0x30, 4):
        mem.write(0x20000010 + i, mem.read(SEED + i, 4))
    require(mem.read(0x20000010, len(HELPER)) == HELPER, 'seed mapping')
    words = copy_words(mem, SRC, DST, LAST)
    heap = mem.read(HEAP, HEAP_END - HEAP)
    require(heap == at(raw, 0x40380, 212), 'heap mapping')
    evidence = json.loads((ROOT / 'experiments/tsl9-resident-heap-core/evidence-v1.json').read_text(encoding='utf-8'))
    check_heap_evidence(evidence, heap)
    target = structure['call'][2]
    require(target == HEAP and mem.read(target, 212) == heap, 'call mapping')
    return mem, words


def main():
    mem, words = bridge(ref.CARRIER.read_bytes())
    print(f'first copy: {words} words / {words * 4} bytes; heap: {len(mem.read(HEAP, 212))} bytes; target: {HEAP:#x}')
    print('second copy not simulated: source 0x6eb2c..0x6eb30 missing; startup not established')


if __name__ == '__main__':
    main()
