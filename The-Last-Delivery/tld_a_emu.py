#!/usr/bin/env python3
"""tld_a_emu.py : Pure-Python transcription of the verifier logic of TheLastDelivery.exe:
   parse_and_simulate_replay @0x1400f1c20 + next_pattern @0x1400f37b0.
   Validated against tld_a_ref.py (Unicorn run of the real binary code)."""
import struct

MAGIC = b'E07\x02'
PATTERNS_ADDR = 0x14019f560   # 5x12 byte table
HP_TABLE = [54, 96, 144, 210, 432]  # @0x14019f5a0
LANE_MIN_X = 44
LANE_MAX_X = 596

def u32(x): return x & 0xFFFFFFFF

class Rng:
    """LCG: s = s*1664525 + 1013904223 (u32) : only advanced in next_pattern."""
    __slots__ = ('s',)
    def __init__(self, seed): self.s = u32(seed)
    def advance(self):
        self.s = u32(self.s * 1664525 + 1013904223)
        return self.s

def load_patterns(binbytes, base=0x140000000, va=0x14019f560):
    # find file offset for va using simple approach: caller passes the .rdata slice
    raise NotImplementedError

# Pattern table bytes (from PE .rdata @0x14019f560)
PATTERN_TABLE = bytes.fromhex(
    '112102311102213102 1121 04 21 02 11 04 31 02 04 21 11 04 31'.replace(' ', '')
)
# (built properly below from the actual values)
PATTERN_TABLE = bytes([
    0x11,0x21,0x02,0x31,0x11,0x02,0x21,0x31,0x02,0x11,0x31,0x02,
    0x04,0x21,0x02,0x11,0x04,0x31,0x02,0x04,0x21,0x11,0x04,0x31,
    0x13,0x21,0x04,0x33,0x02,0x11,0x23,0x31,0x04,0x13,0x21,0x33,
    0x15,0x23,0x31,0x06,0x11,0x35,0x13,0x21,0x06,0x33,0x25,0x11,
    0x13,0x25,0x06,0x31,0x15,0x23,0x35,0x06,0x21,0x33,0x15,0x23,
])

def s32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x >= 0x80000000 else x

def next_pattern(st):
    """Transcription of 0x1400f37b0. st = dict-like battle state.
    Uses/updates: rng (+0x4c), resolve_counter (+0x30 -> pattern base), player_x (+0x04),
    boss_hp (+0x28), battle idx (+0x00).
    Produces: countdown (+0x34), countdown_start (+0x38), phase (+0x3c), safe_mask (+0x40)."""
    rng = Rng(st['rng'])
    s = rng.advance()
    idx = st['idx']
    base = st['resolve_counter']
    hi = (s >> 29)                       # 0..7
    tbl_index = ((base + hi) % 12 + 12) % 12   # C % on nonneg values
    p = PATTERN_TABLE[idx * 12 + tbl_index]
    phase = p & 7
    st['rng'] = s

    if idx == 4:
        # SAINT NULL special
        hp = st['boss_hp']
        if (hp - 1) <= 0x8F:                       # hp <= 144
            magic = u32(base * 0xAAAAAAAB + 0x2AAAAAAA)
            if not (magic > 0x55555554):          # base % 3 == 0
                phase = (p & 7) | 6
        n = 432 - hp
        r = s32((n * 0x38E38E39) >> 37)           # n/144 (n >= 0 here)
        if n < 0: r = -(((-n) * 0x38E38E39) >> 37)
        cdbase = 60 - 6 * r                        # 'lea ebx,[rdx+rdx+0x3c]' with edx = r-4r = -3r
    else:
        cdbase = 96 - 9 * idx

    st['safe_mask'] = 0x1FF
    jitter = (s >> 20) % 11
    st['countdown'] = cdbase + jitter
    st['countdown_start'] = cdbase + jitter

    if phase & 1:
        x = st['player_x']
        # lane of player: ((x>=32) ? x-32 : x+31) >> 6  (arithmetic)
        if x >= 32:
            lane = (x - 32) >> 6
        else:
            lane = (x + 31) >> 6
        # (sar of negative x handled by python >> on ints)
        hi_nib = p >> 4
        if hi_nib == 1:
            target = lane + (2 if (s & 0x100) else -2)
        elif hi_nib == 2:
            target = 8 - lane
        else:
            target = s % 9
        # clamp EXACT (transcription 0x1400f38b9-0x1400f3a1f):
        #   lane <= 2 : [0, lane+2] ; 3<=lane<=5 : [lane-2, lane+2] ; lane>=6 : [lane-2, 8]
        lower = max(0, lane - 2)
        upper = min(8, lane + 2)
        if target < lower:
            cand = lower
        else:
            cand = target
        if cand > upper:
            cand = upper
        # wait: careful : the "8 < target skip load" leaves ecx=8 only in the
        # paths that reached 0x1400f38f6/0x1400f3a0c; verify with fuzz vs unicorn.
        if cand == lane:
            if cand == 8:
                cand = 7
                mask = 1 << 7
            else:
                cand = cand + 1
                mask = 1 << cand
        else:
            mask = 1 << cand
        if idx <= 2:
            second = (cand + (s & 3) + 3) % 9
            mask |= 1 << second
        st['safe_mask'] = mask
    st['phase'] = phase
    return st

def simulate_battle(battle_idx, route, ticks, get_input, trace=None):
    """Ticks = total count; get_input(t) -> input byte for tick t (0-based).
    Returns 'win' or 'fail' (+ reason). Mirrors 0x1400f1c20 battle loop."""
    st = {
        'idx': battle_idx,
        'player_x': 320,
        'air': 0,
        'jump_timer': 0,
        'jump_count': 0,
        'parry_win': 0,
        'parry_cd': 0,
        'dash_cd': 0,
        'lives': 5,
        'boss_hp': HP_TABLE[battle_idx],
        'fire_count': 0,
        'resolve_counter': 0,
        'countdown': 0,
        'countdown_start': 0,
        'phase': 0,
        'safe_mask': 0x1FF,
        'death': 0,
        'postkill': 0,
        'rng': u32(route + battle_idx * 0x1eef),
    }
    next_pattern(st)
    prev_input = 0
    t = 0
    while t < ticks:
        cur = get_input(t)
        # tick start checks
        if st['boss_hp'] == 0:
            return ('fail', 'boss already dead before tick %d' % t)
        if st['lives'] == 0:
            return ('fail', 'lives exhausted before tick %d' % t)
        newly = (~prev_input) & cur & 0xFFFFFFFF
        # timers decrement (if v>0: v--)
        for k in ('parry_cd', 'parry_win', 'dash_cd', 'death', 'postkill'):
            if st[k] > 0:
                st[k] -= 1
        # dash
        direction = (cur >> 1 & 1) - (cur & 1)   # RIGHT - LEFT
        if (newly & 0x20) and direction != 0 and st['dash_cd'] == 0:
            st['player_x'] += direction * 60
            st['dash_cd'] = 48
        # move
        st['player_x'] += direction * 4
        if st['player_x'] < 44: st['player_x'] = 44
        if st['player_x'] > 596: st['player_x'] = 596
        # jump
        if (newly & 0x04) and st['jump_count'] <= 1:
            st['jump_count'] += 1
            st['air'] += 12
            st['jump_timer'] = 11
        else:
            st['air'] += st['jump_timer']
            st['jump_timer'] -= 1
            if st['air'] <= 0:
                st['jump_count'] = 0
                st['jump_timer'] = 0
                st['air'] = 0
        # parry
        if (newly & 0x08) and st['parry_cd'] == 0:
            st['parry_win'] = 16 - battle_idx
            st['parry_cd'] = 34
        # pattern countdown
        st['countdown'] -= 1
        prev_input = cur
        if st['countdown'] != 0:
            t += 1
            continue
        # RESOLVE
        st['resolve_counter'] += 1
        lane = (st['player_x'] - 32) >> 6
        miss = False
        if not (st['safe_mask'] >> lane & 1):
            miss = True
        elif (st['phase'] & 2) and st['air'] <= 0x21:
            miss = True
        elif (st['phase'] & 4) and st['parry_win'] == 0:
            miss = True
        if miss:
            st['lives'] -= 1
            st['postkill'] = 20
            st['fire_count'] = 0      # PARSER resets fire count on miss (client does NOT)
            st['countdown'] = 0
            # if lives == 0: next tick fails; else next pattern
            if st['lives'] != 0:
                next_pattern(st)
        else:
            if cur & 0x10:   # FIRE held at resolve
                st['boss_hp'] -= 1
                st['fire_count'] += 1
                if st['fire_count'] == 16:
                    st['lives'] = min(st['lives'] + 1, 5)
                # VRAI PARSER (0x1400f2093): fire_count=0 sur TOUS les chemins
                # post-résolution (tir normal / bonus 16 / miss) -> reset TOUJOURS.
                st['fire_count'] = 0
                if st['boss_hp'] != 0:
                    st['death'] = 13
                    next_pattern(st)
                else:
                    st['countdown'] = 0
                    st['death'] = 13
                    # next tick would fail unless this was the last tick
            else:
                next_pattern(st)
        t += 1
    # budget exhausted
    if st['boss_hp'] != 0:
        return ('fail', 'ticks exhausted, boss hp %d' % st['boss_hp'])
    return ('win', st)

def rle_decode(stream, max_ticks):
    """Decode RLE pairs; returns list of input bytes or None on error."""
    out = []
    prev = 0
    i = 0
    budget = max_ticks
    while budget > 0:
        if i + 2 > len(stream):
            return None
        run = stream[i] + 1
        cur = stream[i+1] ^ prev
        prev = cur
        i += 2
        if run > budget:
            return None
        if cur > 0x3F:
            return None
        out.extend([cur] * run)
        budget -= run
    return (out, i)

def parse_and_simulate(blob, route, mode=0):
    """Full transcription of 0x1400f1c20. Returns battle count on success, -1 on failure."""
    ln = len(blob)
    if ln - 9 > 0x752F7 or ln < 9:
        return -1
    if blob[0:2] != b'E0' or blob[2:4] != b'7\x02':
        return -1
    file_route = struct.unpack_from('<I', blob, 4)[0]
    if file_route != route:
        return -1
    n_battles = blob[8]
    if n_battles > 5:
        return -1
    if mode == 1:
        pass
    elif n_battles != 5:
        return -1
    pos = 9
    if n_battles == 0:
        return 0 if pos == ln else -1
    for battle in range(n_battles):
        if ln - pos < 2:
            return -1
        ticks = struct.unpack_from('<H', blob, pos)[0]
        if ticks == 0 or ticks > 0xAFC7:
            return -1
        pos += 2
        dec = rle_decode(blob[pos:], ticks)
        if dec is None:
            return -1
        inputs, consumed = dec
        pos += consumed
        res = simulate_battle(battle, route, ticks, lambda t, inp=inputs: inp[t])
        if res[0] != 'win':
            return -1
    if pos != ln:
        return -1
    return n_battles

if __name__ == '__main__':
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Vérifie un replay E-07 localement.")
    parser.add_argument(
        "replay",
        nargs="?",
        type=Path,
        default=Path(__file__).with_name("delivery.e07"),
    )
    args = parser.parse_args()
    blob = args.replay.read_bytes()
    print('attempt.e07 mode=1:', parse_and_simulate(blob, 0x017F54CF, mode=1))
    print('attempt.e07 mode=0:', parse_and_simulate(blob, 0x017F54CF, mode=0))
