'use strict';
// Local static byte/field checks only. This is not a CPU emulator or a builder.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const root = path.resolve(__dirname, '../../../..');
const ledger = JSON.parse(fs.readFileSync(path.join(__dirname, 'checks.json'), 'utf8'));
let checks = 0;
function check(ok, label) {
  if (!ok) throw new Error(label);
  ++checks;
}
function read(rel) { return fs.readFileSync(path.join(root, rel)); }
function sha(b) { return crypto.createHash('sha256').update(b).digest('hex'); }
function n(x) { return Number(x); }
function sx(x, bits) { return (x << (32 - bits)) >> (32 - bits); }
function hex(x) { return '0x' + (x >>> 0).toString(16); }
function jalTarget(b, base, va) {
  const w = b.readUInt32LE(va - base);
  check((w & 0x7f) === 0x6f, 'JAL opcode at ' + hex(va));
  check(((w >>> 7) & 31) === 0, 'JAL x0 at ' + hex(va));
  const imm = (((w >>> 31) & 1) << 20) | (((w >>> 12) & 255) << 12) |
    (((w >>> 20) & 1) << 11) | (((w >>> 21) & 1023) << 1);
  return (va + sx(imm, 21)) >>> 0;
}
function auipcAddi(b, base, triplet, label) {
  const [pc, next, expected] = triplet.map(n);
  const u = b.readUInt32LE(pc - base);
  const i = b.readUInt32LE(next - base);
  check((u & 0x7f) === 0x17, label + ' AUIPC');
  check((i & 0x707f) === 0x13, label + ' ADDI');
  const rd = (u >>> 7) & 31;
  check(((i >>> 15) & 31) === rd && ((i >>> 7) & 31) === rd, label + ' register chain');
  check(((pc + (u & 0xfffff000) + sx(i >>> 20, 12)) >>> 0) === expected, label + ' static address equation');
  return expected;
}
for (const image of ledger.images) {
  const b = read(image.path), base = n(image.base);
  check(b.length === image.bytes, image.name + ' length');
  check(sha(b) === image.sha256, image.name + ' SHA256');
  check(base + b.length === n(image.end_exclusive), image.name + ' mapped end');
  check(jalTarget(b, base, base) === n(image.entry_target), image.name + ' initial jump');
  const gp = auipcAddi(b, base, image.gp, image.name + ' gp');
  auipcAddi(b, base, image.sp, image.name + ' sp');
  const src = auipcAddi(b, base, image.data_source, image.name + ' data');
  const end = auipcAddi(b, base, image.bss_end, image.name + ' bss end');
  const vector = auipcAddi(b, base, image.mtvec_base, image.name + ' mtvec base');
  auipcAddi(b, base, image.mepc, image.name + ' mepc');
  check(src >= base && src + image.data_bytes <= base + b.length, image.name + ' initialized data in payload');
  check(gp + image.data_bytes < end, image.name + ' data/BSS ordering');
  check((vector & 3) === 0, image.name + ' vector alignment');
  const vectorIndex = image.name === 'runtime' ? 0x1846c : 0x2c46;
  const or = b.readUInt32LE(vectorIndex - base);
  check(or === 0x0032e293, image.name + ' mtvec ORI t0,t0,3 bytes');
  check(jalTarget(b, base, n(image.rom_jump[0])) === n(image.rom_jump[1]), image.name + ' ROM handoff');
  for (const [offset, target] of Object.entries(image.vectors)) {
    check(b.readUInt32LE(n(offset)) === n(target), image.name + ' vector ' + offset);
  }
}
for (const object of ledger.early_probe_objects) {
  const b = read(object.path);
  check(b.length === object.bytes, object.path + ' length');
  check(sha(b) === object.sha256, object.path + ' SHA256');
  check(b.subarray(0, 7).equals(Buffer.from('7f454c46010101', 'hex')), object.path + ' ELF32 LE header');
  check(b.readUInt16LE(16) === 1, object.path + ' ET_REL');
  check(b.readUInt16LE(18) === 243, object.path + ' RISC-V');
  check(b.readUInt32LE(24) === 0, object.path + ' entry0');
}
const modelDir = 'experiments/tsl9-contract-model';
for (const name of ['feature.h', 'ram_bridge.h', 'boot_startup.h']) {
  const rel = modelDir + '/src/' + name;
  check(read(rel).equals(fs.readFileSync(path.join(ledger.project, rel))), 'delivered source equals workspace ' + name);
}
const feature = read(modelDir + '/src/feature.h').toString('utf8');
check(/#define\s+TF_RAM_SIZE\s+65536u/.test(feature), 'host SRAM array size');
check(/uint8_t\s+ram\[TF_RAM_SIZE\],\s*known\[TF_RAM_SIZE\]/.test(feature), 'host paired SRAM/known arrays');
check(65536 * 2 === 131072, 'paired array lower bound');
const bridge = read(modelDir + '/src/ram_bridge.h').toString('utf8');
check(/tf_model\s+memory\s*;/.test(bridge), 'bridge embeds model');
const hostBuild = read(modelDir + '/verify-observer-integration.ps1').toString('utf8');
check(/-arch=x64 -host_arch=x64/.test(hostBuild), 'host x64 environment');
check(/Hostx64\\x64\\cl\.exe/.test(hostBuild), 'host x64 compiler');
const startup = read(modelDir + '/src/boot_startup.h').toString('utf8');
check(/excludes startup2542/.test(startup), 'startup scope explicitly incomplete');
const cl = 'C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/cl.exe';
check(fs.existsSync(cl), 'MSVC compiler file exists');
for (const name of ['clang.exe','clang++.exe','ld.lld.exe','llvm-objcopy.exe','llvm-readelf.exe','llvm-objdump.exe']) {
  check(fs.existsSync(path.join(ledger.ndk_bin, name)), 'NDK file exists ' + name);
}
console.log(JSON.stringify({
  schema: 'tsl9.r23.hardware-build-static-checks.v1',
  checks, failures: 0,
  original_executed: false, emulation: false, network: false, hardware: false,
  files_written: false, compiler_executed_by_verifier: false,
  native_linked_image_verified: false, ota_acceptance_verified: false,
  boundary: 'Selected byte/header/source/file-existence checks; no system equivalence or hardware readiness proof.'
}, null, 2));
