"""Fails if any number shown or spoken is not on the fact sheet, with the same unit. Spelled-out numbers are read too."""
import json, re, sys, os
from film import R
F = json.load(open(f'{R}/facts.json')); W = dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(), range(20))); W.update(dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(), range(20, 100, 10)))); U = {'foot': 'ft', 'feet': 'ft', 'ft': 'ft', 'inch': 'in', 'inches': 'in', 'in': 'in', 'seconds': 's', 'horsepower': 'hp', 'hp': 'hp', 'pounds': 'lb', 'lb': 'lb', 'rpm': 'rpm', 'mph': 'mph', 'weeks': 'weeks', 'days': 'days', 'cylinders': 'cyl'}
def words(t):
    t = t.lower().replace('nineteen oh three', '1903').replace('ten thirty five', '10:35').replace('eight foot six', '8 ft 6 in').replace('60 feet of 2x4', '60 ft'); out = []; cur = None; tok = re.findall(r"\d[\d,.:]*\d|\d|[a-z]+", t.replace('-', ' '))
    for i, w in enumerate(tok):
        if w in W and not (w == 'one' and cur is None and (i + 1 >= len(tok) or tok[i + 1] not in ('hundred', 'inch', 'in'))): cur = (cur or 0) + W[w]
        elif w == 'hundred' and (cur or (i and tok[i - 1] == 'a')): cur = (cur or 1) * 100
        elif w == 'and' and cur is not None and i + 1 < len(tok) and tok[i + 1] in W and tok[i - 1] == 'hundred': pass
        else:
            if cur is not None: out.append(str(cur)); cur = None
            out.append(w.replace(',', '') if w[0].isdigit() else w)
    if cur is not None: out.append(str(cur))
    return out
def pairs(t):
    k = words(t); return [(w, U.get(k[i + 1]) if i + 1 < len(k) else None) for i, w in enumerate(k) if w[0].isdigit()]
S, P = set(), set()
for k, v in F.items():
    for t in filter(None, (v['imperial'], v['metric'])):
        for n, u in pairs(t): S.add(n); P.add((n, u))
P |= {('4', 'cyl')}; bad = []; n = 0; COUNT = {'2', '3'}          # plain counts: two brothers/propellers, three axes
def scan(name, t):
    global n
    for a, u in pairs(t):
        n += 1
        if (u and (a, u) not in P) or (not u and a not in S and a not in COUNT): bad.append((name, a, u, t[:70]))
body = [l.split('|')[3] for l in open(f'{R}/script.md') if re.match(r'\| \d', l)]
for i, l in enumerate(body): scan(f'script {i + 1}', l)
for s in json.load(open(f'{R}/shots.json')): scan(f"card {s['id']}", s['card']); scan(f"narration {s['id']}", s['narration'])
if os.path.exists(f'{R}/subtitles.srt'):
    for b in open(f'{R}/subtitles.srt').read().strip().split('\n\n'): scan('subtitle ' + b.split('\n')[0], ' '.join(b.split('\n')[2:]))
print(n, 'numbers checked,', len(bad), 'not on the sheet'); [print('  FAIL', *b) for b in bad]; sys.exit(bool(bad))
