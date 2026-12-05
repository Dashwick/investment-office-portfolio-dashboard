"""Synthetic custodian feed for the demo portfolio on the latest date.

Same 8-column 'Asset and Accrual Detail' layout a custodian export typically uses. Every row comes straight from
gen_portfolio: the names are generated already fictional, so nothing is renamed afterwards. Account numbers are
invented placeholders (DEMO-FA-..., DEMO-TB-...).
"""
import datetime as dt
import math

import openpyxl
from openpyxl.styles import Font

import gen_portfolio as G

FIXED_TIME = dt.datetime(2026, 11, 25, 6, 0, 0)     # fixed file timestamps so rebuilds are byte-stable


def build_feed(path):
    i = G.T - 1; day = G.LAST
    accounts = {}

    def acct(e, name):
        """invented account number, one per (entity, account name)"""
        k = (e, name)
        if k not in accounts: accounts[k] = 'DEMO-%s-%04d' % (G.ENT[e], 1001 + len(accounts))
        return accounts[k]

    def sh(s, e):
        return s if e == 'A' else 1 - s

    rows = {'CASH & CASH EQUIVALENTS': [], 'FIXED INCOME SECURITIES': [], 'EQUITY': [], 'PRIVATE EQUITY': []}
    for e in 'AB':
        cash = rows['CASH & CASH EQUIVALENTS']
        cash.append((acct(e, 'US TREASURIES'), 'US TREASURIES', G.MMF, G.mmf_total(i) * sh(0.75, e)))
        for d_, v, s in G.bills_for(day): cash.append((acct(e, 'US TREASURIES'), 'US TREASURIES', d_, v * sh(s, e)))
        for an, v in G.SWEEP:
            cash.append((acct(e, an), an, 'CASH', v * sh(0.7, e) * (1 + 0.15 * math.sin(i / 5 + len(an)))))
        op = G.ENT[e] + ' OPERATING CASH'
        cash.append((acct(e, op), op, 'CASH', 3.1e6 * sh(0.7, e)))
        for b in G.BONDS:
            v = G.bond_value(b, i) * sh(b['share'], e)
            if v > 1: rows['FIXED INCOME SECURITIES'].append((acct(e, b['acct']), b['acct'], b['desc'], v))
        for tk, d_, sc, v, s, px in G.EQ:
            vv = v * px[i] * sh(s, e)
            an = 'BERKSHIRE HATHAWAY' if tk == 'BRK' else 'ETFS'
            if vv > 1: rows['EQUITY'].append((acct(e, an), an, d_, vv))
        for a in G.ALTS:
            vv = G.ALT_VALS[a[0]][i] * sh(a[8], e)
            if vv > 1: rows['PRIVATE EQUITY'].append((acct(e, a[0][:20]), a[0][:20], a[0], vv))
        for d_, f_, mv in G.CLOSED:
            if f_ == G.ENT[e]: rows['PRIVATE EQUITY'].append((acct(e, d_[:20]), d_[:20], d_, mv))

    total = sum(r[3] for v in rows.values() for r in v)
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Asset and Accrual Detail - Curr'
    ws.append(['.', 'As Of Date', 'Asset Type', 'Source Account Number', 'Source Account Name', 'Security Description', 'Base Market Value', '% of Total'])
    for typ in ('FIXED INCOME SECURITIES', 'EQUITY', 'PRIVATE EQUITY', 'CASH & CASH EQUIVALENTS'):
        rr = sorted(rows[typ], key=lambda r: (r[1], -r[3])); g = sum(r[3] for r in rr)
        ws.append([typ, None, None, None, None, None, round(g, 2), round(g / total * 100, 2)])
        for a_, n_, d_, v in rr: ws.append([None, day, typ, a_, n_, d_, round(v, 2), round(v / total * 100, 2)])
    for c in ws[1]: c.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        row[1].number_format = 'mm/dd/yyyy'; row[6].number_format = '#,##0.00'
    for col, w in zip('ABCDEFGH', [26, 12, 26, 22, 24, 62, 18, 10]): ws.column_dimensions[col].width = w

    n = wb.create_sheet('About this file')
    for line in ["SYNTHETIC SAMPLE FEED (demo only) in a typical custodian 'Asset and Accrual Detail' layout.",
                 "Row 1 = headers. Group header rows: asset type in column A, group total in column G.",
                 "Position rows: B As Of Date, C Asset Type, D Source Account Number (DEMO-FA = Foundation A, DEMO-TB = Trust B),",
                 "E Source Account Name (max 20 characters), F Security Description, G Base Market Value (USD), H % of Total.",
                 "Includes two closed wind-down funds that the dashboard holds out of totals. Invented funds, managers and figures. Not for reporting."]:
        n.append([line])

    # neutral document properties (no personal or organisational metadata)
    p = wb.properties
    p.creator = 'demo generator'; p.lastModifiedBy = 'demo generator'; p.title = 'Synthetic sample custodian feed'
    p.created = FIXED_TIME; p.modified = FIXED_TIME
    wb.save(path)
    return sum(len(v) for v in rows.values()), total
