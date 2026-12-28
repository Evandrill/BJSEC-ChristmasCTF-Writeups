#!/usr/bin/env python3
"""tld_a_ref.py : Unicorn reference emulator for TheLastDelivery.exe:
   runs the REAL parse_and_simulate_replay (0x1400f1c20) and next_pattern (0x1400f37b0).
   Used to validate the pure-Python emulator (tld_a_emu.py)."""
import argparse
import struct
from pathlib import Path

import pefile
from unicorn import *
from unicorn.x86_const import *

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("binary", nargs="?", type=Path, default=ROOT / "TheLastDelivery.exe")
parser.add_argument("--replay", type=Path, default=ROOT / "delivery.e07")
args = parser.parse_args()
PE_PATH = args.binary
REPLAY_PATH = args.replay
IMG = 0x140000000
STACK = 0x0000000500000000
STACK_SZ = 0x200000
HEAP = 0x0000000600000000
HEAP_SZ = 0x4000000
STUBS = 0x0000000700000000

pe = pefile.PE(str(PE_PATH))
data = open(PE_PATH, 'rb').read()

mu = Uc(UC_ARCH_X86, UC_MODE_64)

def align_up(x, a=0x1000):
    return (x + a - 1) & ~(a - 1)

for s in pe.sections:
    lo = IMG + s.VirtualAddress
    sz = align_up(max(s.Misc_VirtualSize, s.SizeOfRawData))
    try:
        mu.mem_map(lo, sz)
    except UcError:
        pass
    if s.SizeOfRawData:
        mu.mem_write(lo, data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData])

mu.mem_map(STACK, STACK_SZ)
mu.mem_map(HEAP, HEAP_SZ)
mu.mem_map(STUBS, 0x10000)

# ---- IAT stubs ----
stub_addr = {}      # name -> stub
next_stub = STUBS
imports = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        name = imp.name.decode() if imp.name else f"{entry.dll.decode()}#{imp.ordinal}"
        imports[name] = imp.address

for name in ('malloc', 'free', 'memcpy', 'memmove', 'memset'):
    a = next_stub
    mu.mem_write(a, b'\xc3')
    stub_addr[name] = a
    next_stub += 16
    mu.mem_write(imports[name], struct.pack('<Q', a))

heap_top = [HEAP + 0x1000]
heap_map = {}

def do_ret(uc):
    rsp = uc.reg_read(UC_X86_REG_RSP)
    ret = struct.unpack('<Q', uc.mem_read(rsp, 8))[0]
    uc.reg_write(UC_X86_REG_RSP, rsp + 8)
    uc.reg_write(UC_X86_REG_RIP, ret)

def hk_malloc(uc):
    size = uc.reg_read(UC_X86_REG_RCX)
    a = heap_top[0]
    heap_top[0] = (a + size + 0xF) & ~0xF
    assert heap_top[0] < HEAP + HEAP_SZ, 'heap exhausted'
    uc.mem_write(a, b'\x00' * size)
    uc.reg_write(UC_X86_REG_RAX, a)
    do_ret(uc)

def hk_free(uc):
    uc.reg_write(UC_X86_REG_RAX, 0)
    do_ret(uc)

def hk_memcpy(uc):
    dst = uc.reg_read(UC_X86_REG_RCX)
    src = uc.reg_read(UC_X86_REG_RDX)
    n = uc.reg_read(UC_X86_REG_R8)
    uc.mem_write(dst, bytes(uc.mem_read(src, n)))
    uc.reg_write(UC_X86_REG_RAX, dst)
    do_ret(uc)

HOOKS = {stub_addr['malloc']: hk_malloc, stub_addr['free']: hk_free,
         stub_addr['memcpy']: hk_memcpy, stub_addr['memmove']: hk_memcpy}

def hook_code(uc, address, size, ud):
    h = HOOKS.get(address)
    if h:
        h(uc)

mu.hook_add(UC_HOOK_CODE, hook_code)

MAGIC_RETURN = 0x0000000DEAD0000

def _prep_stack(retaddr=MAGIC_RETURN):
    rsp = STACK + STACK_SZ - 0x10000
    mu.mem_write(rsp - 0x200, b'\x00' * 0x200)
    mu.reg_write(UC_X86_REG_RSP, rsp)
    mu.reg_write(UC_X86_REG_RBP, rsp)
    mu.mem_write(rsp, struct.pack('<Q', retaddr))

def run_parse(blob, route, mode=0, count=None, verbose=False):
    """Run 0x1400f1c20 (parse_and_simulate_replay).
    Returns (ret, vectors) where vectors = list of bytes per battle.
    NB: blob à HEAP+0x100000, vecteurs à HEAP+0x400000 (pas de chevauchement !)."""
    buf_obj = HEAP + 0x100
    data_addr = HEAP + 0x100000
    assert len(blob) < 0x100000, 'blob trop grand'
    mu.mem_write(data_addr, blob)
    mu.mem_write(buf_obj, struct.pack('<QQ', data_addr, data_addr + len(blob)))
    vecs_addr = HEAP + 0x400000
    mu.mem_write(vecs_addr, b'\x00' * (5 * 0x18))
    heap_top[0] = HEAP + 0x500000
    _prep_stack()
    mu.reg_write(UC_X86_REG_RCX, buf_obj)
    mu.reg_write(UC_X86_REG_RDX, route & 0xFFFFFFFF)
    mu.reg_write(UC_X86_REG_R8, vecs_addr)
    mu.reg_write(UC_X86_REG_R9, mode & 0xFFFFFFFF)
    try:
        mu.emu_start(0x1400f1c20, MAGIC_RETURN, count=count or 200_000_000)
    except UcError as e:
        return ('ERR:%s@%x' % (e, mu.reg_read(UC_X86_REG_RIP)), None)
    ret = mu.reg_read(UC_X86_REG_EAX)
    vecs = []
    for i in range(5):
        begin, end, cap = struct.unpack('<QQQ', mu.mem_read(vecs_addr + i * 0x18, 24))
        v = bytes(mu.mem_read(begin, end - begin)) if begin else b''
        vecs.append(v)
    return (ret, vecs)

def run_next_pattern(struct_fields, tick=None):
    """Run 0x1400f37b0 with a battle struct. struct_fields: dict of offset->int.
    Returns dict of resulting fields."""
    st = HEAP + 0x300000
    buf = bytearray(0x50)
    for off, val in struct_fields.items():
        buf[off:off+4] = struct.pack('<I', val & 0xFFFFFFFF)
    mu.mem_write(st, bytes(buf))
    heap_top[0] = HEAP + 0x210000
    _prep_stack()
    mu.reg_write(UC_X86_REG_RCX, st)
    try:
        mu.emu_start(0x1400f37b0, MAGIC_RETURN, count=1_000_000)
    except UcError as e:
        return {'err': '%s@%x' % (e, mu.reg_read(UC_X86_REG_RIP))}
    out = {}
    raw = mu.mem_read(st, 0x50)
    for off in (0x00, 0x04, 0x2c, 0x30, 0x34, 0x38, 0x3c, 0x40, 0x44, 0x48, 0x4c):
        out[off] = struct.unpack_from('<I', raw, off)[0]
    return out

if __name__ == '__main__':
    # quick self-test with the real player attempt.e07
    blob = REPLAY_PATH.read_bytes()
    ret, vecs = run_parse(blob, 0x017F54CF, mode=0)
    print('mode=0 ret:', ret)
    ret, vecs = run_parse(blob, 0x017F54CF, mode=1)
    print('mode=1 ret:', ret, 'vec lens:', [len(v) for v in vecs])
    print('vec0 head:', vecs[0][:16].hex(), 'tail:', vecs[0][-16:].hex())
