"""Synthetic $10.0B foundation portfolio.

Every holding, manager, amount and flow below is invented. Public tickers, index names and corporate bond
issuers are used only as labels. The portfolio is split between two fictional entities:
  FA = Foundation A    TB = Trust B
Mix on the latest date: cash ~3% | fixed income ~12% (Core, Core Plus, Short Duration) | public equity ~43% |
alternatives ~42% (buyout, venture, real estate, private credit, infrastructure, hedge funds).

build()      -> {view: {date_key: block}} for views 'combined', 'FA', 'TB' (the data object the page reads)
schedules()  -> fixed income income/maturity schedules for the Fixed Income tab
"""
import math
import random
import datetime as dt
from collections import defaultdict

from gen_dates import DATES as D, KEYS as DATES

R = random.Random(42)
T = len(D)
LAST = D[-1]
ENT = {'A': 'FA', 'B': 'TB'}
TARGET_TOTAL = 10_000_000_000.0          # the latest combined total is pinned to exactly this


def ymd(s):
    return dt.date(*map(int, s.split('-')))


# ------------------------------------------------------------------ market paths (index = 1.0 on the last date)
def walk(mu, sig, seed):
    r = random.Random(seed); x = [0.0]
    for _ in range(T - 1):
        x.append(x[-1] + r.gauss(mu, sig))
    return [math.exp(v - x[-1]) for v in x]


US = walk(0.0004, 0.0085, 1)
INTL = walk(0.0003, 0.0080, 2)
RATES = [0.0]
_r = random.Random(3)
for _ in range(T - 1):
    RATES.append(RATES[-1] + _r.gauss(-0.00002, 0.00045))     # change in yield level
RATES = [v - RATES[-1] for v in RATES]


def mix(base, beta, idio, seed):
    r = random.Random(seed); out = [0.0]
    for i in range(1, T):
        out.append(out[-1] + beta * math.log(base[i] / base[i - 1]) + r.gauss(0, idio))
    return [math.exp(v - out[-1]) for v in out]


# ------------------------------------------------------------------ public equity: (ticker, description, sub-class, $ latest, FA share, path)
EQ = [
    ('VOO', 'VANGUARD S&P 500 ETF', 'US Large Cap', 1.60e9, 0.77, mix(US, 1.0, 0.0003, 11)),
    ('VTI', 'VANGUARD TOTAL STOCK MARKET ETF', 'US Large Cap', 0.35e9, 0.80, mix(US, 1.02, 0.0005, 12)),
    ('QQQ', 'INVESCO QQQ TRUST SERIES 1', 'US Large Cap', 0.20e9, 0.75, mix(US, 1.25, 0.004, 13)),
    ('IVW', 'ISHARES S&P 500 GROWTH ETF', 'US Large Cap', 0.10e9, 1.00, mix(US, 1.15, 0.002, 14)),
    ('VVAL', 'VANGUARD MORNINGSTAR VALUE ETF', 'US Large Cap', 0.15e9, 0.70, mix(US, 0.85, 0.003, 15)),
    ('BRK', 'BERKSHIRE HATHAWAY INC', 'US Large Cap', 0.35e9, 1.00, mix(US, 0.7, 0.008, 16)),
    ('IJH', 'ISHARES CORE S&P MIDCAP ETF', 'US Mid Cap', 0.30e9, 0.78, mix(US, 1.08, 0.004, 17)),
    ('IJR', 'ISHARES CORE S&P SMALL-CAP ETF', 'US Small Cap', 0.20e9, 0.78, mix(US, 1.15, 0.006, 18)),
    ('IXUS', 'ISHARES CORE MSCI TOTAL INTL STK ETF', 'International Equity', 0.75e9, 0.80, mix(INTL, 1.0, 0.001, 19)),
    ('IEMG', 'ISHARES CORE MSCI EMERGING MARKETS ETF', 'International Equity', 0.30e9, 0.75, mix(INTL, 1.15, 0.004, 20)),
]
EQ = [(t, d_, sc, round(v * jr.uniform(0.97, 1.03), -3), s, p)
      for (t, d_, sc, v, s, p), jr in zip(EQ, [random.Random(50 + k) for k in range(len(EQ))])]
# growth / value split (% growth, % value, True = split from the fund's style-index holdings); approximate public figures
STYLE = {'VOO': (54.2, 45.8, True), 'IJH': (51.9, 48.1, True), 'IJR': (49.2, 50.8, True), 'VTI': (0, 0, False), 'QQQ': (100, 0, False),
         'IXUS': (0, 0, False), 'IEMG': (0, 0, False), 'VVAL': (0, 100, False), 'IVW': (100, 0, False), 'BRK': (0, 100, False)}
STYLE_NAME = {'QQQ': 'Growth', 'IVW': 'Growth', 'VVAL': 'Value', 'BRK': 'Value'}
# look-through: approximate public index weights of the largest constituents (share of ETF dollars)
LT = [('NVDA', .052), ('MSFT', .047), ('AAPL', .043), ('AMZN', .027), ('META', .020), ('AVGO', .017), ('GOOGL', .014),
      ('TSLA', .014), ('GOOG', .012), ('BRK.B', .010), ('JPM', .009), ('LLY', .008), ('TSM', .008), ('COST', .0075),
      ('NFLX', .0075), ('WMT', .0066), ('V', .006), ('XOM', .006), ('UNH', .0054)]
SEC_EX = [('Information Technology', 29.6), ('Financials', 14.2), ('Industrials', 10.9), ('Consumer Discretionary', 10.6),
          ('Health Care', 9.8), ('Communication Services', 7.9), ('Consumer Staples', 5.4), ('Energy', 3.6),
          ('Materials', 3.3), ('Real Estate', 2.3), ('Utilities', 2.2), ('Other', 0.2)]

# ------------------------------------------------------------------ fixed income: invented bond list on public issuers
IG_SEC = {'APPLE INC': 'Information Technology', 'MICROSOFT CORP': 'Information Technology', 'ORACLE CORP': 'Information Technology',
          'CISCO SYSTEMS INC': 'Information Technology', 'INTEL CORP': 'Information Technology', 'JPMORGAN CHASE & CO': 'Financials',
          'WELLS FARGO & COMPANY': 'Financials', 'GOLDMAN SACHS GROUP INC': 'Financials', 'CITIGROUP INC': 'Financials',
          'TRUIST FINANCIAL CORP': 'Financials', 'CATERPILLAR FINANCIAL SERVICES': 'Industrials', 'JOHN DEERE CAPITAL CORP': 'Industrials',
          'TOYOTA MOTOR CREDIT CORP': 'Consumer Discretionary', 'HOME DEPOT INC': 'Consumer Discretionary',
          'VERIZON COMMUNICATIONS INC': 'Communication Services', 'COMCAST CORP': 'Communication Services', 'UNITEDHEALTH GROUP INC': 'Health Care',
          'AMGEN INC': 'Health Care', 'MERCK & CO INC': 'Health Care', 'PFIZER INVESTMENT ENTERPRISES': 'Health Care', 'PEPSICO INC': 'Consumer Staples',
          'WALMART INC': 'Consumer Staples', 'DUKE ENERGY CORP': 'Utilities', 'SOUTHERN CO': 'Utilities', 'LOCKHEED MARTIN CORP': 'Industrials',
          'UNION PACIFIC CORP': 'Industrials', 'CHEVRON USA INC': 'Energy', 'CONOCOPHILLIPS CO': 'Energy'}
IG = list(IG_SEC)
HY = ['FORD MOTOR CREDIT CO LLC', 'UNITED RENTALS NORTH AMERICA', 'HILTON DOMESTIC OPERATING CO', 'IRON MOUNTAIN INC',
      'ROYAL CARIBBEAN CRUISES LTD', 'SBA COMMUNICATIONS CORP', 'ALBERTSONS COS LLC', 'CHENIERE ENERGY PARTNERS',
      'SERVICE CORP INTERNATIONAL', 'BALL CORP', 'CENTENE CORP', 'T-MOBILE USA INC']
EM = ['UNITED MEXICAN STATES', 'REPUBLIC OF CHILE', 'REPUBLIC OF PERU', 'REPUBLIC OF INDONESIA', 'REPUBLIC OF PANAMA']

# the three bond sleeves: two run by a fictional manager (Larkfield) and a short duration ladder
CORE, PLUS, SHORT = 'Larkfield — Core', 'Larkfield — Core Plus', 'Short Duration (Tsy & IG)'
SMA_SLEEVES = (CORE, PLUS)
ACCT = {CORE: 'LARKFIELD CORE', PLUS: 'LARKFIELD CORE PLUS', SHORT: 'SHORT DURATION'}


def desc_bond(iss, cpn, mat, issued, floater=False):
    c = 'VAR RT' if floater else f'{cpn:.3f}%'
    return f'{iss} {c} {mat:%m/%d/%Y} DD {issued:%m/%d/%y}'


BONDS = []


def add_bonds(sleeve, share, n, total, builder):
    w = [R.uniform(0.5, 1.5) for _ in range(n)]; s = sum(w)
    for i in range(n):
        iss, sec, cpn, mat, fl = builder(i)
        issued = mat.replace(year=mat.year - R.choice([5, 7, 10]))
        BONDS.append(dict(sleeve=sleeve, acct=ACCT[sleeve], share=share, issuer=iss, sector=sec, cpn=cpn, mat=mat, floater=fl,
                          desc=desc_bond(iss, cpn, mat, issued, fl), par=round(total * w[i] / s * R.uniform(0.97, 1.03), -3)))


def rmat(y0, y1):
    return dt.date(R.randint(y0, y1), R.randint(1, 12), 15)


def core_b(i):
    k = i % 10
    if k < 3: return ('U S TREASURY NOTE', 'Government', R.choice([3.875, 4.0, 4.125, 4.25, 4.375, 4.5]), rmat(2029, 2041), False)
    if k < 6:
        ag = R.choice(['FNMA POOL #', 'FHLMC POOL #SD', 'GNMA II POOL #MA'])
        return (ag + str(R.randint(1000, 9999)), 'Securitized', R.choice([4.5, 5.0, 5.5, 6.0]), dt.date(R.randint(2052, 2055), R.randint(1, 12), 1), False)
    if k < 9: iss = R.choice(IG); return (iss, IG_SEC[iss], round(R.uniform(3.6, 5.6), 3), rmat(2028, 2037), False)
    return ('CEDARLINE AUTO RECEIVABLES 2025-' + str(R.randint(1, 3)) + ' A3', 'Securitized', round(R.uniform(4.3, 5.2), 3), rmat(2029, 2031), False)


def plus_b(i):
    k = i % 10
    if k < 3: iss = R.choice(IG); return (iss, IG_SEC[iss], round(R.uniform(4.0, 5.9), 3), rmat(2027, 2036), False)
    if k < 6: iss = R.choice(HY); return (iss + ' 144A', 'High Yield', round(R.uniform(5.5, 7.6), 3), rmat(2028, 2033), False)
    if k < 8: iss = R.choice(EM); return (iss, 'Emerging Markets', round(R.uniform(4.2, 6.4), 3), rmat(2031, 2040), False)
    if k < 9: return ('HARBORLINE CLO 2025-' + str(R.randint(1, 4)) + ' A1', 'Securitized', 0.0, rmat(2036, 2038), True)
    return ('U S TREASURY NOTE', 'Government', R.choice([4.0, 4.25, 4.625]), rmat(2030, 2034), False)


def short_b(i):
    k = i % 8
    if k < 3: return ('U S TREASURY NOTE', 'Government', R.choice([3.75, 4.0, 4.25, 4.5, 4.625]), rmat(2027, 2029), False)
    if k == 3: return ('U S TREASURY INFL IX N/B', 'Government', R.choice([0.125, 0.375, 1.25, 1.625]), rmat(2027, 2030), False)
    if k == 7:
        iss = R.choice(['JPMORGAN CHASE & CO', 'WELLS FARGO & COMPANY', 'CITIGROUP INC', 'TRUIST FINANCIAL CORP'])
        return (iss + ' VAR RT', 'Financials', 0.0, rmat(2027, 2029), True)
    iss = R.choice(IG); return (iss, IG_SEC[iss], round(R.uniform(3.5, 5.3), 3), rmat(2027, 2030), False)


add_bonds(CORE, 0.72, 72, 560e6, core_b)
add_bonds(PLUS, 0.85, 54, 380e6, plus_b)
add_bonds(SHORT, 0.75, 40, 260e6, short_b)
# one larger Treasury maturing in May 2028 inside Core (the maturities chart highlights that month)
BONDS.append(dict(sleeve=CORE, acct=ACCT[CORE], share=0.72, issuer='U S TREASURY NOTE', sector='Government', cpn=3.5,
                  mat=dt.date(2028, 5, 31), floater=False, desc='U S TREASURY NOTE 3.500% 05/31/2028 DD 05/31/23', par=24e6))


def is_sma(b):
    return b['sleeve'] in SMA_SLEEVES


def ytm_years(b, day):
    return max((b['mat'] - day).days / 365.25, 0.0)


def mod_dur(b, day):
    """Modified duration at a flat yield; floaters 0.15, mortgage pools 5.6, auto ABS capped at 1.9."""
    if b['floater']: return 0.15
    if 'POOL' in b['issuer']: return 5.6 if b['mat'] > day else 0.0
    if 'RECEIVABLES' in b['issuer']: return min(1.9, ytm_years(b, day))
    t = ytm_years(b, day); y = 0.045 if b['sector'] in ('Government', 'Securitized') else 0.052
    if b['sector'] == 'Securitized': t = min(t, 7.5)
    if t <= 0: return 0.0
    c = b['cpn'] / 100; n = max(int(round(t * 2)), 1); pv = tw = 0.0
    for k in range(1, n + 1):
        cf = c / 2 + (1 if k == n else 0); disc = (1 + y / 2) ** (-k); pv += cf * disc; tw += (k / 2) * cf * disc
    return tw / pv / (1 + y / 2)


def bond_value(b, i):
    if b['mat'] <= D[i]: return 0.0
    return b['par'] * math.exp(-mod_dur(b, LAST) * (RATES[i] - RATES[-1])) * (1 + 0.00002 * (i - (T - 1)))


# ------------------------------------------------------------------ alternatives
# (description, sub-class, manager, strategy, vehicle, NAV latest, committed, called, FA share, % ownership, dated flows)
# A positive flow is a capital call, a negative one a distribution. Flows after a date are not yet in that date's NAV.
PE, VC, RE, PC, INF, HF = ('Private Equity — Buyout', 'Private Equity — Venture Capital', 'Private Equity — Real Estate',
                           'Private Credit', 'Infrastructure', 'Hedge Funds')
ALTS = [
    ('ASHFORD CAPITAL PARTNERS VII LP', PE, 'Ashford Capital', 'Buyout - Large Cap', 'Fund', 240e6, 250e6, 228e6, 0.80, 0.9, [('2026-09-22', -45e6)]),
    ('ASHFORD CAPITAL PARTNERS VIII LP', PE, 'Ashford Capital', 'Buyout - Large Cap', 'Fund', 120e6, 300e6, 112e6, 0.80, 1.1, [('2026-06-12', 30e6), ('2026-10-05', 25e6)]),
    ('BLUE HERON EQUITY FUND V LP', PE, 'Blue Heron Partners', 'Buyout - Mid Market', 'Fund', 180e6, 200e6, 176e6, 0.75, 4.2, [('2026-07-21', -18e6)]),
    ('BLUE HERON EQUITY FUND VI LP', PE, 'Blue Heron Partners', 'Buyout - Mid Market', 'Fund', 95e6, 250e6, 92e6, 0.75, 3.8, [('2026-08-18', 25e6)]),
    ('TALLGRASS GROWTH PARTNERS III LP', PE, 'Tallgrass Growth', 'Growth Equity', 'Fund', 150e6, 175e6, 152e6, 1.00, 6.5, []),
    ('CROSSWIND SECONDARIES FUND IV LP', PE, 'Crosswind Partners', 'Secondaries', 'Fund', 135e6, 200e6, 141e6, 0.70, 2.4, [('2026-10-28', 15e6)]),
    ('SUMMIT LANE LOWER MID MARKET FOF II LP', PE, 'Summit Lane', 'Buyout - FoF Lower Mid Mkt', 'Fund', 55e6, 150e6, 61e6, 0.80, 9.0, []),
    ('ASHFORD HEALTHCARE CO-INVEST LLC', PE, 'Ashford Capital', 'Buyout - Coinvestment', 'Coinvestment', 70e6, 60e6, 60e6, 1.00, None, []),
    ('BLUE HERON INDUSTRIAL CO-INVEST LP', PE, 'Blue Heron Partners', 'Buyout - Coinvestment', 'Coinvestment', 55e6, 50e6, 50e6, 0.60, None, []),
    ('FOXGLOVE VENTURES FUND V LP', VC, 'Foxglove Ventures', 'Early Stage Venture', 'Fund', 85e6, 125e6, 92e6, 0.70, 3.5, [('2026-07-14', 12e6)]),
    ('FOXGLOVE VENTURES GROWTH FUND II LP', VC, 'Foxglove Ventures', 'Late Stage VC', 'Fund', 44e6, 100e6, 41e6, 0.70, 1.8, [('2026-09-24', 10e6)]),
    ('LANTERN VENTURES FUND IX LP', VC, 'Lantern Ventures', 'Early Stage Venture', 'Fund', 110e6, 120e6, 104e6, 0.85, 4.9, []),
    ('LANTERN VENTURES OPPORTUNITY FUND II LP', VC, 'Lantern Ventures', 'Venture - Opportunity', 'Fund', 38e6, 50e6, 40e6, 0.85, 3.0, [('2026-09-09', 10e6)]),
    ('COPPERLEAF GROWTH FUND IV LP', VC, 'Copperleaf Partners', 'Growth Venture', 'Fund', 95e6, 100e6, 91e6, 0.75, 2.7, []),
    ('COPPERLEAF HEALTH CO-INVEST LLC', VC, 'Copperleaf Partners', 'Venture Co-invest', 'Coinvestment', 27e6, 25e6, 25e6, 0.60, None, []),
    ('GRANITE PEAK REAL ESTATE FUND III LP', RE, 'Granite Peak', 'Real Estate - Value Add', 'Fund', 150e6, 175e6, 158e6, 0.75, 5.6, [('2026-07-28', -20e6)]),
    ('GRANITE PEAK REAL ESTATE FUND IV LP', RE, 'Granite Peak', 'Real Estate - Value Add', 'Fund', 90e6, 150e6, 86e6, 0.75, 4.4, [('2026-08-11', 15e6)]),
    ('HARBOR SQUARE CORE PROPERTY FUND LP', RE, 'Harbor Square', 'Real Estate - Core', 'Fund', 180e6, 180e6, 180e6, 0.80, 1.2, []),
    ('GRANITE PEAK LOGISTICS CO-INVEST LP', RE, 'Granite Peak', 'Real Estate - Coinvestment', 'Coinvestment', 48e6, 45e6, 45e6, 0.75, None, []),
    ('HARBOR SQUARE MEDICAL OFFICE LLC', RE, 'Harbor Square', 'Real Estate - Direct', 'Direct Holding', 64e6, 60e6, 60e6, 0.50, None, []),
    ('IRONBARK DIRECT LENDING FUND III LP', PC, 'Ironbark Capital', 'Private Credit - Direct Lending', 'Fund', 220e6, 250e6, 231e6, 0.75, 3.3, [('2026-07-15', -12e6), ('2026-10-14', -12e6)]),
    ('IRONBARK DIRECT LENDING FUND IV LP', PC, 'Ironbark Capital', 'Private Credit - Direct Lending', 'Fund', 140e6, 300e6, 138e6, 0.75, 2.8, [('2026-07-10', 40e6), ('2026-10-20', 30e6)]),
    ('WESTLAKE SPECIALTY CREDIT FUND II LP', PC, 'Westlake Credit', 'Private Credit - Specialty Finance', 'Fund', 160e6, 175e6, 162e6, 0.80, 5.1, []),
    ('CEDAR POINT OPPORTUNISTIC CREDIT FUND LP', PC, 'Cedar Point', 'Private Credit - Opportunistic', 'Fund', 120e6, 150e6, 118e6, 0.70, 4.0, [('2026-09-30', 20e6)]),
    ('GRANITE PEAK REAL ESTATE DEBT FUND LP', PC, 'Granite Peak', 'Private Credit - RE Debt', 'Fund', 60e6, 75e6, 61e6, 0.75, 7.5, []),
    ('KEYSTONE INFRASTRUCTURE PARTNERS V LP', INF, 'Keystone Infrastructure', 'Infrastructure - Core Plus', 'Fund', 210e6, 225e6, 205e6, 0.80, 2.2, [('2026-08-28', -9e6)]),
    ('KEYSTONE INFRASTRUCTURE PARTNERS VI LP', INF, 'Keystone Infrastructure', 'Infrastructure - Core Plus', 'Fund', 80e6, 200e6, 76e6, 0.80, 1.9, [('2026-09-15', 20e6)]),
    ('TIDEWATER ENERGY TRANSITION FUND II LP', INF, 'Tidewater Partners', 'Infrastructure - Energy Transition', 'Fund', 130e6, 150e6, 126e6, 0.70, 3.6, []),
    ('BRIGHTWIRE DIGITAL INFRASTRUCTURE FUND LP', INF, 'Brightwire', 'Infrastructure - Digital', 'Fund', 130e6, 150e6, 124e6, 0.75, 4.7, [('2026-10-09', 12e6)]),
    ('ASPENWOOD MULTI-STRATEGY FUND LTD', HF, 'Aspenwood', 'Hedge Fund - Multi-Strategy', 'Fund', 220e6, 200e6, 200e6, 0.75, 0.6, []),
    ('FERNHILL GLOBAL MACRO FUND LP', HF, 'Fernhill', 'Hedge Fund - Global Macro', 'Fund', 150e6, 140e6, 140e6, 0.80, 0.9, []),
    ('STONEBRIDGE EQUITY LONG/SHORT FUND LP', HF, 'Stonebridge', 'Hedge Fund - Equity Long/Short', 'Fund', 170e6, 150e6, 150e6, 0.80, 1.4, []),
    ('BRACKEN POINT CREDIT OPPORTUNITIES FUND LP', HF, 'Bracken Point', 'Hedge Fund - Credit', 'Fund', 120e6, 115e6, 115e6, 0.70, 1.1, []),
    ('LINDENFIELD RELATIVE VALUE FUND LP', HF, 'Lindenfield', 'Hedge Fund - Relative Value', 'Fund', 110e6, 100e6, 100e6, 0.75, 0.8, []),
    ('TRELLIS EVENT DRIVEN FUND LP', HF, 'Trellis', 'Hedge Fund - Event Driven', 'Fund', 80e6, 75e6, 75e6, 1.00, 1.0, []),
]
_J = random.Random(99)
ALTS = [a[:5] + (round(a[5] * _J.uniform(0.96, 1.04), -3),) + a[6:] for a in ALTS]
# two closed funds in wind-down: still reported by the custodian, held out of totals (description, entity, carried value)
CLOSED = [('CEDAR POINT CREDIT FUND I LP', 'FA', 3.2e6), ('TALLGRASS GROWTH PARTNERS I LP', 'FA', 0.9e6)]


def alt_path(a, seed):
    """Daily NAV: flat between marks (monthly for hedge funds, quarterly otherwise), stepped by dated flows."""
    desc, sc, mgr, strat, veh, nav, com, cal, share, own, flows = a
    r = random.Random(seed)
    if sc == HF:
        marks = [d for k, d in enumerate(D) if k and d.month != D[k - 1].month and d.day >= 1]
    else:
        marks = [dt.date(2026, 8, 14), dt.date(2026, 11, 13)]
    lv = []; level = 1.0
    for i, d in enumerate(D):
        if i and any(D[i - 1] < m <= d for m in marks):
            level *= math.exp(r.gauss(0.012 if sc != HF else 0.006, 0.025 if sc != HF else 0.012))
        lv.append(level)
    lv = [x / lv[-1] for x in lv]
    fl = sorted((ymd(s), v) for s, v in flows)
    vals = []
    for i, d in enumerate(D):
        base = nav - sum(v for fd, v in fl if fd > d)
        vals.append(max(base, 0.0) * lv[i])
    return vals


ALT_VALS = {a[0]: alt_path(a, 100 + k) for k, a in enumerate(ALTS)}
ALL_FLOWS = [(ymd(s), v) for a in ALTS for s, v in a[10]]

# ------------------------------------------------------------------ cash
MMF = 'GOVERNMENT MONEY MARKET FUND INSTITUTIONAL CLASS VAR RATE'


def bills_for(day):
    """Six Treasury bills maturing over the next six months (invented sizes)."""
    out = []
    first = dt.date(day.year, day.month, 1) + dt.timedelta(days=40)
    for k in range(6):
        m = (first.month - 1 + k) % 12 + 1; y = first.year + (first.month - 1 + k) // 12
        mat = dt.date(y, m, 10)
        out.append((f'U S TREASURY BILL 0.000% {mat:%m/%d/%Y} DD {mat - dt.timedelta(days=182):%m/%d/%y}', 21.5e6 * (1 - 0.0035 * (k + 1)), 0.75 if k % 2 else 1.0))
    return out


MMF_BASE = 0.0      # set below so the latest total lands exactly on TARGET_TOTAL


def mmf_total(i):
    pending = sum(v for fd, v in ALL_FLOWS if fd > D[i])          # calls not yet paid sit in the money fund
    return MMF_BASE + pending + 4e6 * math.sin(i / 9.0)


SWEEP = (('LARKFIELD CORE', 9.5e6), ('LARKFIELD CORE PLUS', 6.0e6), ('SHORT DURATION', 4.0e6), ('ETFS', 2.2e6))


def _share(s, e):
    return s if e == 'A' else 1 - s


def positions(i, ents):
    """Every position on date i for the given entities: (asset class, sub-class, description, value, extra)."""
    day = D[i]; rows = []
    for e in ents:
        rows.append(('Cash & Cash Equivalents', 'Money Market Funds', MMF, mmf_total(i) * _share(0.75, e), {'src': 'US TREASURIES'}))
        for dsc, v, s in bills_for(day):
            vv = v * _share(s, e)
            if vv > 1: rows.append(('Cash & Cash Equivalents', 'US Treasury Bills', dsc, vv, {'src': 'US TREASURIES'}))
        for acct, v in SWEEP:
            rows.append(('Cash & Cash Equivalents', 'Cash', 'CASH', v * _share(0.7, e) * (1 + 0.15 * math.sin(i / 5 + len(acct))), {'src': acct}))
        rows.append(('Cash & Cash Equivalents', 'Cash', 'CASH', 3.1e6 * _share(0.7, e), {'src': ENT[e] + ' OPERATING CASH'}))
    return rows


# ------------------------------------------------------------------ one data block (one view, one date)
def block(i, view):
    day = D[i]
    ents = ['A', 'B'] if view == 'combined' else (['A'] if view == 'FA' else ['B'])
    rows = positions(i, ents)
    fi_rows = []
    for b in BONDS:
        v = bond_value(b, i)
        if v <= 0: continue
        for e in ents:
            vv = v * _share(b['share'], e)
            if vv > 1: fi_rows.append((b, e, vv))
    sleeve_agg = defaultdict(float)
    for b, e, vv in fi_rows:
        if is_sma(b): sleeve_agg[(b['sleeve'], e, b['acct'])] += vv
        else: rows.append(('Fixed Income', b['sleeve'], b['desc'], vv, {'bond': b, 'e': e}))
    for (sl, e, acct), v in sleeve_agg.items():
        rows.append(('Fixed Income', sl, f'{ENT[e]} {acct}', v, {}))
    for tk, dsc, sc, v, s, path in EQ:
        for e in ents:
            vv = v * path[i] * _share(s, e)
            if vv > 1: rows.append(('Equity', sc, dsc, vv, {'tk': tk}))
    for a in ALTS:
        v = ALT_VALS[a[0]][i]
        for e in ents:
            vv = v * _share(a[8], e)
            if vv > 1: rows.append(('Alternatives', a[1], a[0], vv, {'alt': a}))

    CL = ['Cash & Cash Equivalents', 'Fixed Income', 'Equity', 'Alternatives']
    r2 = lambda x: round(x, 2)
    ct = {c: r2(sum(r[3] for r in rows if r[0] == c)) for c in CL}
    total = r2(sum(ct.values()))
    sub = {}
    for c in CL:
        m = defaultdict(float)
        for r in rows:
            if r[0] == c: m[r[1]] += r[3]
        sub[c] = [{'sc': k, 'value': r2(v)} for k, v in sorted(m.items(), key=lambda x: -x[1])]
    top = sorted(rows, key=lambda r: -r[3])[:15]
    B = {'as_of': f'{day:%B} {day.day}, {day.year}', 'iso': day.isoformat(), 'total': total, 'n_positions': len(rows),
         'class_totals': ct, 'subclass_data': sub,
         'top_holdings': [{'ac': r[0], 'sc': r[1], 'desc': r[2], 'mv': r2(r[3])} for r in top]}
    # cash
    cr = [r for r in rows if r[0] == 'Cash & Cash Equivalents']
    B['cash_total'] = ct['Cash & Cash Equivalents']
    B['cash_subclass'] = {x['sc']: x['value'] for x in sub['Cash & Cash Equivalents']}
    B['cash_positions'] = [{'sc': r[1], 'src': r[4]['src'], 'desc': r[2], 'mv': r2(r[3])} for r in sorted(cr, key=lambda r: -r[3])]
    # fixed income
    B['fi_total'] = ct['Fixed Income']; B['fi_sleeves'] = {x['sc']: x['value'] for x in sub['Fixed Income']}
    sma = [(b, vv) for b, e, vv in fi_rows if is_sma(b)]
    ladder = [(b, vv) for b, e, vv in fi_rows if not is_sma(b)]

    def stats(lst):
        mv = sum(v for _, v in lst) or 1
        fx = [(b, v) for b, v in lst if not b['floater']]; fxm = sum(v for _, v in fx) or 1
        return {'mv': r2(sum(v for _, v in lst)), 'n': len(lst), 'issuers': len({b['issuer'].replace(' VAR RT', '').replace(' 144A', '') for b, _ in lst}),
                'coupon': round(sum(b['cpn'] * v for b, v in fx) / fxm, 3), 'mat': round(sum(ytm_years(b, day) * v for b, v in lst) / mv, 2),
                'dur': round(sum(mod_dur(b, day) * v for b, v in lst) / mv, 2), 'floater_pct': round(sum(v for b, v in lst if b['floater']) / mv, 4)}
    sd, sl_ = stats(sma), stats(ladder)
    B['larkfield_total'] = r2(sum(v for _, v in sma)); B['corp_total'] = r2(sum(v for _, v in ladder))
    B['n_larkfield'] = len(sma); B['n_corp'] = len(ladder); B['n_issuers'] = sl_['issuers']
    B['wavg_coupon'] = sl_['coupon']; B['wavg_mat'] = sl_['mat']; B['wavg_dur'] = sl_['dur']; B['floater_pct'] = sl_['floater_pct']
    B['larkfield_dur'] = sd['dur']; B['corp_dur'] = sl_['dur']
    bk = [0.0] * 5
    for b, v in ladder:
        y = ytm_years(b, day); bk[0 if y < 1 else 1 if y < 3 else 2 if y < 5 else 3 if y < 7 else 4] += v
    B['mat_data'] = [r2(x) for x in bk]
    secm = defaultdict(float); issm = defaultdict(lambda: [0.0, ''])
    for b, v in ladder:
        secm[b['sector']] += v; issm[b['issuer']][0] += v; issm[b['issuer']][1] = b['sector']
    B['fi_sec'] = [{'label': k, 'value': r2(v)} for k, v in sorted(secm.items(), key=lambda x: -x[1])]
    B['top_issuers'] = [{'issuer': k, 'sector': s, 'value': r2(v)} for k, (v, s) in sorted(issm.items(), key=lambda x: -x[1][0])[:10]]
    yrs = list(range(2027, 2037)); lad_s = [0.0] * 10; lad_c = [0.0] * 10
    for b, v in sma: lad_s[yrs.index(min(max(b['mat'].year, 2027), 2036))] += v
    for b, v in ladder: lad_c[yrs.index(min(max(b['mat'].year, 2027), 2036))] += v
    iss2 = defaultdict(lambda: [0.0, 0.0])
    for b, v in sma: iss2[b['issuer'].replace(' 144A', '')][0] += v
    for b, v in ladder: iss2[b['issuer'].replace(' VAR RT', '')][1] += v
    persl = {'Larkfield Core': stats([(b, v) for b, v in sma if b['sleeve'] == CORE]),
             'Larkfield Core Plus': stats([(b, v) for b, v in sma if b['sleeve'] == PLUS]),
             'Short Duration': sl_}
    allb = sma + ladder
    B['fi_live'] = {'asof': day.isoformat(), 'sleeves': persl, 'method': 'MV as par; par-priced modified duration; floaters 0.15',
                    'larkfield': sd, 'corp': sl_, 'all': stats(allb),
                    'ladder': {'years': yrs, 'larkfield': [int(x) for x in lad_s], 'corp': [int(x) for x in lad_c]},
                    'issuers': [{'issuer': k, 'larkfield': int(a), 'corp': int(c)} for k, (a, c) in sorted(iss2.items(), key=lambda x: -(x[1][0] + x[1][1]))[:15]],
                    'mat_12m': int(sum(v for b, v in allb if 0 < (b['mat'] - day).days <= 365)),
                    'mat_3m': int(sum(v for b, v in allb if 0 < (b['mat'] - day).days <= 92))}
    # equity
    tkv = defaultdict(float)
    for r in rows:
        if r[0] == 'Equity': tkv[r[4]['tk']] += r[3]
    eqt = ct['Equity']; brk = tkv.get('BRK', 0.0); etf = eqt - brk
    B['eq_total'] = eqt; B['eq_total_ex'] = r2(etf); B['brk_mv'] = r2(brk)
    for tk in ('VOO', 'VTI', 'QQQ', 'IJH', 'IJR', 'IEMG', 'IXUS', 'IVW', 'VVAL'):
        B[tk.lower() + '_mv'] = r2(tkv.get(tk, 0.0))
    B['etf_mv'] = r2(etf); B['n_eq_pos'] = len(tkv)
    meta = {t[0]: t for t in EQ}
    hold = sorted(tkv.items(), key=lambda x: -x[1])
    B['eq_holdings'] = [{'sc': meta[t][2], 'desc': meta[t][1], 'ticker': t, 'mv': r2(v), 'is_brk': t == 'BRK'} for t, v in hold]
    B['eq_holdings_chart_full'] = {'labels': [t for t, _ in hold], 'data': [r2(v) for _, v in hold]}
    B['eq_holdings_chart_ex'] = {'labels': [t for t, _ in hold if t != 'BRK'], 'data': [r2(v) for t, v in hold if t != 'BRK']}
    lt_base = sum(v for t, v in tkv.items() if t not in ('BRK', 'IXUS', 'IEMG'))
    ts = [{'ticker': 'BRK', 'val': r2(brk + 0.016 * tkv.get('VOO', 0)), 'val_ex': 0.0, 'is_brk': True}]
    ts += [{'ticker': t, 'val': r2(w * lt_base), 'val_ex': r2(w * lt_base * 0.985), 'is_brk': False} for t, w in LT]
    B['top_stocks'] = [dict(x, rank=k + 1) for k, x in enumerate(ts)]
    B['sec_ex'] = [{'label': k, 'value': v} for k, v in SEC_EX]
    full = {k: v * etf / 100 for k, v in SEC_EX}; full['Financials'] += brk
    B['sec_full'] = [{'label': k, 'value': v / (eqt or 1) * 100} for k, v in sorted(full.items(), key=lambda x: -x[1])]
    sdl = []; g = va_t = bl = 0.0
    for t, v in hold:
        gp, vp, lk = STYLE[t]
        if lk:
            gr, va, b_ = v * gp / 100, v * vp / 100, 0.0; st = 'Blend'
        else:
            st = STYLE_NAME.get(t, 'Blend'); gr = v if st == 'Growth' else 0.0; va = v if st == 'Value' else 0.0; b_ = v if st == 'Blend' else 0.0
        sdl.append({'ticker': t, 'desc': meta[t][1], 'style': st, 'mv': r2(v), 'is_brk': t == 'BRK', 'growth': r2(gr), 'value': r2(va), 'blend': r2(b_),
                    'g_pct': gp if lk else (100.0 if st == 'Growth' else 0.0), 'v_pct': vp if lk else (100.0 if st == 'Value' else 0.0), 'lookthrough': lk})
        g += gr; va_t += va; bl += b_
    B['style_detail'] = sdl
    B['style_full'] = [r2(g), r2(va_t), r2(bl)]; B['style_ex'] = [r2(g), r2(va_t - brk), r2(bl)]
    # alternatives
    ar = [r for r in rows if r[0] == 'Alternatives']
    B['alt_total'] = ct['Alternatives']
    vt = defaultdict(float); mg = defaultdict(lambda: [0.0, set()]); stt = defaultdict(float); bkt = defaultdict(float)
    BL = {PE: 'Private Equity (Buyout)', VC: 'Venture Capital', RE: 'Real Estate', PC: 'Private Credit', INF: 'Infrastructure', HF: 'Hedge Funds'}
    for r in ar:
        a = r[4]['alt']; vt[a[4]] += r[3]; mg[a[2]][0] += r[3]; mg[a[2]][1].add(a[0]); stt[a[3]] += r[3]; bkt[BL[a[1]]] += r[3]
    B['fund_total'] = r2(vt['Fund']); B['coinv_total'] = r2(vt['Coinvestment']); B['direct_total'] = r2(vt['Direct Holding'])
    B['n_funds'] = len({r[2] for r in ar if r[4]['alt'][4] == 'Fund'}); B['n_coinvs'] = len({r[2] for r in ar if r[4]['alt'][4] != 'Fund'})
    B['bucket_d'] = [{'label': k, 'value': r2(v)} for k, v in sorted(bkt.items(), key=lambda x: -x[1])]
    B['altsub_d'] = [{'label': x['sc'], 'value': x['value']} for x in sub['Alternatives']]
    B['veh_d'] = [{'label': k, 'value': r2(v)} for k, v in sorted(vt.items(), key=lambda x: -x[1])]
    B['mgr_d'] = [{'mgr': k, 'mv': r2(v[0]), 'n': len(v[1])} for k, v in sorted(mg.items(), key=lambda x: -x[1][0])]
    B['strat_d'] = [{'label': k, 'value': r2(v)} for k, v in sorted(stt.items(), key=lambda x: -x[1])]
    ap = {}
    for r in ar:
        a = r[4]['alt']
        x = ap.setdefault(r[2], {'sc': r[1], 'manager': a[2], 'strategy': a[3], 'vehicle': a[4], 'desc': r[2], 'mv': 0.0})
        x['mv'] += r[3]
    B['alt_positions'] = [dict(x, mv=r2(x['mv'])) for x in sorted(ap.values(), key=lambda x: -x['mv'])]
    B['closed_positions'] = [{'desc': d_, 'fnd': f_, 'mv': (mv if day >= dt.date(2026, 7, 15) else mv * 1.8)}
                             for d_, f_, mv in CLOSED if view in ('combined', f_)]
    return B


# pin the latest combined total to TARGET_TOTAL by sizing the money market fund
MMF_BASE = TARGET_TOTAL - block(T - 1, 'combined')['total'] + MMF_BASE


def build():
    return {v: {k: block(i, v) for i, k in enumerate(DATES)} for v in ('combined', 'FA', 'TB')}


# ------------------------------------------------------------------ fixed income schedules for the Fixed Income tab
MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def schedules():
    def coupon_months(b):
        m = b['mat'].month; return {m, (m + 6 - 1) % 12 + 1}

    def month_list(y, m, n):
        out = []
        for _ in range(n):
            out.append((y, m)); m += 1
            if m > 12: y += 1; m = 1
        return out

    def inc_mat(bonds, months, share_fn):
        inc, mat = [], []
        for (y, m) in months:
            inc.append(int(sum(b['par'] * share_fn(b) * b['cpn'] / 200 for b in bonds
                               if not b['floater'] and m in coupon_months(b) and dt.date(y, m, 28) <= b['mat'] + dt.timedelta(days=31))
                           + sum(b['par'] * share_fn(b) * 0.055 / 12 for b in bonds if b['floater'] and dt.date(y, m, 1) <= b['mat'])))
            mat.append(int(sum(b['par'] * share_fn(b) for b in bonds if (b['mat'].year, b['mat'].month) == (y, m))))
        return inc, mat
    sma = [b for b in BONDS if is_sma(b)]; ladder = [b for b in BONDS if not is_sma(b)]
    months = month_list(2026, 11, 24)
    INCMAT = {'labels': [f"{MN[m - 1]} '{str(y)[2:]}" for y, m in months], 'asof': 'Nov 24, 2026', 'dbasis': 'Nov 24, 2026'}
    for v, fn in (('combined', lambda b: 1.0), ('FA', lambda b: b['share']), ('TB', lambda b: 1 - b['share'])):
        di, dm = inc_mat(sma, months, fn); ci, cm = inc_mat(ladder, months, fn)
        INCMAT[v] = {'d_i': di, 'd_m': dm, 'c_i': ci, 'c_m': cm}
    INC, MAT = inc_mat(sma, month_list(2026, 7, 13), lambda b: 1.0)
    rows = []; mat = {}
    for b in sorted(sma, key=lambda b: b['mat']):
        if dt.date(2026, 7, 1) <= b['mat'] <= dt.date(2028, 12, 31):
            k = f"{b['mat'].year}-{b['mat'].month}"; mat[k] = mat.get(k, 0) + int(b['par'])
            nm = b['issuer'].title().replace(' Inc', '').replace(' Corp', '').replace(' 144A', '').replace('U S Treasury Note', 'U.S. Treasury')
            row = [f"{MN[b['mat'].month - 1]} {b['mat'].day} '{str(b['mat'].year)[2:]}", f"{nm} {b['cpn']:g}%" + (' (matured)' if b['mat'] < LAST else ''), int(b['par'])]
            if 'TREASURY' in b['issuer']: row.append(1)
            rows.append(row)
    return {'INCMAT': INCMAT, 'INC': INC, 'MAT': MAT, 'SMA_MAT': {'start': [2026, 7], 'mat': mat, 'rows': rows}}


if __name__ == '__main__':
    c = block(T - 1, 'combined')
    print('dates', T, DATES[0], DATES[-1])
    print('total', c['total'], {k: round(v / c['total'] * 100, 1) for k, v in c['class_totals'].items()})
    print('alts', c['bucket_d'])
