#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only WITH GPL-3.0-linking-exception
"""Compose the FM-1 duo boot demo "Lumen Duo" and emit app/demo_song.inc.

Original composition, D minor, 110 BPM. Ten 4-bar sections played in order,
then the song loops. Unit A (role 1) plays drums and bass; unit B (role 2)
plays keys, pad, arp, lead and bell. Both units share the same timeline.

Run:  python3 tools/compose_demo.py  (writes app/demo_song.inc)
"""
import os, sys

TEMPO = 110
# 808 drum bits
BD, SD, LT, MT, HT, RS, CP, CB, CY, OH, CH = range(11)

# Chord ids in the project chord table (1-based): 1 major, 2 minor,
# 13 open major (maj7 add9), 14 open minor (m7 add9).
MAJ, MIN, OMAJ, OMIN = 1, 2, 13, 14

PROG = {
    'V': [(38, 'm'), (34, 'M'), (41, 'M'), (36, 'M')],   # Dm  Bb  F   C
    'C': [(34, 'M'), (36, 'M'), (33, 'm'), (38, 'm')],   # Bb  C   Am  Dm
    'B': [(43, 'm'), (34, 'M'), (38, 'm'), (36, 'M')],   # Gm  Bb  Dm  C
}
#           name      progression  per-section arrangement keys
SONG = [
    ('INTRO',   'V'),
    ('VERSE1',  'V'),
    ('VERSE2',  'V'),
    ('CHORUS1', 'C'),
    ('CHORUS2', 'C'),
    ('BREAK',   'B'),
    ('BUILD',   'V'),
    ('CHORUS1', 'C'),
    ('CHORUS2', 'C'),
    ('OUTRO',   'V'),
]

class Track:
    def __init__(self):
        self.cells = [None] * 64   # (note, vel, flags) or drums (mask, vel)
    def note(self, step, note, length=1, vel=96, chord=0, gate=10):
        assert 0 <= step < 64 and 1 <= length and step + length <= 64, (step, length)
        if length == 1:
            self._put(step, note, vel, chord | (gate << 5))
        else:
            # Tie holds through empty cells; the closing cell repeats the
            # same pitch untied so the voice is kept and then released.
            self._put(step, note, vel, chord | (15 << 5) | (1 << 12))
            self._put(step + length - 1, note, vel, chord | (13 << 5))
    def _put(self, step, note, vel, flags):
        assert self.cells[step] is None, ('overlap', step)
        self.cells[step] = ('n', note, vel, flags)
    def drum(self, step, bits, vel):
        m = 0
        for b in bits: m |= 1 << b
        old = self.cells[step]
        if old:
            m |= old[1]; vel = max(vel, old[2])
        self.cells[step] = ('d', m, vel)

# ---------------------------------------------------------------- unit A
def drums(sec, prog):
    t = Track()
    for bar in range(4):
        o = bar * 16
        last = bar == 3
        if sec == 'INTRO':
            for s in range(0, 16, 2): t.drum(o + s, [CH], 52 + (s % 4 == 0) * 10)
            t.drum(o + 14, [OH], 58)
            if bar >= 2: t.drum(o + 0, [BD], 84)
            if last:
                for s in (12, 13, 14, 15): t.drum(o + s, [SD], 50 + (s - 12) * 12)
        elif sec in ('VERSE1', 'VERSE2', 'OUTRO'):
            if sec == 'OUTRO' and last:
                t.drum(o, [BD, CY], 110)
                continue
            for s in (0, 7, 10): t.drum(o + s, [BD], 108)
            for s in (4, 12): t.drum(o + s, [SD, CP], 100)
            for s in range(0, 16, 2):
                if s != 14: t.drum(o + s, [CH], 66 + (s % 4 == 0) * 12)
            t.drum(o + 14, [OH], 70)
            if sec == 'VERSE2' and bar % 2: t.drum(o + 15, [RS], 62)
            if last and sec == 'VERSE2':
                t.drum(o + 13, [LT], 80); t.drum(o + 15, [MT], 84)
        elif sec in ('CHORUS1', 'CHORUS2'):
            for s in (0, 4, 8, 12): t.drum(o + s, [BD], 112)
            for s in (4, 12): t.drum(o + s, [SD, CP], 104)
            for s in (2, 6, 10, 14): t.drum(o + s, [OH], 72)
            for s in (1, 3, 5, 7, 9, 11, 13, 15): t.drum(o + s, [CH], 58)
            if bar == 0 and sec == 'CHORUS1': t.drum(o, [CY], 112)
            if last:
                t.drum(o + 14, [HT], 90); t.drum(o + 15, [MT], 96)
        elif sec == 'BREAK':
            for s in range(16): t.drum(o + s, [CH], 40 + (s % 4 == 0) * 16)
            for s in (4, 12): t.drum(o + s, [RS], 78)
            if bar == 0: t.drum(o, [CY], 96)
            if bar == 2: t.drum(o + 10, [CB], 64)
        elif sec == 'BUILD':
            for s in (0, 4, 8, 12): t.drum(o + s, [BD], 104)
            for s in (2, 6, 10, 14): t.drum(o + s, [CH], 62)
            if bar < 2:
                for s in (4, 12): t.drum(o + s, [SD], 88)
            elif bar == 2:
                for s in range(0, 16, 2): t.drum(o + s, [SD], 70 + s * 2)
            else:
                for s in range(16): t.drum(o + s, [SD], 66 + s * 3)
    return t

def bass303(sec, prog):
    t = Track()
    if sec in ('INTRO', 'BREAK'):
        return t
    for bar, (r, q) in enumerate(prog):
        o = bar * 16
        if sec in ('CHORUS1', 'CHORUS2'):
            pat = [(0, 0, 4), (2, 12, 2), (4, 0, 2), (6, 12, 2), (8, 0, 2), (10, 12, 2),
                   (12, 0, 2), (14, 7, 2)]
            for s, iv, g in pat: t.note(o + s, r + iv, 1, 112 if s % 4 == 0 else 92, gate=6)
        elif sec == 'OUTRO' and bar == 3:
            t.note(o, r, 8, 100)
        else:
            pat = [(0, 0), (3, 0), (6, 12), (8, 0), (10, 7), (13, 12)]
            if sec == 'BUILD' and bar == 3:
                pat = [(s, 12 if s % 2 else 0) for s in range(0, 16, 2)]
            for s, iv in pat:
                t.note(o + s, r + iv, 1, 112 if s in (0, 8) else 88, gate=7)
    return t

def subbass(sec, prog):
    t = Track()
    if sec not in ('INTRO', 'BREAK'):
        return t
    for bar, (r, q) in enumerate(prog):
        if sec == 'INTRO' and bar < 2: continue
        t.note(bar * 16, r, 16, 100)
    return t

# ---------------------------------------------------------------- unit B
def keys(sec, prog):
    t = Track()
    if sec in ('INTRO', 'BREAK'):
        return t
    for bar, (r, q) in enumerate(prog):
        o = bar * 16
        ch = OMIN if q == 'm' else OMAJ
        if sec == 'OUTRO' and bar == 3:
            t.note(o, r + 12, 16, 92, ch); continue
        if sec in ('CHORUS1', 'CHORUS2'):
            for s, l in ((0, 3), (3, 3), (8, 2), (11, 3)):
                t.note(o + s, r + 12, l, 96 if s in (0, 8) else 80, ch)
        else:
            t.note(o, r + 12, 6, 94, ch)
            t.note(o + 6, r + 12, 1, 74, ch, gate=5)
            t.note(o + 10, r + 12, 4, 80, ch)
    return t

def pad(sec, prog):
    t = Track()
    if sec in ('VERSE1',):
        return t
    for bar, (r, q) in enumerate(prog):
        t.note(bar * 16, r + 24, 16, 80 if sec != 'BREAK' else 92, MIN if q == 'm' else MAJ)
    return t

def arp(sec, prog):
    t = Track()
    if sec in ('OUTRO', 'BREAK'):
        return t
    for bar, (r, q) in enumerate(prog):
        o = bar * 16
        third = 3 if q == 'm' else 4
        shape = [0, 7, 12, third + 12, 19, third + 12, 12, 7]
        if sec == 'BUILD' and bar >= 2:
            for s in range(16):
                t.note(o + s, r + 24 + shape[s % 8], 1, 64 + s * 2 + bar * 4, gate=6)
        else:
            for i, s in enumerate(range(0, 16, 2)):
                if sec == 'INTRO' and bar < 1: break
                t.note(o + s, r + 24 + shape[(i + bar) % 8], 1, 84 if s % 4 == 0 else 70, gate=7)
    return t

# Melodies: (bar, step, note, length)
VERSE_LEAD = [
    (0, 0, 69, 4), (0, 4, 74, 2), (0, 6, 72, 2), (0, 8, 69, 6), (0, 14, 67, 2),
    (1, 0, 65, 4), (1, 4, 67, 2), (1, 6, 69, 2), (1, 8, 65, 4), (1, 12, 62, 4),
    (2, 0, 72, 4), (2, 4, 69, 2), (2, 6, 72, 2), (2, 8, 77, 6), (2, 14, 76, 2),
    (3, 0, 76, 6), (3, 6, 74, 2), (3, 8, 72, 4), (3, 12, 67, 4),
]
CHORUS_LEAD = [
    (0, 0, 77, 3), (0, 3, 77, 3), (0, 6, 74, 2), (0, 8, 77, 2), (0, 10, 79, 4), (0, 14, 77, 2),
    (1, 0, 76, 3), (1, 3, 76, 3), (1, 6, 72, 2), (1, 8, 76, 2), (1, 10, 79, 4), (1, 14, 76, 2),
    (2, 0, 76, 3), (2, 3, 72, 3), (2, 6, 69, 2), (2, 8, 72, 2), (2, 10, 76, 4), (2, 14, 74, 2),
    (3, 0, 74, 8), (3, 10, 69, 2), (3, 12, 72, 2), (3, 14, 74, 2),
]
CHORUS2_LEAD = CHORUS_LEAD[:12] + [
    (2, 0, 72, 3), (2, 3, 76, 3), (2, 6, 79, 2), (2, 8, 76, 2), (2, 10, 72, 4), (2, 14, 69, 2),
    (3, 0, 74, 4), (3, 4, 77, 4), (3, 8, 76, 4), (3, 12, 74, 4),
]
BELL_LINE = [
    (0, 0, 74, 6), (0, 6, 70, 2), (0, 8, 67, 8),
    (1, 0, 77, 6), (1, 6, 74, 2), (1, 8, 70, 8),
    (2, 0, 69, 4), (2, 4, 74, 4), (2, 8, 77, 4), (2, 12, 81, 4),
    (3, 0, 79, 8), (3, 8, 76, 4), (3, 12, 72, 4),
]

def melody(events, accent=100):
    t = Track()
    for bar, s, n, l in events:
        t.note(bar * 16 + s, n, l, accent if s % 4 == 0 else accent - 12)
    return t

def lead(sec, prog):
    if sec == 'VERSE2': return melody(VERSE_LEAD, 96)
    if sec == 'CHORUS1': return melody(CHORUS_LEAD, 104)
    if sec == 'CHORUS2': return melody(CHORUS2_LEAD, 104)
    return Track()

def bell(sec, prog):
    if sec == 'BREAK': return melody(BELL_LINE, 92)
    if sec == 'OUTRO': return melody(VERSE_LEAD[:10], 70)
    return Track()

# source, tone, level, sends (reverb + 16*delay, 0..15 each)
DX7, B303, D808, PSG, PLUCK, SAMPLE = range(6)
# FM tones from app/presets.c
ELECTRIC, BELL, ORGAN, ROUND_BASS, WARM_PAD, REED, SOFT_EP, CLAV, GUITAR, MARIMBA, \
    VIBES, BRASS, STRINGS, SUB_BASS, METAL, SOFT_LEAD = range(16)

ROLES = {
    1: dict(name='LUMEN DUO A', fx=(52, 34, 60),
            tracks=[('drums', (D808, 0, 88, 0), drums),
                    ('acid', (B303, 0, 40, 0), bass303),
                    ('sub', (DX7, SUB_BASS, 92, 0), subbass)]),
    2: dict(name='LUMEN DUO B', fx=(78, 40, 78),
            tracks=[('keys', (DX7, SOFT_EP, 96, 4 + 16 * 1), keys),
                    ('pad', (DX7, WARM_PAD, 70, 7), pad),
                    ('arp', (PLUCK, 0, 72, 3 + 16 * 4), arp),
                    ('lead', (DX7, SOFT_LEAD, 86, 3 + 16 * 3), lead),
                    ('bell', (DX7, BELL, 80, 7 + 16 * 5), bell)]),
}

def build(role):
    cfg = ROLES[role]
    pool, index, table = [], {}, []
    for sec, key in SONG:
        prog = PROG[key]
        row = []
        for _, _, fn in cfg['tracks']:
            t = fn(sec, prog)
            ev = []
            for s, c in enumerate(t.cells):
                if c is None: continue
                if c[0] == 'd':
                    ev.append((s, 0, c[2], c[1] & 255, c[1] >> 8))
                else:
                    _, n, v, f = c
                    ev.append((s, n, v, f & 255, f >> 8))
            key_ = tuple(ev)
            if key_ not in index:
                index[key_] = (len(pool), len(ev))
                pool.extend(ev)
            row.append(index[key_])
        table.append(row)
    return cfg, pool, table

def emit():
    out = ['/* Generated by tools/compose_demo.py - do not edit. */',
           '/* "Lumen Duo": original boot demo for two FM-1 units, D minor. */',
           '#define DEMO_TEMPO %d' % TEMPO,
           '#define DEMO_SECTIONS %d' % len(SONG)]
    sizes = {}
    for role in (1, 2):
        cfg, pool, table = build(role)
        out.append('#if FM1_DEMO_ROLE == %d' % role)
        out.append('#define DEMO_TRACKS %d' % len(cfg['tracks']))
        out.append('static const char demo_name[13] = "%-12s";' % cfg['name'])
        out.append('static const uint8_t demo_fx[3] = {%d, %d, %d};' % cfg['fx'])
        out.append('static const uint8_t demo_parts[DEMO_TRACKS][4] = {')
        for nm, p, _ in cfg['tracks']:
            out.append('    {%d, %d, %d, %d}, /* %s */' % (p + (nm,)))
        out.append('};')
        out.append('static const struct demo_event demo_pool[%d] = {' % len(pool))
        for i in range(0, len(pool), 6):
            out.append('    ' + ' '.join('{%d,%d,%d,%d,%d},' % e for e in pool[i:i + 6]))
        out.append('};')
        out.append('static const struct demo_ref demo_song[DEMO_SECTIONS][DEMO_TRACKS] = {')
        for (sec, _), row in zip(SONG, table):
            out.append('    {' + ', '.join('{%d,%d}' % r for r in row) + '}, /* %s */' % sec)
        out.append('};')
        out.append('#endif')
        sizes[role] = len(pool) * 5 + len(SONG) * len(cfg['tracks']) * 4
    path = os.path.join(os.path.dirname(__file__), '..', 'app', 'demo_song.inc')
    with open(path, 'w', newline='\n') as f:
        f.write('\n'.join(out) + '\n')
    print('wrote', os.path.normpath(path), 'bytes per role:', sizes)

if __name__ == '__main__':
    emit()
