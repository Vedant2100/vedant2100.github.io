"""Build _includes/sky.html: the real sky over Joshua Tree, 21 Dec 2026, 11 pm PST.

Left margin: the south, with Orion and Canis Major. Right margin: the northeast,
with the Big Dipper and Polaris. The brightest named stars show their name and distance
on hover. Star data: HYG Database v4.1 (CC BY-SA 4.0).
"""
import csv, math, sys

CAT = sys.argv[1]
OUT = sys.argv[2]
LAT, LON = 33.87, -115.90            # Joshua Tree National Park
JD = 2461396.5 + 7 / 24              # 2026-12-22 07:00 UTC = 21 Dec, 11 pm PST
MAXMAG = 5.3


def altaz(ra_h, dec_d):
    gmst = (280.46061837 + 360.98564736629 * (JD - 2451545.0)) % 360
    ha = math.radians((gmst + LON - ra_h * 15) % 360)
    d, l = math.radians(dec_d), math.radians(LAT)
    alt = math.asin(math.sin(d) * math.sin(l) + math.cos(d) * math.cos(l) * math.cos(ha))
    az = math.atan2(-math.sin(ha) * math.cos(d),
                    math.cos(l) * math.sin(d) - math.sin(l) * math.cos(d) * math.cos(ha))
    return math.degrees(alt), math.degrees(az) % 360


stars = []
with open(CAT) as f:
    for r in csv.DictReader(f):
        if r['proper'] == 'Sol' or float(r['mag']) > MAXMAG:
            continue
        alt, az = altaz(float(r['ra']), float(r['dec']))
        if alt < 1:
            continue
        stars.append(dict(name=r['proper'], bayer=r['bayer'], con=r['con'], mag=float(r['mag']),
                          dist=float(r['dist']), alt=alt, az=az))

FIGURES = {
    'Ori': [('Alp', 'Gam'), ('Alp', 'Zet'), ('Gam', 'Del'), ('Zet', 'Eps'), ('Eps', 'Del'),
            ('Zet', 'Kap'), ('Del', 'Bet'), ('Alp', 'Lam'), ('Gam', 'Lam')],
    'CMa': [('Alp', 'Bet'), ('Alp', 'Omi-2'), ('Omi-2', 'Del'), ('Del', 'Eps'), ('Del', 'Eta')],
    'UMa': [('Alp', 'Bet'), ('Bet', 'Gam'), ('Gam', 'Del'), ('Del', 'Alp'), ('Del', 'Eps'),
            ('Eps', 'Zet'), ('Zet', 'Eta')],
}
# Hover labels (name and distance) on every named star brighter than this.
LABEL_MAG = 2.6
SUFFIX = {('Ori', 'Eps'): "Orion's Belt", ('Ori', 'Zet'): "Orion's Belt", ('Ori', 'Del'): "Orion's Belt"}


def proj(alt, az, alt0, az0, k):
    a, z, a0, z0 = map(math.radians, (alt, az, alt0, az0))
    c = math.sin(a0) * math.sin(a) + math.cos(a0) * math.cos(a) * math.cos(z - z0)
    kk = 2 * k / (1 + c)
    x = kk * math.cos(a) * math.sin(z - z0)
    y = kk * (math.cos(a0) * math.sin(a) - math.sin(a0) * math.cos(a) * math.cos(z - z0))
    return x, y, c


def ly(pc):
    v = pc * 3.2616
    if v < 20:
        return f"{v:.1f} light-years"
    if v < 100:
        return f"{v:.0f} light-years"
    return f"{round(v, -1 if v < 1000 else -2):,.0f} light-years"


def panel(cls, alt0, az0, cons, cx_frac, label_side, note=None, W=480, H=1000, scale=6.8):
    k = scale * 180 / math.pi
    pts, dots, named = {}, [], []
    for s in stars:
        x, y, c = proj(s['alt'], s['az'], alt0, az0, k)
        if c <= 0:
            continue
        X, Y = W * cx_frac + x, H / 2 - y
        if not (-4 < X < W + 4 and -4 < Y < H + 4):
            continue
        r = max(0.5, min(2.6, 0.5 + 0.38 * (MAXMAG - s['mag'])))
        o = max(0.22, min(0.95, 0.22 + 0.12 * (MAXMAG - s['mag'])))
        pts[(s['con'], s['bayer'])] = (X, Y)
        label = None
        if s['name'] and s['mag'] <= LABEL_MAG and s['dist'] < 10000:
            name = s['name'] + (f" · {SUFFIX[(s['con'], s['bayer'])]}" if (s['con'], s['bayer']) in SUFFIX else '')
            label = (name, ly(s['dist']))
        dot = f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="{r:.2f}" fill-opacity="{o:.2f}"/>'
        if label:
            tx = min(max(X, 70), W - 70)
            named.append(f'<g class="sky__named"><circle class="sky__hit" cx="{X:.1f}" cy="{Y:.1f}" r="12"/>{dot}'
                         f'<text x="{tx:.1f}" y="{Y + 22:.1f}" text-anchor="middle">{label[0]}'
                         f'<tspan class="sky__dist" x="{tx:.1f}" dy="17">{label[1]}</tspan></text></g>')
        else:
            dots.append(dot)
    lines = []
    for con in cons:
        for a, b in FIGURES[con]:
            (x1, y1), (x2, y2) = pts[(con, a)], pts[(con, b)]
            lines.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
    extra = ''
    if 'UMa' in cons:  # pointer stars: Merak -> Dubhe -> Polaris
        (x1, y1), (x2, y2) = pts[('UMa', 'Alp')], next(p for (c, b), p in pts.items() if c == 'UMi' and b == 'Alp')
        extra = f'<line class="sky__pointer" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>'
    if note:
        extra += (f'<g class="sky__named sky__note"><circle class="sky__hit" cx="{W - 24}" cy="{H - 24}" r="12"/>'
                  f'<circle cx="{W - 24}" cy="{H - 24}" r="0.9" fill-opacity="0.5"/>'
                  f'<text x="{W - 16}" y="{H - 64}" text-anchor="end">{note[0]}<tspan x="{W - 16}" dy="16">{note[1]}</tspan></text></g>')
    return (f'<svg class="sky__panel {cls}" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">'
            f'<g class="sky__lines">{"".join(lines)}</g>{extra}<g>{"".join(dots)}</g>{"".join(named)}</svg>')


south = panel('sky__south', 50, 172, ['Ori', 'CMa'], 0.36, 'right')
north = panel('sky__north', 24, 20, ['UMa'], 0.66, 'left', scale=5.6,
              note=('Joshua Tree, 21 Dec, 11 pm', 'star data: HYG Database'))
def overhead(W=1600, H=1000, scale=6.8):
    """The sky straight overhead (north up), dots only, for behind the text column."""
    k = scale * 180 / math.pi
    dots = []
    for s in stars:
        x, y, c = proj(s['alt'], s['az'], 90, 180, k)
        X, Y = W / 2 - x, H / 2 + y
        if not (0 <= X <= W and 0 <= Y <= H):
            continue
        r = max(0.5, min(2.2, 0.5 + 0.34 * (MAXMAG - s['mag'])))
        o = max(0.3, min(1, 0.3 + 0.14 * (MAXMAG - s['mag'])))
        dots.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="{r:.2f}" fill-opacity="{o:.2f}"/>')
    return (f'<svg class="sky__overhead" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">'
            f'{"".join(dots)}</svg>')


mid = overhead()
html = ('{%- comment -%} Real night sky over Joshua Tree, 21 Dec 2026, 11 pm PST. Generated by a script from the '
        'HYG Database v4.1 (CC BY-SA 4.0, astronexus.com). {%- endcomment -%}\n'
        f'<div class="sky sky--overhead" aria-hidden="true">{mid}</div>'
        f'<div class="sky" aria-hidden="true">{south}{north}</div>\n')
open(OUT, 'w').write(html)
print('written', OUT, len(html))
