"""Fixed-byte guard for the documented static data flow; never executes target code."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('audit', ROOT / 'scripts/audit-resident-candidates.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
APP_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
APP_CODE = bytes.fromhex('411106c622c426c2ef10afa559c9938441059c403d4783c73700bd8b6388e7069c4003c43700bd473d886313f4000544b70704009c5f8297854763e987069307903e3375f5021304007d9c4083c74700858b91c32a941306803eb7040400bc4c854503c5d1163304c402130610273356c4028297224403a38405b240924403c5d11613060005894541010283ef309f9841d99c4083c78700c18b81c7ef209fd441f1b24022449244410182808947631af4009307107d05643375f502130484bb69b78567138687387914938797383304c4023375f50295bf')
SDK_CODE = bytes.fromhex('411126c2b747024006c622c483a4c72023a607200f100000b737002083a7072137340020130484ec91c782971c403e9508c031a0b737002083a7071efdf71c40374703001307d73fb387e70237a72600130737ecb240ba971cc0b747024023a6972008402244924441018280')

def check(app, memory):
    if app[0x171de-0x8000:0x172b6-0x8000] != APP_CODE:
        raise ValueError('APP flow bytes')
    if audit.read(memory, 0x40038, 4) != bytes.fromhex('a8330400'):
        raise ValueError('slot bytes')
    if audit.read(memory, 0x433a8, len(SDK_CODE)) != SDK_CODE:
        raise ValueError('candidate flow bytes')

class FlowChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = APP.read_bytes()
        if hashlib.sha256(cls.app).hexdigest() != APP_HASH:
            raise ValueError('APP hash')
        path, pin = audit.MAPS['v131']
        cls.memory = audit.load(audit.BASE / path, pin)

    def test_original(self):
        check(self.app, self.memory)

    def test_every_flow_byte_and_missing_candidate_bytes(self):
        for i in range(len(APP_CODE)):
            app = bytearray(self.app)
            app[0x171de-0x8000+i] ^= 1
            with self.subTest(app=i), self.assertRaises(ValueError):
                check(app, self.memory)
        for start, size in ((0x40038, 4), (0x433a8, len(SDK_CODE))):
            for address in range(start, start+size):
                for missing in (False, True):
                    memory = self.memory.copy()
                    if missing:
                        del memory[address]
                    else:
                        memory[address] ^= 1
                    with self.subTest(address=hex(address), missing=missing), self.assertRaises(ValueError):
                        check(self.app, memory)
        with self.assertRaises(ValueError):
            check(self.app[:0x172b5-0x8000], self.memory)

if __name__ == '__main__':
    unittest.main(verbosity=2)
