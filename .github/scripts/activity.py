"""Gera dist/kauz-activity.svg na identidade Kauz Coder a partir das contribuições do GitHub.
Uso: GITHUB_TOKEN=... GH_USER=KauzCoder python activity.py   (ou --demo para dados de teste)"""
import json, os, sys, urllib.request, datetime as dt, random
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
V, L, K, W, V3, S, BD = '#8238F5', '#D5FF00', '#080808', '#F5F5F5', '#A57CF8', '#8A8A8A', '#262626'
LEVELS = ['#161616', '#2a1650', '#4b2496', '#8238F5', '#D5FF00']
F = {k: TTFont(os.path.join(HERE, f'GeistMono-{n}.ttf')) for k, n in (('semi', 'SemiBold'), ('med', 'Medium'), ('reg', 'Regular'))}

def tp(txt, font, size, x, y, track=0.0):
    f = F[font]; gs = f.getGlyphSet(); cm = f.getBestCmap(); s = size / f['head'].unitsPerEm
    pen = SVGPathPen(gs); cx = x
    for ch in txt:
        g = cm.get(ord(ch))
        if g is None: cx += size * .6; continue
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx, y))); cx += gs[g].width * s + track * size
    return pen.getCommands(), cx - x
def P(txt, font, size, x, y, fill, track=0.0, anchor='start'):
    if anchor == 'end': x -= tp(txt, font, size, 0, 0, track)[1]
    return f'<path d="{tp(txt, font, size, x, y, track)[0]}" fill="{fill}"/>'

def fetch(user, token):
    q = '{user(login:"%s"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}' % user
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q}).encode(),
                                 {'Authorization': f'bearer {token}', 'Content-Type': 'application/json'})
    cal = json.load(urllib.request.urlopen(req))['data']['user']['contributionsCollection']['contributionCalendar']
    return [[(d['date'], d['contributionCount']) for d in w['contributionDays']] for w in cal['weeks']], cal['totalContributions']

def demo():
    random.seed(4); end = dt.date(2026, 12, 17); start = end - dt.timedelta(days=end.weekday() + 1 + 52 * 7)
    weeks, cur = [], []
    for i in range((end - start).days + 1):
        d = start + dt.timedelta(days=i); c = 0 if random.random() < .35 else int(random.expovariate(.25))
        cur.append((d.isoformat(), c))
        if len(cur) == 7: weeks.append(cur); cur = []
    if cur: weeks.append(cur)
    return weeks, sum(c for w in weeks for _, c in w)

def streaks(days):
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0; best = max(best, run)
    cur = 0
    for i, (_, c) in enumerate(reversed(days)):
        if c: cur += 1
        elif i == 0: continue  # hoje ainda sem contribuição não quebra a sequência
        else: break
    return cur, best

def render(weeks, total):
    days = [d for w in weeks for d in w]
    cur, best = streaks(days)
    mx = max([c for _, c in days] + [1])
    def lvl(c):
        if c == 0: return 0
        r = c / mx
        return 1 if r < .25 else 2 if r < .5 else 3 if r < .8 else 4
    Wd, pd = 1280, 48
    cell, gap = 17, 4; gx = pd; gy = pd + 190
    gridw = len(weeks) * (cell + gap) - gap
    Hd = gy + 7 * (cell + gap) - gap + 40 + 22 + pd
    o = [f'<rect x=".5" y=".5" width="{Wd-1}" height="{Hd-1}" fill="{K}" stroke="{BD}"/>']
    o.append(P('CONTRIBUIÇÕES · ÚLTIMOS 12 MESES', 'med', 13, pd, pd + 14, S, .14))
    stats = [(f'{total}', 'contribuições', L), (f'{cur}', 'dia seguido (atual)' if cur == 1 else 'dias seguidos (atual)', W), (f'{best}', 'dia na maior sequência' if best == 1 else 'dias na maior sequência', W)]
    x = pd
    for i, (n, lab, c) in enumerate(stats):
        o.append(P(n, 'semi', 44 if i == 0 else 32, x, pd + 76, c, -.01))
        o.append(P(lab, 'reg', 14, x, pd + 104, S))
        x += 300
    # grade (Bayer-like stagger na entrada)
    o.append('<style>.d{animation:a .4s ease-out both}@keyframes a{from{opacity:0}}@media (prefers-reduced-motion:reduce){.d{animation:none}}</style>')
    sx = gx + (Wd - 2 * pd - gridw) / 2
    months = {}
    for wi, w in enumerate(weeks):
        for di, (date, c) in enumerate(w):
            y = gy + di * (cell + gap); x = sx + wi * (cell + gap)
            o.append(f'<rect class="d" style="animation-delay:{(wi*.012):.2f}s" x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" fill="{LEVELS[lvl(c)]}"/>')
            if date[8:10] <= '07' and di == 0: months[wi] = date[5:7]
    MES = ['JAN','FEV','MAR','ABR','MAI','JUN','JUL','AGO','SET','OUT','NOV','DEZ']
    for wi, m in months.items():
        if wi < len(weeks) - 2: o.append(P(MES[int(m)-1], 'reg', 12, sx + wi * (cell + gap), gy - 12, S, .08))
    ly = gy + 7 * (cell + gap) + 26
    lx = Wd - pd - 5 * (cell + gap) - 70
    o.append(P('menos', 'reg', 12, lx - 12, ly + 12, S, anchor='end'))
    for i, c in enumerate(LEVELS): o.append(f'<rect x="{lx + i*(cell+gap)}" y="{ly}" width="{cell}" height="{cell}" fill="{c}"/>')
    o.append(P('mais', 'reg', 12, lx + 5 * (cell + gap) + 8, ly + 12, S))
    upd = dt.datetime.now(dt.timezone.utc).strftime('%d/%m/%Y')
    o.append(P(f'atualizado em {upd} · KAUZ CODER', 'reg', 12, pd, ly + 12, '#5A5A5A'))
    label = f'{total} contribuições nos últimos 12 meses; sequência atual de {cur} dias; maior sequência de {best} dias'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd}" height="{Hd}" viewBox="0 0 {Wd} {Hd}" role="img" aria-label="{label}">' + ''.join(o) + '</svg>'

if __name__ == '__main__':
    weeks, total = demo() if '--demo' in sys.argv else fetch(os.environ.get('GH_USER', 'KauzCoder'), os.environ['GITHUB_TOKEN'])
    os.makedirs('dist', exist_ok=True)
    open('dist/kauz-activity.svg', 'w').write(render(weeks, total))
    print('ok', total)
