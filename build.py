"""Rebuild the demo: docs/index.html (the dashboard) and docs/sample_custodian_feed.xlsx.

    python build.py

Everything is generated from the invented inputs in build/. Requires openpyxl (see requirements.txt).
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'build'))

import build_dashboard      # noqa: E402
import make_sample_feed     # noqa: E402


def main():
    docs = os.path.join(ROOT, 'docs')
    os.makedirs(docs, exist_ok=True)
    html, latest = build_dashboard.build_page()
    with open(os.path.join(docs, 'index.html'), 'w', encoding='utf8', newline='\n') as f:
        f.write(html)
    print('docs/index.html  %.1f MB  latest total $%s' % (len(html.encode('utf8')) / 1e6, format(round(latest['total']), ',')))
    n, total = make_sample_feed.build_feed(os.path.join(docs, 'sample_custodian_feed.xlsx'))
    print('docs/sample_custodian_feed.xlsx  %d rows  feed total $%s' % (n, format(round(total), ',')))


if __name__ == '__main__':
    main()
