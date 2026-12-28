#!/usr/bin/env python3
"""tld_dp.py : Planifie les batailles de The Last Delivery par DP rétrograde.

Grille: positions 44..596 pas 4 (139 pts, toujours ≡0 mod4: 60 et 4 sont
divisibles par 4, bornes 44/596 aussi).
Patterns: le flux LCG est FIXE (1 avance par next_pattern, résolution réussie
ou ratée); le pattern k (pour la résolution k) dépend de:
  - rng_k (avance k de la graine route+idx*0x1eef)
  - resolve_counter = k-1
  - boss_hp = HP0-(k-1) (zéro miss -> hp déterministe)
  - lane(x_{k-1}) (pour les lanes safe des attaques ciblées)
DP: feasible[k][x] = peut-on finir (k+1..N) depuis x après la résolution k?
Transition k->k+1: lane(x') ∈ safe_{k+1}(lane(x)) et |x'-x| <= 4*C+56.
Reconstruction avant depuis x=320; miss (état m) en extension si nécessaire.
"""
import struct, sys
from pathlib import Path

import tld_a_emu as emu

ROUTE = 0x017F54CF
FIRE = 0x10
XMIN, XMAX = 44, 596
GRID = list(range(XMIN, XMAX + 1, 4))          # 139 positions
NPOS = len(GRID)
POSI = {x: i for i, x in enumerate(GRID)}

def lane_of(x):
    return (x - 32) >> 6

def rep_of_lane(L):
    return 64 * L + 64                          # milieu

def gen_pattern(idx, k, m, rng_state, lane_prev):
    """Pattern de la résolution k, généré depuis lane_prev.
    m = nombre de misses avant la résolution k (hp = HP0-(k-1-m)).
    rng_state = état LCG AVANT l'avance de cette génération.
    Retourne (phase, mask, C, rng_after)."""
    st = {
        'idx': idx, 'player_x': rep_of_lane(lane_prev), 'air': 0,
        'jump_timer': 0, 'jump_count': 0, 'parry_win': 0, 'parry_cd': 0,
        'dash_cd': 0, 'lives': 5, 'boss_hp': emu.HP_TABLE[idx] - (k - 1 - m),
        'fire_count': 0, 'resolve_counter': k - 1, 'countdown': 0,
        'countdown_start': 0, 'phase': 0, 'safe_mask': 0x1FF,
        'death': 0, 'postkill': 0, 'rng': rng_state,
    }
    emu.next_pattern(st)
    return st['phase'], st['safe_mask'], st['countdown'], st['rng']

def plan_battle_dp(idx, max_miss=0, verbose=True):
    HP0 = emu.HP_TABLE[idx]
    N = HP0
    KMAX = HP0 + max_miss        # kill à la résolution HP0+m (m = misses)
    # flux LCG: rstream[k] = état après k avances
    seed = emu.u32(ROUTE + idx * 0x1eef)
    rng = seed
    rstream = [seed]
    for k in range(KMAX + 3):
        rng = emu.u32(rng * 1664525 + 1013904223)
        rstream.append(rng)

    def pat(k, m, L):
        return gen_pattern(idx, k, m, rstream[k - 1], L)

    # feasible[k][m][x] = True si depuis (après la résolution k, m misses, position x)
    # on peut finir la bataille (kill) avec <= max_miss-m misses supplémentaires.
    # Base: hp = HP0-(k-m) == 0 -> kill déjà fait -> tout position OK.
    NM = max_miss + 1
    feasible = {}
    for m in range(NM):
        k = HP0 + m
        if k <= KMAX:
            feasible[k] = feasible.get(k) or [None] * NM
            feasible[k][m] = [True] * NPOS
    # remplit les trous
    for k in range(KMAX + 1):
        if k not in feasible:
            feasible[k] = [None] * NM
        for m in range(NM):
            if feasible[k][m] is None and (k - m) >= HP0:
                feasible[k][m] = [False] * NPOS if (k - m) > HP0 else [True] * NPOS

    for k in range(KMAX - 1, -1, -1):
        cur = feasible.get(k) or [None] * NM
        for m in range(NM):
            if cur[m] is not None:
                continue  # base (kill déjà fait)
            pats = {}
            for L in range(9):
                pats[L] = pat(k + 1, m, L)
            row = [False] * NPOS
            for xi, x in enumerate(GRID):
                L = lane_of(x)
                phase, mask, C, _ = pats[L]
                reach = 4 * C + 60 - 4
                ok = False
                for Lp in range(9):
                    if not (mask >> Lp) & 1:
                        continue
                    lo = max(32 + 64 * Lp, x - reach, XMIN)
                    hi = min(95 + 64 * Lp, x + reach, XMAX)
                    if lo > hi:
                        continue
                    lo_i = (lo - XMIN + 3) // 4
                    hi_i = (hi - XMIN) // 4
                    nxt = feasible[k + 1][m]
                    for j in range(lo_i, hi_i + 1):
                        if nxt[j]:
                            ok = True
                            break
                    if ok:
                        break
                if not ok and m < max_miss:
                    # miss volontaire: position atteignable HORS lanes safe
                    unsafe_lanes = [Lp for Lp in range(9) if not (mask >> Lp) & 1]
                    nxt = feasible[k + 1][m + 1]
                    for Lp in unsafe_lanes:
                        lo = max(32 + 64 * Lp, x - reach, XMIN)
                        hi = min(95 + 64 * Lp, x + reach, XMAX)
                        if lo > hi:
                            continue
                        lo_i = (lo - XMIN + 3) // 4
                        hi_i = (hi - XMIN) // 4
                        for j in range(lo_i, hi_i + 1):
                            if nxt[j]:
                                ok = True
                                break
                        if ok:
                            break
                row[xi] = ok
            cur[m] = row
        feasible[k] = cur

    start_i = POSI[320]
    if not feasible[0][0][start_i]:
        if verbose:
            print(f"  b{idx}: DP infaisable depuis 320 (max_miss={max_miss})")
        return None, 0

    # reconstruction avant
    x_prev = 320
    m_used = 0
    segs = []
    k = 0
    while True:
        if k - m_used >= HP0:
            break  # kill fait
        k += 1
        L = lane_of(x_prev)
        phase, mask, C, _ = pat(k, m_used, L)
        reach = 4 * C + 60 - 4
        best = None
        for Lp in range(9):
            if not (mask >> Lp) & 1:
                continue
            lo = max(32 + 64 * Lp, x_prev - reach, XMIN)
            hi = min(95 + 64 * Lp, x_prev + reach, XMAX)
            lo_i = (lo - XMIN + 3) // 4
            hi_i = (hi - XMIN) // 4
            for j in range(lo_i, hi_i + 1):
                if feasible[k][m_used][j]:
                    cand = GRID[j]
                    score = (abs(cand - x_prev), -cand)
                    if best is None or score < best[0]:
                        best = (score, cand, False)
        if best is None and m_used < max_miss:
            unsafe_lanes = [Lp for Lp in range(9) if not (mask >> Lp) & 1]
            for Lp in unsafe_lanes:
                lo = max(32 + 64 * Lp, x_prev - reach, XMIN)
                hi = min(95 + 64 * Lp, x_prev + reach, XMAX)
                lo_i = (lo - XMIN + 3) // 4
                hi_i = (hi - XMIN) // 4
                for j in range(lo_i, hi_i + 1):
                    if feasible[k][m_used + 1][j]:
                        cand = GRID[j]
                        score = (abs(cand - x_prev), -cand)
                        if best is None or score < best[0]:
                            best = (score, cand, True)
        if best is None:
            print(f"  b{idx}: reconstruction bloquée à la résolution {k}")
            return None, m_used
        _, x_k, is_miss = best
        if is_miss:
            m_used += 1
            if verbose:
                print(f"  b{idx}: miss planifié à la résolution {k} (x={x_k})")
        segs.append((x_prev, x_k, C, phase, is_miss))
        x_prev = x_k
    return segs, m_used

def build_inputs(idx, segs, verbose=False):
    """Construit le flux d'inputs à partir des segments (x_start, x_end, C, phase, miss)."""
    inputs = []
    prev_input = 0
    for (x0, x1, C, phase, is_miss) in segs:
        base = len(inputs)
        R = base + C - 1
        seg = {}
        d = x1 - x0
        if abs(d) >= 4:
            dirbit = 0x02 if d > 0 else 0x01
            ticks = abs(d) // 4
            use_dash = ticks > C - 1
            if use_dash:
                ticks = (abs(d) - 60) // 4
            assert ticks <= C, f"mvt déborde: {ticks} > C={C}, d={d}"
            for i in range(ticks):
                b = dirbit
                if use_dash and i == 0:
                    b |= 0x20
                seg[base + i] = seg.get(base + i, 0) | b
        if not is_miss:
            if phase & 2:
                seg[R - 4] = seg.get(R - 4, 0) | 0x04
            if phase & 4:
                seg[R - 2] = seg.get(R - 2, 0) | 0x08
        for t in range(base, R + 1):
            inputs.append(FIRE | seg.get(t, 0))
    return inputs

def rle_encode(stream):
    out = bytearray()
    prev = 0
    i = 0
    n = len(stream)
    while i < n:
        run = 1
        while i + run < n and stream[i + run] == stream[i] and run < 256:
            run += 1
        out.append(run - 1)
        out.append(stream[i] ^ prev)
        prev = stream[i]
        i += run
    return bytes(out)

def serialize(battles):
    blob = bytearray(b'E07\x02')
    blob += struct.pack('<I', ROUTE)
    blob.append(5)
    for stream in battles:
        assert len(stream) <= 0xAFC7, f"trop de ticks: {len(stream)}"
        blob += struct.pack('<H', len(stream))
        blob += rle_encode(stream)
    return bytes(blob)

def main():
    all_inputs = []
    for idx in range(5):
        print(f"[battle {idx}] DP...")
        segs, n_miss = plan_battle_dp(idx, max_miss=4, verbose=True)
        if segs is None:
            print(f"  ECHEC battle {idx}")
            sys.exit(1)
        inputs = build_inputs(idx, segs)
        res = emu.simulate_battle(idx, ROUTE, len(inputs), lambda t, i=inputs: i[t])
        print(f"[battle {idx}] {len(inputs)} ticks, {n_miss} miss -> vérif ému: {res[0]} {res[1] if res[0]!='win' else ''}")
        if res[0] != 'win':
            sys.exit(1)
        all_inputs.append(inputs)
    blob = serialize(all_inputs)
    print(f"\n[delivery.e07] {len(blob)} octets")
    ret = emu.parse_and_simulate(blob, ROUTE, mode=0)
    print(f"[validation emu] -> {ret}")
    if ret != 5:
        sys.exit(2)
    output = Path(__file__).with_name("delivery.e07")
    output.write_bytes(blob)
    print(f"[OK] {output} écrit")

if __name__ == '__main__':
    main()
