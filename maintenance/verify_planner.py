"""Release invariants for the Canadian finder and menu guide."""
from collections import Counter
from html import escape
from menu_data import CHECKED, MENUS, SERVICES, SETTINGS, price


def audit(site, data, editorial, errors):
    def check(value, message):
        if not value:
            errors.append(message)

    records = {x['id']: x for x in data}
    totals = Counter(x['status'] for x in data)
    check(len(records) == 633 and totals == {
        'confirmed': 429, 'limited': 22, 'chain_confirmation': 182
    }, 'Unexpected search classification or duplicate provider')
    check(set(MENUS) <= records.keys(), 'Menu points outside searchable providers')
    seen = set()
    for k, x in records.items():
        m = x['menu']
        check(x['status'] == editorial[k]['review_status'], 'Evidence changed '+k)
        check(x['networkOnly'] == (x['status'] == 'chain_confirmation'), 'Network label '+k)
        check(m['source'].startswith(('https://', 'http://')), 'Source missing '+k)
        check(m['date'] in ('2026-12-10', CHECKED), 'Missing date '+k)
        if x['networkOnly']:
            check(not m['offers'] and not any(m.get(t) for t in
                  ('book', 'setting', 'catOnly', 'handling')), 'Unsupported branch claim '+k)
        if m.get('catOnly'):
            check(m.get('setting') == 'salon', 'Invalid cat-only setting '+k)
        for o in m['offers']:
            check(o['service'] in SERVICES and (not o['setting'] or o['setting'] in SETTINGS),
                  'Unknown treatment or setting '+k)
            if o['setting'] in ('home', 'van'):
                check(x['mobile'] == 'Mobile', 'Unsupported travel filter '+k)
            check((o['amount'] is None) == (o['kind'] == 'unknown'), 'Price state '+k)
            if o['amount'] is not None:
                check(k in MENUS and o['amount'] > 0 and m['tax'] and m['date'] == CHECKED,
                      'Price without menu, date or tax note '+k)
        if k in MENUS:
            html = (site / x['url'][1:] / 'index.html').read_text()
            check(html.count('id="prices"') == 1 and escape(m['source']) in html,
                  'Missing static menu or source '+k)
            check(m['note'] not in seen, 'Repeated provider note '+k)
            seen.add(m['note'])
            check(not x['description'].endswith(' St.') and len(x['description'])>35, 'Truncated summary '+k)
            check(m['book'].startswith(('https://', 'tel:', 'sms:')) and
                  escape(m['book']) in html, 'Missing contact route '+k)
            for offer in m['offers']:
                check(escape(price(offer)) in html, 'Profile price mismatch '+k)
            if k == '177':
                check(x['latitude'] is None and x['longitude'] is None and 'GeoCoordinates' not in html
                      and x['postalCode']=='M1H 3H9', 'Former Nadia’s pin retained')
    def services(k, setting=None):
        return {o['service'] for o in records[k]['menu']['offers']
                if not setting or o['setting'] == setting}

    check(services('168') == {'nails'} and not services('486','van') and
          not services('486','home') and not services('491') & {'full','lion'}, 'Limited care mismatch')
    check('lion' not in services('152') | services('310') | services('174','home') and
          'nails' not in services('474') | services('23'), 'Bundled or unspecified service promoted')
    check(services('174','salon') == {'nails','lion'} and 'lion' in services('649','van'),
          'Service location conflict')
    check(records['440']['restricted'] and records['56']['restricted'] and records['104']['restricted'],
          'Closed intake presented as open')
    check([o['amount'] for o in records['234']['menu']['offers']] == [30,140,170,190,200,220]
          and records['234']['menu']['tax']=='HST extra', 'Juju package drift')
    for slug, count in [('edmonton-ab',23), ('toronto-on',67), ('winnipeg-mb',11)]:
        doc = (site / 'cities' / slug / 'index.html').read_text()
        check(doc.count('id="listing-')==count and doc.count('id="local-services"')==1
              and doc.count('id="finder"')==1 and 'See provider conditions' not in doc,
              'Broken city service navigation '+slug)
        if slug=='toronto-on':
            check(doc.count('id="district-')==6, 'Toronto district navigation changed')
    for route in ('index.html','guides/cat-grooming-prices/index.html'):
        doc = (site / route).read_text()
        check(all(doc.count('id="'+k+'"')==1 for k in ('finder','shortlist','checklist','pl-service',
              'pl-setting','pl-budget','pl-brief','pl-credit','pl-print')), 'Incomplete tools '+route)
    market = [x for x in data if any(o['amount'] for o in x['menu']['offers'])]
    offers = [o for x in data for o in x['menu']['offers']]
    return dict(classifications=totals, refreshed_profiles=len(MENUS),
                priced_providers=len(market), priced_by_city=Counter(x['city'] for x in market),
                price_types=Counter(o['kind'] for o in offers if o['amount'] is not None),
                service_providers=sum(bool(x['menu']['offers']) for x in data),
                services={t:sum(t in services(k) for k in records) for t in SERVICES},
                settings={t:sum(x['menu'].get('setting')==t or bool(services(k,t))
                                for k,x in records.items()) for t in SETTINGS},
                cat_only=sum(bool(x['menu'].get('catOnly')) for x in data),
                handling=sum(bool(x['menu'].get('handling')) for x in data))
