"""Alternatives Holdings sub-page: invented look-through holdings for every fund in gen_portfolio.ALTS."""
import json
import os
import random

import gen_portfolio as G

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, '..', 'templates', 'alts.html')

A1 = ['Northwind', 'Cortexa', 'Arcadia', 'Bramble', 'Corvane', 'Halberd', 'Lumen', 'Pinecrest', 'Quillon', 'Redfern', 'Sablecore', 'Tamarind',
      'Vireo', 'Wexford', 'Yardley', 'Zephyr', 'Alder', 'Birchway', 'Calloway', 'Dunmore', 'Everly', 'Fennick', 'Glenhaven', 'Holloway', 'Ivory',
      'Juniperline', 'Larkspur', 'Meadowbrook', 'Norland', 'Oakridge', 'Pelham', 'Quarrystone', 'Rowan', 'Selwyn', 'Thornbury']
PE_SEC = [('Software', 'Labs'), ('Healthcare', 'Health'), ('Industrial', 'Industrial'), ('Business Services', 'Partners'), ('Consumer', 'Brands'),
          ('Fintech', 'Pay'), ('Aerospace & Defense', 'Systems'), ('Food', 'Foods'), ('Distribution / Industrial', 'Logistics'), ('AI / Software', 'AI')]
VC_SEC = [('AI / Software', 'AI'), ('Fintech', 'Finance'), ('Enterprise Software', 'Cloud'), ('Healthcare', 'Bio'), ('Semiconductors', 'Silicon'), ('Robotics', 'Robotics')]
RE_SEC = ['Multifamily', 'Industrial', 'Medical Office', 'Senior Living', 'Self Storage', 'Student Housing', 'Mixed Use', 'Office']
CITIES = [('Austin', 'TX'), ('Dallas', 'TX'), ('Nashville', 'TN'), ('Charlotte', 'NC'), ('Raleigh', 'NC'), ('Tampa', 'FL'), ('Orlando', 'FL'),
          ('Denver', 'CO'), ('Atlanta', 'GA'), ('Columbus', 'OH'), ('Indianapolis', 'IN'), ('Salt Lake City', 'UT'), ('Boise', 'ID'), ('Kansas City', 'MO')]
INF_SEC = [('Digital Infrastructure', ['fiber network', 'data center campus', 'tower portfolio']), ('Energy Transition', ['solar portfolio', 'battery storage', 'wind farm']),
           ('Transportation', ['toll road', 'port terminal', 'rail car leasing']), ('Utilities', ['water utility', 'gas distribution', 'district energy'])]
HF_BOOK = {'Multi-Strategy': ['Fundamental equity', 'Credit', 'Macro rates', 'Quant equity', 'Event driven'], 'Global Macro': ['Rates', 'FX', 'Commodities', 'Equity index'],
           'Equity Long/Short': ['US long book', 'US short book', 'Europe long/short', 'Asia long/short'], 'Credit': ['Stressed credit', 'Structured credit', 'Capital structure arb'],
           'Relative Value': ['Fixed income arbitrage', 'Convertible arbitrage', 'Volatility'], 'Event Driven': ['Merger arbitrage', 'Special situations', 'Activist']}
CLS = {G.PE: 'pe', G.VC: 'pe', G.RE: 're', G.PC: 'cr', G.INF: 'inf', G.HF: 'hf'}
# single-asset holdings: (sector, state where it is a property)
DIRECT = {'ASHFORD HEALTHCARE CO-INVEST LLC': ('Healthcare', None), 'BLUE HERON INDUSTRIAL CO-INVEST LP': ('Industrial', None),
          'COPPERLEAF HEALTH CO-INVEST LLC': ('Healthcare', None), 'GRANITE PEAK LOGISTICS CO-INVEST LP': ('Industrial', 'GA'),
          'HARBOR SQUARE MEDICAL OFFICE LLC': ('Medical Office', 'NC')}


def title(s):
    keep = ('LP', 'LLC', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'FOF', 'LTD')
    t = ' '.join(w if w in keep else w.capitalize() for w in s.split())
    return t.replace('Fof', 'FoF').replace('Ltd', 'Ltd.').replace('Long/short', 'Long/Short').replace('Co-invest', 'Co-Invest')


def build():
    R = random.Random(7); used = set()

    def cname(suffix):
        while True:
            n = R.choice(A1) + ' ' + suffix
            if n not in used: used.add(n); return n

    positions = []; statez = {}; statenames = {}; direct_sg = {}
    for a in G.ALTS:
        desc, sc, mgr, strat, veh, nav, com, cal, share, own, flows = a
        navm, comm, calm = nav / 1e6, com / 1e6, cal / 1e6
        dpi = 0.0 if sc == G.HF else (R.uniform(0.35, 0.95) if ('VII' in desc or ' V ' in desc + ' ' or 'III' in desc) else R.uniform(0.0, 0.25))
        p = {'cls': CLS[sc], 'mgr': mgr, 'fund': title(desc), 'vehicle': veh, 'own': (f'{own:.2f}%' if own else '—'),
             'nav': round(navm, 3), 'committed': round(comm, 3), 'called': round(calm, 3), 'unfunded': round(max(comm - calm, 0), 3), 'dist': round(calm * dpi, 3)}
        if veh == 'Fund' and own:
            p['fundSize'] = round(comm / (own / 100), 3); p['fundNav'] = round(navm / (own / 100), 3); p['ltRatio'] = round(own / 100, 4)
            p['holdingsDate'] = '2026-09-30'
            hold = []
            if sc == G.HF:
                st_ = strat.split(' - ')[1]; p['holdingsDate'] = '2026-10-31'
                p['holdingsNote'] = 'Open-end %s fund, monthly NAV (10/31/26). Strategy books: %s. Position-level look-through is not provided.' % (st_.lower(), ', '.join(HF_BOOK[st_]).lower())
            elif sc == G.RE or 'RE Debt' in strat:
                w = [R.uniform(0.5, 1.5) for _ in range(R.randint(6, 10))]
                for x in w:
                    city, st = R.choice(CITIES); typ = R.choice(RE_SEC); nm = cname(typ.split()[0])
                    fv = round(p['fundNav'] * 0.9 * x / sum(w), 3)
                    hold.append({'c': f'{nm} ({city})', 'sector': typ if sc == G.RE else 'RE Debt — ' + typ, 'geo': 'US', 'fv': fv})
                    statez[st] = statez.get(st, 0) + fv * p['ltRatio']; statenames.setdefault(st, []).append(nm)
                p['holdingsNote'] = 'Property-level fair values from the Q3 2026 report; look-through uses your share of the fund.'
            elif sc == G.INF:
                w = [R.uniform(0.5, 1.5) for _ in range(R.randint(5, 8))]
                for x in w:
                    sec, kinds = R.choice(INF_SEC)
                    hold.append({'c': f'{R.choice(A1)} {R.choice(kinds).title()}', 'sector': sec, 'geo': R.choice(['US', 'US', 'Europe', 'North America']),
                                 'fv': round(p['fundNav'] * 0.92 * x / sum(w), 3)})
                p['holdingsNote'] = 'Asset-level fair values from the Q3 2026 report; look-through uses your share of the fund.'
            elif sc == G.PC:
                w = [R.uniform(0.5, 1.5) for _ in range(R.randint(7, 11))]
                for x in w:
                    sec, suf = R.choice(PE_SEC)
                    hold.append({'c': f'{cname(suf)} (senior loan)', 'sector': sec, 'geo': R.choice(['US', 'US', 'US', 'Europe']), 'fv': round(p['fundNav'] * 0.88 * x / sum(w), 3)})
                p['holdingsNote'] = 'Top loans by fair value from the Q3 2026 report; look-through uses your share of the fund.'
            else:
                pool = VC_SEC if sc == G.VC else PE_SEC
                w = [R.uniform(0.4, 1.6) for _ in range(R.randint(7, 11))]
                fof = 'FoF' in strat or 'Secondaries' in strat
                for x in w:
                    sec, suf = R.choice(pool)
                    if fof:
                        hold.append({'c': f'{R.choice(A1)} Capital Partners {R.choice(["IV", "V", "VI", "VII"])}', 'sector': 'Diversified', 'geo': 'US',
                                     'fv': round(p['fundNav'] * 0.8 * x / sum(w), 3), 'f': True})
                    else:
                        hold.append({'c': cname(suf), 'sector': sec, 'geo': R.choice(['US', 'US', 'US', 'Europe', 'North America']), 'fv': round(p['fundNav'] * 0.85 * x / sum(w), 3)})
                if fof: p['fof'] = True
                p['holdingsNote'] = 'Company-level fair values from the Q3 2026 report; look-through uses your share of the fund.'
            if hold: p['holdings'] = sorted(hold, key=lambda x: -x['fv'])
        else:
            sec, st = DIRECT[desc]
            direct_sg[p['fund']] = {'sec': sec, 'geo': 'US'}
            if st:
                statez[st] = statez.get(st, 0) + navm; statenames.setdefault(st, []).append(p['fund'].replace(' LP', '').replace(' LLC', ''))
            p['holdingsNote'] = 'Single-asset co-investment / direct holding. This is the holding.'
        positions.append(p)

    statez = {k: round(v, 2) for k, v in sorted(statez.items(), key=lambda x: -x[1])}
    js = lambda o: json.dumps(o, ensure_ascii=False)
    h = open(TEMPLATE, encoding='utf8').read()
    old = 'Granite Peak appears in three vehicles (two equity funds and a debt fund).'
    if old not in h: raise SystemExit('alts template text changed: ' + old)
    h = h.replace(old, 'Granite Peak appears in four vehicles (two equity funds, a debt fund and a logistics co-invest).')
    fill = {'POSITIONS': '[\n' + ',\n'.join(' ' + js(p) for p in positions) + '\n]', 'DIRECT_SG': js(direct_sg), 'STATEZ': js(statez),
            'STATENAMES': js({k: v[:5] for k, v in statenames.items()}),
            'STATE_FALLBACK': ' · '.join(f'{k} ${v:.1f}M' for k, v in statez.items()) + ' (real estate look-through).'}
    for k, v in fill.items():
        if '@@%s@@' % k not in h: raise SystemExit('missing slot ' + k)
        h = h.replace('@@%s@@' % k, v)
    return h
