"""The three Tools-tab pages (Yield, Fee Calculator, Correlation Matrix), every portfolio figure computed from the
synthetic portfolio. Correlations between public ETFs are historical market data and are kept as published."""
import datetime as dt
import json
import os
import re

import gen_portfolio as G

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, '..', 'templates', 'tools')


def M(v): return '$%s' % format(round(v), ',')
def MM(v): return '$%.1fM' % (v / 1e6)
def BB(v): return '$%.2fB' % (v / 1e9) if abs(v) >= 1e9 else MM(v)


BANDS = [(0.001, '#eef0f2', '#5b6570'), (1, '#e6f7ea', '#12492c'), (2, '#c2ecd0', '#12492c'), (3, '#9adfb4', '#12492c'), (4, '#72d09a', '#12492c'),
         (5, '#45bf80', '#0d3b23'), (6, '#22a06b', '#ffffff'), (99, '#14713f', '#ffffff')]


def ycell(y):
    b = next((b for b in BANDS if y < b[0]), BANDS[-1])
    return f'<td class="num yld" style="background:{b[1]};color:{b[2]}">{y:.2f}%</td>'


def fill(h, slots):
    for k, v in slots.items():
        if '@@%s@@' % k not in h: raise SystemExit('missing slot ' + k)
        h = h.replace('@@%s@@' % k, v)
    left = re.findall(r'@@[A-Z_]+@@', h)
    if left: raise SystemExit('unfilled slots: %s' % left)
    return h


class Book:
    """Latest-date figures shared by the three pages."""
    # illustrative yields and dividend rates (round numbers, not quotes)
    DIV = {'VOO': 1.2, 'VTI': 1.25, 'QQQ': 0.55, 'IVW': 0.6, 'VVAL': 2.0, 'IJH': 1.4, 'IJR': 1.6, 'IXUS': 2.9, 'IEMG': 2.5, 'BRK': 0.0}
    EQNAME = {'VOO': 'Vanguard S&P 500 ETF', 'VTI': 'Vanguard Total Stock Market ETF', 'QQQ': 'Invesco QQQ Trust', 'IVW': 'iShares S&P 500 Growth ETF',
              'VVAL': 'Vanguard Morningstar Value ETF', 'IJH': 'iShares Core S&P Mid-Cap ETF', 'IJR': 'iShares Core S&P Small-Cap ETF',
              'IXUS': 'iShares Core MSCI Total Intl Stock ETF', 'IEMG': 'iShares Core MSCI Emerging Markets ETF', 'BRK': 'Berkshire Hathaway'}
    MMF_Y, BILL_Y, FLOAT_Y = 3.80, 3.95, 5.30
    SLEEVE = {G.CORE: 'Larkfield — Core', G.PLUS: 'Larkfield — Core Plus', G.SHORT: 'Short Duration (Tsy & IG)'}

    def __init__(self, C):
        self.C = C; self.TOT = C['total']; i = G.T - 1; self.i = i
        self.bond_inc, self.bond_mv, self.bond_n = {}, {}, {}
        for b in G.BONDS:
            v = G.bond_value(b, i)
            if v <= 0: continue
            s = self.SLEEVE[b['sleeve']]
            self.bond_mv[s] = self.bond_mv.get(s, 0) + v; self.bond_n[s] = self.bond_n.get(s, 0) + 1
            self.bond_inc[s] = self.bond_inc.get(s, 0) + v * ((self.FLOAT_Y if b['floater'] else b['cpn']) / 100)
        self.eq = {r['ticker']: r['mv'] for r in C['eq_holdings']}
        self.cs = C['cash_subclass']
        # alternatives: invented three-year average cash distributions per fund, half counted as income
        DRATE = {G.PE: 0.07, G.VC: 0.004, G.RE: 0.045, G.PC: 0.095, G.INF: 0.055, G.HF: 0.0}
        NOTES = {G.PE: 'Harvesting, regular realizations', G.VC: 'Early stage, no distributions expected', G.RE: 'Income property, quarterly distributions',
                 G.PC: 'Quarterly interest distributions', G.INF: 'Contracted cash flows, quarterly distributions', G.HF: 'Open-end fund, no distributions'}
        self.alts = []
        for k, a in enumerate(G.ALTS):
            desc, sc, mgr, strat, veh, nav, com, cal, share, own, flows = a
            navv = G.ALT_VALS[desc][i]; r = DRATE[sc]
            young = com - cal > 0.4 * com
            if young or (veh != 'Fund' and sc == G.VC): r = 0.0
            vint = 2025 if young else 2018 + (k * 3) % 7
            y3 = round(navv * r * (0.9 + 0.2 * ((k * 37) % 10) / 10))
            ttm = round(y3 * (0.6 + 0.8 * ((k * 53) % 10) / 10)); y5 = round(y3 * (0.85 + 0.3 * ((k * 17) % 10) / 10))
            note = 'Still calling capital, nothing distributed yet' if young else NOTES[sc]
            keep = ('LP', 'LLC', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'LTD')
            nm = ' '.join(w if w in keep else w.capitalize() for w in desc.split()).replace('Fof', 'FoF').replace('Long/short', 'Long/Short')
            self.alts.append({'sc': sc, 'n': nm, 'v': vint, 'nav': round(navv, 2), 'ttm': ttm, 'y3': y3, 'y5': y5, 'note': note})
        self.ALT_NAV = sum(a['nav'] for a in self.alts); self.ALT_INC = sum(a['y3'] for a in self.alts) * 0.5
        self.FI_INC = sum(self.bond_inc.values()); self.EQ_INC = sum(self.eq[t] * self.DIV[t] / 100 for t in self.eq)
        self.CASH_INC = self.cs.get('Money Market Funds', 0) * self.MMF_Y / 100 + self.cs.get('US Treasury Bills', 0) * self.BILL_Y / 100
        self.INC_EX = self.FI_INC + self.EQ_INC + self.CASH_INC; self.INC = self.INC_EX + self.ALT_INC
        self.Y = self.INC / self.TOT * 100
        self.FI_T, self.EQ_T, self.CA_T, self.AL_T = C['fi_total'], C['eq_total'], C['cash_total'], C['alt_total']
        self.zero_mv = self.eq.get('BRK', 0) + self.cs.get('Cash', 0) + sum(a['nav'] for a in self.alts if a['y3'] == 0)
        self.navs = lambda scs: sum(a['nav'] for a in self.alts if a['sc'] in scs)
        self.incs = lambda scs: sum(a['y3'] for a in self.alts if a['sc'] in scs) * 0.5
        # fees: invented rates by manager
        F = [('Fixed Income', 'Larkfield Asset Management — Core', 'NAV', 18, self.bond_mv['Larkfield — Core'], 0.72),
             ('Fixed Income', 'Larkfield Asset Management — Core Plus', 'NAV', 26, self.bond_mv['Larkfield — Core Plus'], 0.85),
             ('Fixed Income', 'Custodian — short duration ladder', 'NAV', 2, self.bond_mv['Short Duration (Tsy & IG)'], 0.75),
             ('Equity', 'Ridgeway Advisors — ETF overlay', 'NAV', 6, self.EQ_T - self.eq['BRK'], 0.78)]
        mg = {}
        for a in G.ALTS:
            desc, sc, mgr, strat, veh, nav, com, cal, share, own, flows = a
            if veh != 'Fund': continue
            rate, base = {G.PE: (150, com), G.VC: (200, com), G.RE: (125, nav), G.PC: (100, nav), G.INF: (125, com), G.HF: (150, nav)}[sc]
            if 'FOF' in desc or 'SECONDARIES' in desc: rate = 75
            x = mg.setdefault(mgr, [sc, 0.0, 0.0, 0.0]); x[1] += base * rate / 1e4; x[2] += base; x[3] += base * share
        for nm, (sc, fee, base, sb) in mg.items():
            F.append(('Alternatives', nm, 'Commitment' if sc in (G.PE, G.VC, G.INF) else 'NAV', round(fee / base * 1e4), base, sb / base))
        F.append(('Cash', 'Custodian — cash and bills', 'NAV', 1, self.CA_T, 0.8))
        self.FEE = F; self.FEE_TOTAL = sum(r[3] * r[4] / 1e4 for r in F)
        self.UNCALLED = sum(max(a[6] - a[7], 0) for a in G.ALTS if a[4] == 'Fund' and a[1] != G.HF)


# ====================================================================================== Yield
def yield_doc(B):
    t = open(os.path.join(TPL, 'yield.html'), encoding='utf8').read()
    legend = open(os.path.join(TPL, 'yield_legend.html'), encoding='utf8').read()
    TOT, eq, cs, DIV = B.TOT, B.eq, B.cs, B.DIV
    CLS = [('Fixed Income', B.FI_T, B.FI_INC, '#1F3864'), ('Equity', B.EQ_T, B.EQ_INC, '#2f7d5c'), ('Alternatives', B.AL_T, B.ALT_INC, '#9a6a00'),
           ('Cash & Equivalents', B.CA_T, B.CASH_INC, '#5b6570')]
    mxc = max(x[2] for x in CLS)
    rows = ''.join(f'<tr class="clsrow"><td class="lbl"><span class="dot" style="background:{c}"></span>{n}</td><td class="num">{MM(v)}</td><td class="num">{v / TOT * 100:.1f}%</td>{ycell(i / v * 100)}<td class="num">{M(i)}</td><td class="num">{i / TOT * 1e4:.0f}</td><td class="barcell"><div class="bar" style="width:{i / mxc * 100:.1f}%;background:{c}"></div></td></tr>' for n, v, i, c in CLS)
    subs = [(s, B.bond_inc[s], '#1F3864') for s in B.bond_mv]
    subs += [('US Large Cap', sum(eq[x] * DIV[x] / 100 for x in ('VOO', 'VTI', 'QQQ', 'IVW', 'VVAL', 'BRK')), '#2f7d5c'),
             ('International Equity', sum(eq[x] * DIV[x] / 100 for x in ('IXUS', 'IEMG')), '#2f7d5c'),
             ('US Mid Cap', eq['IJH'] * DIV['IJH'] / 100, '#2f7d5c'), ('US Small Cap', eq['IJR'] * DIV['IJR'] / 100, '#2f7d5c'),
             ('Money Market Funds', cs.get('Money Market Funds', 0) * B.MMF_Y / 100, '#5b6570'), ('US Treasury Bills', cs.get('US Treasury Bills', 0) * B.BILL_Y / 100, '#5b6570')]
    for sc in (G.PC, G.INF, G.PE, G.RE, G.VC, G.HF):
        subs.append((sc, B.incs([sc]), '#9a6a00'))
    subs.sort(key=lambda x: -x[1]); mx = subs[0][1]
    crows = ''.join(f'<div class="crow"><div class="cl">{n}</div><div class="ct"><div class="cb" style="width:{v / mx * 100:.1f}%;background:{c}"></div></div><div class="cv">{v / TOT * 1e4:.0f} bps</div></div>' for n, v, c in subs)
    pc_inc = B.incs([G.PC]); core, plus = 'Larkfield — Core', 'Larkfield — Core Plus'
    ov = f'''<div class="pane on" id="ov">
<div class="kpis"><div class="kpi hero"><div class="l">Weighted portfolio yield</div><div class="v">{B.Y:.2f}%</div><div class="s">on ${TOT / 1e6:,.1f}M of market value</div></div><div class="kpi"><div class="l">Expected annual cash income</div><div class="v">{M(B.INC)}</div><div class="s">next twelve months, run rate</div></div><div class="kpi"><div class="l">Yield excluding alternatives</div><div class="v">{B.INC_EX / (TOT - B.AL_T) * 100:.2f}%</div><div class="s">on the {MM(TOT - B.AL_T)} liquid book</div></div><div class="kpi"><div class="l">Yield on earning assets only</div><div class="v">{B.INC / (TOT - B.zero_mv) * 100:.2f}%</div><div class="s">{MM(B.zero_mv)} pays nothing at all</div></div></div>
<h2>Yield by asset class</h2>
<div class="scroll"><table class="t"><thead><tr><th class="lbl">Asset class</th><th class="num">Market value</th><th class="num">Weight</th><th class="num">Yield</th><th class="num">Annual income</th><th class="num">bps of<br>portfolio</th><th>Contribution to the {B.Y:.2f}%</th></tr></thead><tbody>{rows}</tbody><tfoot><tr><td class="lbl">Total portfolio</td><td class="num">{MM(TOT)}</td><td class="num">100.0%</td>{ycell(B.Y)}<td class="num">{M(B.INC)}</td><td class="num">{B.Y * 100:.0f}</td><td></td></tr></tfoot></table></div>
{legend}
<h2>Where the {B.Y:.2f}% comes from</h2>
<p class="n">Each sub-class contribution in basis points. The bars add to the portfolio yield.</p>
{crows}
<div class="card"><h3>What the numbers say</h3><ul>
<li><b>Private credit is the largest single source of income after core bonds:</b> {MM(pc_inc)} a year, {pc_inc / TOT * 1e4:.0f} bps of the portfolio.</li>
<li>Fixed income is {B.FI_T / TOT * 100:.1f}% of the portfolio but produces {B.FI_INC / B.INC * 100:.0f}% of all income. Core Plus carries the highest bond yield at {B.bond_inc[plus] / B.bond_mv[plus] * 100:.2f}%, against {B.bond_inc[core] / B.bond_mv[core] * 100:.2f}% for Core.</li>
<li>Equity is {B.EQ_T / TOT * 100:.1f}% of assets and {B.EQ_INC / TOT * 1e4:.0f} bps of yield. ETF dividends are reinvested, so none of it reaches cash.</li>
<li><b>{MM(B.zero_mv)}, about {B.zero_mv / TOT * 100:.0f}% of the portfolio, produces no cash</b>: Berkshire, hedge funds and young venture funds.</li>
<li>Cash and equivalents yield {B.CASH_INC / B.CA_T * 100:.2f}%: money market at {B.MMF_Y:.2f}% and bills at {B.BILL_Y:.2f}% (illustrative rates).</li>
</ul></div>
</div>
'''

    def grp(n, v, i, c, extra=''): return f'<tr class="grp" style="border-left:4px solid {c}"><td colspan="7">{n} &nbsp;·&nbsp; {MM(v)} &nbsp;·&nbsp; {i / v * 100:.2f}% &nbsp;·&nbsp; {M(i)} a year{extra}</td></tr>'
    def sub(n, v, i): return f'<tr class="sub"><td class="lbl">{n}</td><td class="num">{M(v)}</td><td class="num">{v / TOT * 100:.2f}%</td>{ycell(i / v * 100 if v else 0)}<td class="num">{M(i)}</td><td class="num">{i / TOT * 1e4:.1f}</td><td></td></tr>'
    def hold(n, v, i, note): return f'<tr class="hold"><td class="lbl h">{n}</td><td class="num">{M(v)}</td><td class="num">{v / TOT * 100:.2f}%</td>{ycell(i / v * 100 if v else 0)}<td class="num">{M(i)}</td><td class="num">{i / TOT * 1e4:.1f}</td><td class="note"><span class="chip est">estimate</span> {note}</td></tr>'
    body = grp('Fixed Income', B.FI_T, B.FI_INC, '#1F3864')
    for s in sorted(B.bond_mv, key=lambda s: -B.bond_mv[s]):
        body += sub(s, B.bond_mv[s], B.bond_inc[s]) + hold(f'{s.split(" (")[0]} ({B.bond_n[s]} bonds)', B.bond_mv[s], B.bond_inc[s], 'MV-weighted coupon, floaters at %.1f%%' % B.FLOAT_Y)
    body += grp('Equity', B.EQ_T, B.EQ_INC, '#2f7d5c', ' (reinvested)')
    for scn, tks in (('US Large Cap', ['VOO', 'VTI', 'BRK', 'QQQ', 'VVAL', 'IVW']), ('International Equity', ['IXUS', 'IEMG']), ('US Mid Cap', ['IJH']), ('US Small Cap', ['IJR'])):
        body += sub(scn, sum(eq[x] for x in tks), sum(eq[x] * DIV[x] / 100 for x in tks))
        for tk in sorted(tks, key=lambda x: -eq[x]):
            body += hold(f'{tk} — {B.EQNAME[tk]}', eq[tk], eq[tk] * DIV[tk] / 100, 'Pays no dividend' if tk == 'BRK' else 'Illustrative dividend yield')
    body += grp('Alternatives', B.AL_T, B.ALT_INC, '#9a6a00', ' (income share of distributions)')
    for sc in (G.PE, G.HF, G.PC, G.RE, G.INF, G.VC):
        fs = [a for a in B.alts if a['sc'] == sc]; body += sub(sc, B.navs([sc]), B.incs([sc]))
        for a in sorted(fs, key=lambda a: -a['nav']): body += hold(a['n'], a['nav'], a['y3'] * 0.5, a['note'])
    body += grp('Cash & Equivalents', B.CA_T, B.CASH_INC, '#5b6570')
    for n, y in (('Money Market Funds', B.MMF_Y), ('US Treasury Bills', B.BILL_Y), ('Cash', 0.0)):
        v = cs.get(n, 0); body += sub(n, v, v * y / 100)
    bd = f'''<div class="pane" id="bd">
<h2>Every sleeve and holding</h2>
<p class="n">Sorted by market value within each asset class. bps = contribution to the total portfolio yield.</p>
{legend}
<div class="scroll"><table class="t"><thead><tr><th class="lbl">Holding</th><th class="num">Market value</th><th class="num">% of portfolio</th><th class="num">Yield</th><th class="num">Annual income</th><th class="num">bps</th><th>Basis</th></tr></thead><tbody>{body}</tbody></table></div>
</div>
'''
    tt = sum(a['ttm'] for a in B.alts); t3 = sum(a['y3'] for a in B.alts); t5 = sum(a['y5'] for a in B.alts)
    py = lambda d: (B.INC_EX + d * 0.5) / TOT * 100
    basis = f'''<h2>What each basis does to the whole portfolio</h2>
<table class="t"><thead><tr><th class="lbl">Basis</th><th class="num">Cash distributions<br>per year</th><th class="num">Gross cash<br>yield on alts</th><th class="num">Income only<br>at 50%</th><th class="num">Resulting<br>portfolio yield</th></tr></thead><tbody>''' + ''.join(
        f'<tr{" class=chosen" if lbl.endswith("3 year average") else ""}><td class="lbl">{lbl}</td><td class="num">{M(x)}</td><td class="num">{x / B.ALT_NAV * 100:.2f}%</td><td class="num">{x / B.ALT_NAV * 50:.2f}%</td><td class="num">{py(x):.2f}%</td></tr>'
        for lbl, x in (('Last 12 months', tt), ('3 year average', t3), ('5 year average', t5))) + f'''</tbody></table>
<div class="card"><h3>How to read the alternatives yield</h3><ul>
<li><b>Private credit and infrastructure pay regular cash.</b> They are {B.navs([G.PC, G.INF]) / B.ALT_NAV * 100:.0f}% of alternatives NAV and most of the distributions.</li>
<li><b>Hedge funds and venture pay nothing.</b> Their return shows up in NAV, not in cash, so they read as 0% here.</li>
<li>Buyout distributions are realizations, not income. Half of each distribution is counted, the convention used throughout this page.</li>
</ul></div>
</div>
'''
    # ---------- Treasury: twelve months forward
    months = [(2026 + (10 + k) // 12, (10 + k) % 12 + 1) for k in range(12)]
    inc, mat, alt, reinv = [], [], [], []
    for k_, (y, m) in enumerate(months):
        d0 = dt.date(y, m, 1); cpn = 0.0
        for b in G.BONDS:
            v = G.bond_value(b, B.i)
            if v <= 0 or b['mat'] <= d0: continue
            if b['floater']: cpn += v * B.FLOAT_Y / 1200
            elif m in (b['mat'].month, (b['mat'].month + 5) % 12 + 1): cpn += v * b['cpn'] / 200
        inc.append(round(cpn + cs.get('Money Market Funds', 0) * B.MMF_Y / 1200, 2))
        mt = sum(G.bond_value(b, B.i) for b in G.BONDS if (b['mat'].year, b['mat'].month) == (y, m) and not G.is_sma(b))
        mat.append(round(mt + (cs.get('US Treasury Bills', 0) / 6 if k_ < 6 else 0), 2))
        alt.append(round(t3 / 4 if m in (1, 4, 7, 10) else 0, 2))
        reinv.append(round(B.EQ_INC / 4 if m in (3, 6, 9, 12) else 0, 2))
    # invented spending plan: 5% of assets in grants, heavier in quarter-end months; operating costs 0.35% of assets
    wts = [1.5 if m in (3, 6, 9, 12) else 1.0 for _, m in months]
    grants = [round(0.05 * TOT * w / sum(wts), 2) for w in wts]
    opex = [round(0.0035 * TOT / 12, 2)] * 12
    fees = [round(B.FEE_TOTAL / 12, 2)] * 12; calls = [round(B.UNCALLED / 48, 2)] * 12
    MN = G.MN
    Tj = {'months': [{'k': f'{y}-{m:02d}', 'l': f'{MN[m - 1]} {str(y)[2:]}'} for y, m in months], 'inc': inc, 'mat': mat, 'alt': alt, 'reinv': reinv,
          'grants': grants, 'opex': opex, 'fees': fees, 'calls': calls, 'open': round(cs.get('Money Market Funds', 0), 2)}
    run = Tj['open']; low = (run, 0)
    for k in range(12):
        run += inc[k] + mat[k] + alt[k] - grants[k] - opex[k] - fees[k] - calls[k]
        if run < low[0]: low = (run, k)
    lowtxt = ('&minus;$%.1fM' % (-low[0] / 1e6)) if low[0] < 0 else MM(low[0])
    trtop = f'''<h2>Treasury cash management</h2>
<p class="n">Twelve months forward, November 2026 through October 2027. Positions as of 24 November 2026.</p>

<div class="kpis">
<div class="kpi hero"><div class="l">Recurring income to cash</div><div class="v">{M(sum(inc) + t3)}</div>
<div class="s">coupons, SMA interest, money market, fund distributions</div></div>
<div class="kpi"><div class="l">Principal maturing</div><div class="v">{M(sum(mat))}</div>
<div class="s">Treasury bills and the short duration ladder</div></div>
<div class="kpi"><div class="l">Reinvested, never reaches cash</div><div class="v">{M(sum(reinv))}</div>
<div class="s">ETF dividends, reinvested</div></div>
<div class="kpi"><div class="l">Known outflows</div><div class="v">{M(sum(grants) + sum(opex) + sum(fees) + sum(calls))}</div>
<div class="s">grants, opex, fees, capital calls</div></div>
</div>

<div class="card alert"><h3>Grants and capital calls run ahead of income</h3><ul>
<li>Opening cash is <b>{MM(Tj['open'])}</b> in the money market, plus <b>{MM(cs.get('US Treasury Bills', 0))}</b> of bills maturing over the next six months.</li>
<li>Grants of about <b>{MM(sum(grants))}</b> a year (5% of assets in this plan) and private fund calls of about <b>{MM(sum(calls))}</b> are the two large outflows.</li>
<li>Without rebalancing, the balance reaches its low of <b>{lowtxt}</b> in {Tj['months'][low[1]]['l']}. The plan closes that gap with about <b>{MM(max(-low[0], 0) + 50e6)}</b> of equity trims and hedge fund redemptions, scheduled ahead of the quarter-end grant months.</li>
</ul></div>

<div class="card"><h3>What to do with the cash</h3><ul>
<li><b>Keep a ladder of bills sized to the grant calendar</b>, one rung a month, rather than one long bill.</li>
<li>Rolling short bills keeps the yield without locking cash past a grant date.</li>
</ul></div>

'''
    lad = {}
    for b in G.BONDS:
        v = G.bond_value(b, B.i)
        if v > 0: lad.setdefault(min(b['mat'].year, 2036), [0, 0])[0 if G.is_sma(b) else 1] += v
    ladrows = ''.join(f'<tr><td class="lbl">{y}{"+" if y == 2036 else ""}</td><td class="num">{M(a)}</td><td class="num">{M(c)}</td><td class="num">{M(a + c)}</td></tr>' for y, (a, c) in sorted(lad.items()))
    W = [('Larkfield Core and Core Plus', B.bond_mv['Larkfield — Core'] + B.bond_mv['Larkfield — Core Plus'], B.bond_inc['Larkfield — Core'] + B.bond_inc['Larkfield — Core Plus'], True, 'SMA interest', 'Monthly, manager schedule'),
         ('Short duration ladder', B.bond_mv['Short Duration (Tsy & IG)'], B.bond_inc['Short Duration (Tsy & IG)'], True, 'Bond coupon', 'Semiannual by CUSIP'),
         ('Equity ETFs', B.EQ_T - eq['BRK'], B.EQ_INC, False, 'Fund dividend', 'Reinvested'),
         ('Berkshire Hathaway', eq['BRK'], 0.0, False, 'None', 'Pays no dividend'),
         ('Private credit and infrastructure', B.navs([G.PC, G.INF]), B.incs([G.PC, G.INF]), True, 'Fund distribution', 'Quarterly'),
         ('Buyout, venture, real estate', B.navs([G.PE, G.VC, G.RE]), B.incs([G.PE, G.VC, G.RE]), True, 'Fund distribution', 'Irregular'),
         ('Hedge funds', B.navs([G.HF]), 0.0, False, 'None', 'Stays in the fund'),
         ('Money market and bills', cs.get('Money Market Funds', 0) + cs.get('US Treasury Bills', 0), B.CASH_INC, True, 'Fund dividend, discount', 'Monthly, at maturity')]
    wrows = ''.join(f'<tr><td class="lbl">{n}</td><td class="num">{M(v)}</td><td class="num">{M(i) if to else "&ndash;"}</td><td class="num">{"&ndash;" if to else M(i)}</td>{ycell(i / v * 100 if v else 0)}<td>{typ}</td><td>{where}</td></tr>' for n, v, i, to, typ, where in W)
    trbottom = f'''<h2>Where the income comes from, and whether you ever see it</h2>
<p class="n">Every sleeve, rolled up. The last two columns are the ones that matter for treasury.</p>
<div class="scroll"><table class="t"><thead><tr><th class="lbl">Position</th><th class="num">Market value</th><th class="num">Cash income per year</th><th class="num">Reinvested per year</th><th class="num">Yield on market value</th><th>Income type</th><th>Where it goes</th></tr></thead><tbody>{wrows}</tbody></table></div>
<h2>Principal maturity ladder</h2>
<p class="n">Bond principal by year of maturity. Mortgage pools are shown at final maturity.</p>
<div class="scroll"><table class="t"><thead><tr><th class="lbl">Year</th><th class="num">Larkfield</th><th class="num">Short duration</th><th class="num">Total</th></tr></thead><tbody>{ladrows}</tbody></table></div>
</div>
'''
    me = f'''<div class="pane" id="me">
<h2>Method</h2>
<div class="card"><h3>Definition</h3><p>Yield is cash income over the next twelve months divided by current market value: bond coupons, SMA interest, ETF dividends, money market distributions and the income share of alternative fund distributions. Unrealized appreciation is not in any number on this page.</p></div>
<div class="card"><h3>Sources</h3><ul>
<li><b>Bonds:</b> coupon of each synthetic bond, market value weighted; floating rate notes at {B.FLOAT_Y:.2f}%.</li>
<li><b>ETFs:</b> an illustrative dividend yield per fund. Berkshire pays no dividend.</li>
<li><b>Cash:</b> money market {B.MMF_Y:.2f}%; bills about {B.BILL_Y:.2f}% (illustrative rates).</li>
<li><b>Alternatives:</b> invented cash distributions per fund, three year average, half counted as income.</li>
</ul></div>
<div class="card"><h3>Caveats</h3><ul><li>Synthetic demo data. All funds, managers and figures are invented.</li><li>Grants and opex in the cash calendar are a flat plan, not a schedule.</li></ul></div>
</div>
'''
    return fill(t, {'ASOF_LONG': 'November 24, 2026', 'Y_OV': ov, 'Y_BD': bd, 'Y_BASIS': basis, 'Y_ALTS': json.dumps(B.alts),
                    'Y_ALT_NAV': f'{B.ALT_NAV:.2f}', 'Y_TOTMV': f'{TOT:.2f}', 'Y_INC_EX': f'{B.INC_EX:.2f}', 'Y_T': json.dumps(Tj),
                    'Y_TRTOP': trtop, 'Y_TRBOTTOM': trbottom, 'Y_ME': me})


# ====================================================================================== Fee calculator
def fee_doc(B):
    head = open(os.path.join(TPL, 'fee_head.html'), encoding='utf8').read()
    head = re.sub(r'<title>.*?</title>', '<title>Management Fee Dashboard</title>', head)
    FEE, TOT, eq = B.FEE, B.TOT, B.eq
    dots = {'Fixed Income': 'd-fi', 'Equity': 'd-eq', 'Alternatives': 'd-alt', 'Cash': 'd-cash'}
    colors = {'Fixed Income': '#1F3864', 'Equity': '#2e8b6b', 'Alternatives': '#b8860b', 'Cash': '#6b7487'}
    by_cls = {}
    for r in FEE: by_cls[r[0]] = by_cls.get(r[0], 0) + r[3] * r[4] / 1e4
    mx = max(by_cls.values())
    bars = ''.join(f'<div class="bar-row"><div><span class="dot {dots[c]}"></span>{c}</div><div class="bar-track"><div class="bar-fill" style="width:{v / mx * 100:.1f}%;background:{colors[c]}"></div></div><div class="amt">{M(v)}</div></div>'
                   for c, v in sorted(by_cls.items(), key=lambda x: -x[1]))
    rows = ''
    for c in ('Fixed Income', 'Equity', 'Alternatives', 'Cash'):
        rs = [r for r in FEE if r[0] == c]
        rows += f'<tr class="ent-row"><td colspan="5">{c.upper()}</td></tr>'
        for r in sorted(rs, key=lambda r: -r[3] * r[4]):
            rows += f'<tr><td><span class="adot {dots[c]}"></span>{r[1]}</td><td>{r[2]}</td><td class="num">{M(r[4])}</td><td class="num">{r[3]} bps</td><td class="num fee">{M(r[3] * r[4] / 1e4)}</td></tr>'
        rows += f'<tr class="sub-row"><td colspan="4">{c} total</td><td class="num">{M(sum(r[3] * r[4] / 1e4 for r in rs))}</td></tr>'
    rows += f'<tr class="total-row"><td colspan="4">Total annual fees ({B.FEE_TOTAL / TOT * 1e4:.0f} bps of the portfolio)</td><td class="num">{M(B.FEE_TOTAL)}</td></tr>'
    ER = {'VOO': 3, 'VTI': 3, 'QQQ': 20, 'IVW': 18, 'VVAL': 8, 'IJH': 5, 'IJR': 6, 'IXUS': 7, 'IEMG': 9}      # published expense ratios, rounded
    erows = ''.join(f'<tr><td class="ername">{t} — {B.EQNAME[t]}</td><td class="num">{M(eq[t])}</td><td class="ergreen">{ER[t]} bps</td><td class="num">{M(eq[t] * ER[t] / 1e4)}</td></tr>' for t in sorted(ER, key=lambda t: -eq[t]))
    fa = sum(r[3] * r[4] * r[5] / 1e4 for r in FEE); tb = B.FEE_TOTAL - fa
    alt_fee = by_cls['Alternatives']; liq_fee = B.FEE_TOTAL - alt_fee
    monthly = [liq_fee / 12 + (alt_fee / 4 if m in (1, 4, 7, 10) else 0) for m in range(1, 13)]; mxm = max(monthly)
    cols = ''.join(f'<div class="cash-col"><div class="cash-val">{MM(v)}</div><div class="cash-bar{" q" if (k + 1) in (1, 4, 7, 10) else ""}" style="height:{v / mxm * 100:.0f}%"></div><div class="cash-lbl">{G.MN[k]}</div></div>' for k, v in enumerate(monthly))
    top = sorted(FEE, key=lambda r: -r[3] * r[4])[:10]; mx2 = top[0][3] * top[0][4]
    mbars = ''.join(f'<div class="bar-row"><div>{r[1].split(" — ")[0]}</div><div class="bar-track"><div class="bar-fill" style="width:{r[3] * r[4] / mx2 * 100:.1f}%;background:#1F3864"></div></div><div class="amt">{M(r[3] * r[4] / 1e4)}</div></div>' for r in top)
    body = f'''
<header><h1>Management Fee Dashboard</h1><div class="sub">Foundation A &amp; Trust B · market values as of November 24, 2026 · synthetic demo data</div></header>
<div class="tabs"><button class="tab-btn active" data-t="cur">Current Fees<span class="amt-sm">rate matrix by asset class</span></button><button class="tab-btn" data-t="fc">Forecasted Fees<span class="amt-sm">FY 2027 {M(B.FEE_TOTAL)}</span></button></div>
<div class="tab-panel active" id="cur">
<div class="kpis"><div class="kpi"><div class="lbl">Annual fees, run rate</div><div class="val">{MM(B.FEE_TOTAL)}</div><div class="note">{B.FEE_TOTAL / TOT * 1e4:.0f} bps of {BB(TOT)}</div></div><div class="kpi"><div class="lbl">Alternatives</div><div class="val">{MM(alt_fee)}</div><div class="note">{alt_fee / B.FEE_TOTAL * 100:.0f}% of all fees</div></div><div class="kpi"><div class="lbl">Fixed income managers</div><div class="val">{MM(by_cls['Fixed Income'])}</div><div class="note">Larkfield Core and Core Plus</div></div><div class="kpi"><div class="lbl">ETF expense, inside NAV</div><div class="val">{MM(sum(eq[t] * ER[t] / 1e4 for t in ER))}</div><div class="note">not invoiced, paid through returns</div></div></div>
<div class="grid"><div class="panel"><h2>Fee matrix by asset class</h2><table><thead><tr><th>Manager</th><th>Basis</th><th class="num">Fee base</th><th class="num">Rate</th><th class="num">Annual fee</th></tr></thead><tbody>{rows}</tbody></table></div>
<div><div class="panel"><h2>Fees by asset class</h2>{bars}</div><div class="panel"><h2>ETF expense ratios &mdash; bps (paid inside fund NAV)</h2><table><thead><tr><th>Fund</th><th class="num">Market value</th><th class="num">Expense</th><th class="num">Per year</th></tr></thead><tbody>{erows}</tbody></table></div></div></div>
</div>
<div class="tab-panel" id="fc">
<div class="kpis"><div class="kpi"><div class="lbl">FY 2027 forecast</div><div class="val">{MM(B.FEE_TOTAL)}</div><div class="note">flat market values, current rates</div></div><div class="kpi"><div class="lbl">Foundation A</div><div class="val">{MM(fa)}</div><div class="note">{fa / B.FEE_TOTAL * 100:.0f}% of fees</div></div><div class="kpi"><div class="lbl">Trust B</div><div class="val">{MM(tb)}</div><div class="note">{tb / B.FEE_TOTAL * 100:.0f}% of fees</div></div><div class="kpi"><div class="lbl">Largest single fee</div><div class="val">{MM(mx2 / 1e4)}</div><div class="note">{top[0][1].split(" — ")[0]}</div></div></div>
<div class="grid"><div class="panel"><h2>FY 2027 Fees by Manager</h2>{mbars}</div><div class="panel"><h2>2027 Cash Payment Timing &mdash; when fees are actually wired / deducted</h2><div class="cash-chart">{cols}</div><p style="font-size:12px;color:var(--muted);margin-top:10px">Liquid managers bill monthly; private funds call fees quarterly (darker bars).</p></div></div>
<div class="caveats"><b>Key Caveats</b><ul style="margin:8px 0 0 18px"><li>Synthetic demo data. Managers, rates and amounts are invented.</li><li>Private fund fees are charged on commitments during the investment period and on NAV after it; this forecast keeps today's basis.</li><li>Market values are held flat, so the forecast moves with the portfolio.</li></ul></div>
</div>
<script>document.querySelectorAll('.tab-btn').forEach(function(b){{b.addEventListener('click',function(){{document.querySelectorAll('.tab-btn').forEach(function(x){{x.classList.remove('active')}});document.querySelectorAll('.tab-panel').forEach(function(x){{x.classList.remove('active')}});b.classList.add('active');document.getElementById(b.dataset.t).classList.add('active');}});}});</script>
'''
    return head + body + '</body></html>'


# ====================================================================================== Correlation matrix
def corr_doc(B):
    t = open(os.path.join(TPL, 'corr.html'), encoding='utf8').read()
    TOT, eq, cs, bm = B.TOT, B.eq, B.cs, B.bond_mv
    sl = [('US Large Cap', sum(eq[x] for x in ('VOO', 'VTI', 'QQQ', 'IVW', 'VVAL', 'BRK')), 'SPY', '&mdash;', 'Good'),
          ('International Equity', eq['IXUS'] + eq['IEMG'], 'EFA + EEM', '0.83 / 0.68', 'Fair'),
          ('Larkfield Core', bm['Larkfield — Core'], 'IEF', '0.05', 'Fair'),
          ('Larkfield Core Plus', bm['Larkfield — Core Plus'], 'LQD', '0.45', 'Fair'),
          ('Short Duration (Tsy &amp; IG)', bm['Short Duration (Tsy & IG)'], 'SHY', '0.10', 'Good'),
          ('PE Buyout', B.navs([G.PE]), 'PSP', '0.87', 'Fair'), ('Hedge Funds', B.navs([G.HF]), 'QAI', '0.88', 'Fair'),
          ('Private Credit', B.navs([G.PC]), 'BIZD', '0.72', 'Fair'), ('Infrastructure', B.navs([G.INF]), 'IGF', '0.72', 'Fair'),
          ('Real Estate', B.navs([G.RE]), 'VNQ', '0.78', 'Weak'), ('Venture Capital', B.navs([G.VC]), 'IWO', '0.86', 'Weak'),
          ('US Mid Cap', eq['IJH'], 'IJH', '0.90', 'Good'), ('US Small Cap', eq['IJR'], 'IJR', '0.83', 'Good'),
          ('US Treasury Bills', cs.get('US Treasury Bills', 0), 'SHY', '0.10', 'Fair'), ('Money Market Funds', cs.get('Money Market Funds', 0), 'cash', '~0.00', 'Good')]
    sl.sort(key=lambda x: -x[1])
    rows = ''.join(f'\n        <tr><td>{n}</td><td class="num">{MM(v)}</td><td class="num">{v / TOT * 100:.2f}%</td><td>{p}</td><td class="num">{r}</td><td>{f}</td></tr>' for n, v, p, r, f in sl)
    for nm, tk, r in (('Gold', 'GLD', '0.13'), ('TIPS', 'TIP', '0.54'), ('Commodities', 'DBC', '0.35'), ('Merger arbitrage', 'MNA', '0.38'), ('Anti-beta', 'BTAL', '&minus;0.60')):
        rows += f'\n        <tr><td>{nm} <span class="fine">(not held)</span></td><td class="num">&mdash;</td><td class="num">&mdash;</td><td>{tk}</td><td class="num">{r}</td><td>Reference</td></tr>'
    eqb = (B.EQ_T + B.navs([G.PE, G.VC, G.RE, G.INF, G.HF])) / TOT * 100
    crb = (B.FI_T - bm['Short Duration (Tsy & IG)'] + B.navs([G.PC])) / TOT * 100
    gov = 100 - eqb - crb
    p4 = f'''<section class="panel" id="p4">
  <div class="card">
    <h2>Sample portfolio sub-asset classes</h2>
    <p class="fine">Weights as of 24 November 2026 (synthetic). Correlation to US large cap, 10-year monthly, from the listed proxy.</p>
    <div class="scroll">
    <table>
      <thead><tr><th>Sleeve</th><th class="num">Value</th><th class="num">Weight</th><th>Proxy</th><th class="num">r to equity</th><th>Fit</th></tr></thead>
      <tbody>{rows}
      </tbody>
    </table>
    </div>
    <h3>Rolled up, there are three bets</h3>
    <div class="scroll">
    <table>
      <thead><tr><th>Bet</th><th class="num">Weight</th><th>Contents</th></tr></thead>
      <tbody>
        <tr><td><strong>Global equity beta</strong></td><td class="num">{eqb:.1f}%</td><td>Public equity {B.EQ_T / TOT * 100:.1f}%, buyout, venture, real estate, infrastructure and hedge funds</td></tr>
        <tr><td><strong>Credit</strong></td><td class="num">{crb:.1f}%</td><td>Larkfield Core and Core Plus, private credit</td></tr>
        <tr><td><strong>Short government paper</strong></td><td class="num">{gov:.1f}%</td><td>Short duration ladder, T-bills and money market</td></tr>
      </tbody>
    </table>
    </div>
    <h3>The two weak proxies</h3>
    <ul>
      <li><strong>Venture to Russell 2000 Growth.</strong> Captures the long-duration growth factor, not stage or single-company risk.</li>
      <li><strong>Real estate to VNQ.</strong> Listed REITs are daily priced. Private funds are appraised quarterly, so their marks look far
        smoother; that reflects the measurement, not the economics. Treat the {B.navs([G.RE]) / TOT * 100:.2f}% real estate weight as equity-like and levered.</li>
    </ul>
  </div>
</section>
'''
    return fill(t, {'C_PORTFOLIO': p4, 'C_SHORT_TSY': MM(cs.get('US Treasury Bills', 0) + bm['Short Duration (Tsy & IG)']), 'C_BRK': MM(eq['BRK'])})


def build(C):
    B = Book(C)
    return {'yield': yield_doc(B), 'corr': corr_doc(B), 'fee': fee_doc(B)}
