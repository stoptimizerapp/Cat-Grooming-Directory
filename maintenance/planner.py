"""Generate the visitor tools inside existing pages only."""
import json
import re
from html import escape as h
from pathlib import Path
from menu_data import MENUS, SERVICES, SETTINGS, price, finder_record

ROOT=Path(__file__).parent
GUIDE='/guides/cat-grooming-prices/'
CITY_COPY={
 'edmonton-ab':('Cat Grooming in Edmonton | Prices, Baths & Lion Cuts',
 'Compare Edmonton cat salons, nail trims and lion cuts with or without bathing. Check posted prices, vaccination records and appointment requirements.',
 'Cat grooming in Edmonton',
 'For a lion cut, check whether the price includes bathing. Pretty Kitty lists both versions. Catty Canines uses a separate cat bay and asks clients to return within 16 weeks.'),
 'winnipeg-mb':('Cat Grooming in Winnipeg | Bath, Shave & Lion Trim Prices',
 'Compare Paw Stars bath and shave prices with Pride & Groom’s lion trims in Winnipeg. Check vaccination rules and which salon takes returning cats only.',
 'Cat grooming in Winnipeg',
 'A shave, a lion trim and a bath cover different work. Compare the McLeod Avenue and River Heights menus below. Comb & Collar on Henderson Highway takes existing cat clients by phone only.'),
 'toronto-on':('Cat Grooming in Toronto | Prices by Service & District',
 'Compare Toronto cat grooming prices for nail trims, baths and lion cuts. Browse Parkdale, North York, Scarborough and Etobicoke salons and booking links.',
 'Cat grooming in Toronto',
 'Start with coat length and whether you want a bath included. In Parkdale, Juju prices short, long and extra-large baths separately. In Scarborough, Nadia’s includes HST in its starting rates.'),
}
FEATURES={
 'edmonton-ab':[('1','Lion cut with or without a bath','The clip alone is $50. The $85 package adds bathing, drying, brushing, nails and ear and eye care. Send current vaccination records before the visit.'),
 ('5','A cat-only home salon','The basic bath starts at $80 for short hair, $90 for medium and $100 for long. Travel to the groomer and bring a separate carrier for each cat.'),
 ('2','A recurring appointment','Nails are $20 by appointment. Bath and deshed starts at $110 for short coats. Check the 16-week return policy before a first visit.')],
 'winnipeg-mb':[('152','McLeod Avenue · bath or shave','Bath and dry costs $80 for short coats or $90 for long. A shave is $100, or $120 with bathing. Bring proof of current vaccinations.'),
 ('441','River Heights · booked time','A lion trim is $95, or $130 with bathing. Brush and bath is $100. Ask how the $45–$95 hourly policy applies if your cat needs to stop early.'),
 ('440','Henderson Highway · returning cats','New cat intake is closed. Existing clients should call the Winnipeg salon to confirm the service and price before travelling.')],
 'toronto-on':[('234','Parkdale · coat length','A bath and brush starts at $140 for short coats, $170 for long and $190 for extra-large cats, plus HST. A $200+ lion trim includes the bath.'),
 ('177','Scarborough · tax included','Nadia’s starts baths at $50 for short coats and $60 for long. Lion cuts start at $70. Text to confirm the new address at 108 Corporate Drive, Unit 15.'),
 ('496','Etobicoke · two lion cuts','A towel bath with a lion cut runs $100–$145. A wet bath and blow-dry brings the listed range to $130–$180. Call ahead for nail visits.')]
}

def a(url,label):
    return f'<a href="{h(url)}" rel="nofollow noopener">{h(label)}</a>'

def actions(k,base=""):
    return f'<button type="button" class="pl-save" data-save="{k}" aria-pressed="false">Save to compare</button> <a href="{base}#shortlist">View shortlist</a>'

def price_list(m):
    return '<dl class="pl-rates">'+''.join(f'<div><dt>{h(o["title"])}</dt><dd>{h(price(o))}</dd></div>' for o in m['offers'])+'</dl>'

def enhancement(k):
    m=MENUS[k]
    details=' '.join(filter(None,[m['tax']+'.' if any(o['amount'] for o in m['offers']) else '',m['extras'],m['policy'],m['handling']]))
    title='Published prices in CAD' if any(o['amount'] for o in m['offers']) else 'Before requesting a visit'
    return f'''<section class="pl-profile" id="prices"><h2>{title}</h2>
    {price_list(m) if m['offers'] else '<p>Ask for a current quote.</p>'}
    {'<p>'+h(details)+'</p>' if details else ''}<p>{a(m['source'],'Provider menu and terms')} · Checked December 26, 2026. Confirm the total and availability directly.</p>
    <div class="pl-actions">{a(m['book'],m['label']) if m['book'] else ''} {actions(k,GUIDE)} <a href="{GUIDE}#checklist" data-plan="{k}">Prepare a request</a></div></section>'''

def options(mapping,label):
    return f'<option value="">{label}</option>'+''.join(f'<option value="{h(k)}">{h(v)}</option>' for k,v in mapping.items())

def filters(city='',home=False):
    where='' if home else f'<label>City, district or postal code<input type="search" autocomplete="off" id="site-search" placeholder="e.g. Toronto or M6R" value="{h(city)}"></label>'
    return f'''<div class="pl-controls">
    {where}<label>Service<select id="pl-service">{options(SERVICES,"Any service")}</select></label>
    <label>Care setting<select id="pl-setting">{options(SETTINGS,"Any setting")}</select></label>
    <label>Budget in CAD<input type="number" id="pl-budget" min="0" max="100000" step="0.01" inputmode="decimal" placeholder="No limit"></label></div>
    <div class="pl-checks"><label><input type="checkbox" id="pl-cats"> Cat-only salon</label>
    <label><input type="checkbox" id="pl-calm"> Low-stress handling described</label></div>
    <p class="pl-hint">Prices are per listed service. A starting price or estimate can rise. Unknown and hourly prices stay separate from budget matches.</p>
    <div class="pl-actions"><button type="button" class="button" id="pl-show">Show results</button>
    <a href="#shortlist" class="pl-count">Shortlist (0)</a><a href="#checklist">Quote checklist</a><button type="button" id="pl-reset" class="pl-link">Reset filters</button></div><p class="pl-hint" id="pl-preview" aria-hidden="true"></p>'''

def planner(mode,city=''):
    intro='<p class="pl-kicker">Plan a visit</p><h2>Compare published prices</h2>' if mode=='prices' else '<h2>Find a groomer by service</h2>'
    form='' if mode=='home' else f'''{intro}<p>Search by city or the first three postal characters. Compare the same service and coat type. Service and setting filters require provider evidence.</p>{filters(city)}'''
    return f'''<section class="pl-workspace" id="finder" tabindex="-1" data-mode="{mode}" data-city="{h(city)}" aria-label="Cat grooming finder">
    <div class="pl-tools">{form}<div id="pl-results" tabindex="-1"><p id="pl-state" role="status"></p><noscript><p>Filtering, saving and the checklist require JavaScript. You can still <a href="/provinces/">browse cities and provider pages</a>.</p></noscript><div id="search-results"></div></div>
    <p class="pl-hint">Prices in Canadian dollars were checked December 26, 2026. Taxes and extras vary. Ask the groomer about suitability and appointment times. Postal matches show listed locations. Confirm travel coverage separately.</p>
    <nav class="pl-actions" aria-label="Visit tools"><a href="#shortlist" class="pl-count">Shortlist (0)</a><a href="#checklist">Quote &amp; appointment checklist</a>{'<a href="'+GUIDE+'">Price guide</a>' if mode!='prices' else '<a href="/">Search by distance</a>'}</nav>
    </div><div id="shortlist" tabindex="-1"><h2>Compare saved groomers</h2><p id="pl-storage">Save up to three profiles in this browser. Only the listing IDs are stored.</p>
    <p class="pl-hint" id="pl-swipe" hidden>Scroll sideways to compare all saved groomers.</p><div id="pl-saved"></div><p role="status" id="pl-feedback"></p></div>
    {worksheet()}</section>'''

def worksheet():
    money=''.join(f'<label>{label}<input type="number" min="0" max="100000" step="0.01" inputmode="decimal" id="pl-{id}" placeholder="Unknown" autocomplete="off"></label>' for id,label in [('base','Quoted service (CAD)'),('extra','Add-ons and travel'),('tax','Tax to add (CAD)'),('credit','Deposit credited')])
    return f'''<details class="pl-sheet" id="checklist"><summary>Quote &amp; appointment checklist</summary>
    <p>Make a request to copy or print. Your answers stay on this page. Nothing is sent to a groomer. Changing the provider, coat or service clears the previous quote and agreed terms.</p>
    <div class="pl-controls"><label>Groomer<select id="pl-provider"><option value="">General request</option></select></label>
    <label>Requested service<select id="pl-want">{options(SERVICES,'Discuss options')}</select></label>
    <label>Coat<select id="pl-coat">{options(dict(short='Short',medium='Medium',long='Long',hairless='Hairless',unsure='Unsure'),'Choose coat')}</select></label>
    <label>Visit<select id="pl-visit"><option>First visit</option><option>Returning client</option></select></label></div>
    <p id="pl-advice"></p>
    <label>Handling, coat condition or timing to discuss<textarea id="pl-notes" rows="2" maxlength="500" spellcheck="false" autocomplete="off" placeholder="For example, brushing is fine but the dryer is difficult."></textarea></label>
    <h3>Work out the balance</h3><p>Enter amounts from your quote. Use 0 for included tax or no extras or credit. Only subtract a deposit the provider applies to this bill.</p>
    <div class="pl-controls">{money}</div><p id="pl-total" role="status"></p>
    <label>Cancellation terms or agreed time<textarea id="pl-policy" autocomplete="off" maxlength="280" spellcheck="false" rows="2"></textarea></label>
    <div id="pl-print"><h3>My cat grooming request</h3><div id="pl-brief"></div></div>
    <div class="pl-actions"><button type="button" id="pl-copy" class="button">Copy request</button><button type="button" id="pl-paper" class="button secondary">Print checklist</button><button type="button" id="pl-clear" class="pl-link">Clear answers</button></div>
    <p role="status" id="pl-copied"></p></details>'''

def features(city,rows):
    cards=''
    for k,title,note in FEATURES[city]:
        r=rows[k];m=MENUS[k]
        cards+=f'''<article><p class="pl-kicker">{h(title)}</p><h3><a href="/listings/{r['_slug']}/">{h(r['name'])}</a></h3><p>{h(note)}</p>
        <div class="pl-actions">{a(m['source'],'Price source' if m['offers'] else 'Intake policy')}{a(m['book'],m['label'])}</div>
        <div class="pl-actions">{actions(k)}</div></article>'''
    return f'''<section class="pl-local" id="local-prices"><h2>What the price includes</h2><p>CAD · Menus checked December 26, 2026. Confirm taxes, extra fees and cat intake directly.</p>
    <div class="pl-grid">{cards}</div></section>'''

def guide_intro(rows):
    links=''.join(f'<li><a href="/cities/{slug}/#local-prices">{name} prices and appointment rules</a></li>' for slug,name in [('edmonton-ab','Edmonton'),('winnipeg-mb','Winnipeg'),('toronto-on','Toronto')])
    return f'''<div class="shell pl-guide"><h2>Compare the whole visit</h2>
    <p>At <a href="/listings/{rows['1']['_slug']}/">Pretty Kitty in Edmonton</a>, the $50 lion cut leaves out bathing. The $85 version adds the salon’s base package. That $35 difference buys bathing, drying, brushing and other care.</p>
    <p>In Winnipeg, <a href="/listings/{rows['441']['_slug']}/">Pride &amp; Groom</a> posts $95 for a lion trim and $130 with bathing. Its reserved-time charge can still apply if grooming stops. Ask what you would owe for a partial visit.</p>
    <p>In Toronto, <a href="/listings/{rows['234']['_slug']}/#prices">Juju’s menu</a> starts at $140 for a short-coat bath, $170 for long hair and $190 for extra-large cats, plus HST. Compare tax treatment and service inclusions before choosing a lower figure.</p>
    <p>These are individual menus checked December 26, 2026. They do not establish a city average. A plus sign marks a starting price. An hourly rate needs a time estimate.</p><ul>{links}</ul></div>'''

def enhance(out,records):
    path=out/'data/listings.json'
    data=json.loads(path.read_text())
    lookup={}
    for row in data:
        k=row['url'].rstrip('/').rsplit('-',1)[1]
        v=records[k]
        row.update(id=k,status=v['review_status'],restricted=v.get('accepting_new') is False,
                   menu=finder_record(k,v))
        lookup[k]=dict(_slug=row['url'].split('/')[-2],name=row['name'])
        if k in MENUS:
            p=out/row['url'].lstrip('/')/'index.html'
            s=p.read_text().replace('<h2>Planning your visit</h2>',enhancement(k)+'<h2>Planning your visit</h2>')
            s=s.replace('Public-source assessment: December 10, 2026.', 'Directory assessment on December 10, 2026. Service details checked again on December 26, 2026.')
            if k=='234':
                s=s.replace('<div class="action-row">','<div class="action-row"><a class="button secondary" href="https://www.jujugrooms.com/cat-grooming-toronto">See Juju’s cat prices</a>',1)
            p.write_text(s)
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
    # Keep the existing footer loader. The tools initialize only on participating pages.
    for name in ['app.js','styles.css']:
        p=out/'assets'/name
        s=p.read_text()
        if name=='app.js':
            s=s[:s.index('async function loadListings()')]+s[s.index('function normalizeSearch'):s.index('function renderResults()')]+s[s.index('function requestUserLocation()'):s.index('loadListings();')]
            s=s.replace('Showing closest cat groomers first.', 'Closest first within each price group. Distances use listed locations.')
        p.write_text(s+'\n'+(ROOT/('planner.js' if name=='app.js' else 'planner.css')).read_text())
    for slug in CITY_COPY:
        p=out/'cities'/slug/'index.html'
        s=p.read_text()
        city=slug.split('-')[0].title()
        start='<section class="content-panel service-guide">'
        intro='<nav class="service-nav" aria-label="Compare local groomers"><a href="#local-prices">Prices &amp; booking</a><a href="#local-services">Browse services</a><a href="#finder">Filter groomers</a>'+('<a href="#all-listings">Browse districts</a>' if city=='Toronto' else '')+'</nav>'
        s=s.replace('</div></section><section class="section">',intro+'</div></section><section class="section">',1)
        s=s.replace(start,features(slug,lookup)+'<section id="local-services" class="content-panel service-guide">',1)
        s=s.replace('<section id="all-listings">','<details class="pl-expand" id="local-tool"><summary>Filter by service, setting and budget</summary>'+planner('city',city)+'</details><section id="all-listings">',1)
        s=s.replace('Reviewed summaries appear first where available; other entries still need direct confirmation of cat services. Review counts and general listing details may be older than the reviewed service notes.','Check the service label on each record. Branch availability and unverified services need direct confirmation.')
        for k,row in lookup.items():
            if 'id="listing-'+k+'"' in s:
                s=re.sub(r'(<article id="listing-'+k+r'" class="listing-card">.*?)(</div>\s*</article>)',lambda x:x[1]+'<div class="pl-actions">'+actions(k)+'</div>'+x[2],s,count=1,flags=re.S)
        p.write_text(s)
    p=out/'index.html';s=p.read_text()
    s=s.replace('Each listing includes a professional summary, local signals, mobile indicators, source links, booking details and practical questions to ask before an appointment.', 'Each record explains what we could confirm. Where providers publish a service menu, you may also find prices, booking links or appointment restrictions.')
    s=s.replace('City, postal code, service or groomer','e.g. Winnipeg, M6R or Juju Grooms')
    s=s.replace('<form class="search-panel" role="search" aria-label="Directory search">','<div class="search-panel" role="search" aria-label="Directory search">').replace('</form>','</div>',1)
    s=s.replace('<div class="search-actions">',filters(home=True)+'<div class="search-actions">',1)
    s=s.replace('<div id="search-results" class="live-results" aria-live="polite"></div>','')
    s=s.replace('<section class="trust-strip"','<div class="shell">'+planner('home')+'</div><section class="trust-strip"',1)
    s=s.replace('Cat Groomers Canada helps Canadian pet parents compare cat grooming providers by city, province, mobile availability, ratings, weekend hours, booking links and service signals.','Choose the care your cat needs. Compare local menus, save three groomers and prepare a quote request.')
    s=s.replace('Read the grooming guide</a>','Read the grooming guide</a><a class="quiet-link" href="'+GUIDE+'">Compare prices</a>')
    s=s.replace('Each location page includes local counts, mobile and weekend availability, practical cat-grooming questions, nearby links and listing-specific summaries rather than repeated placeholder text.','Browse local records and service notes. Check appointment times and weekend availability directly with the provider.')
    s=s.replace('ratings, weekend hours, booking links and contact details','published prices, care settings and booking details').replace('booking links, ratings, weekend hours and contact details','booking methods, published prices and care settings')
    s=re.sub(r'Find cat groomers near me across Canada\. Compare [^"]+\.', 'Find Canadian cat groomers by city, postal area or service. Compare published prices, care settings and appointment options, then save a shortlist.',s)
    s=re.sub(r'<div><strong>\d+</strong><span>with reverified weekend schedules</span></div>',f'<div><strong>{sum(any(o["amount"] for o in m["offers"]) for m in MENUS.values())}</strong><span>priced provider menus</span></div>',s)
    p.write_text(s)
    p=out/'guides/cat-grooming-prices/index.html';s=p.read_text()
    s=s.replace('Cat grooming prices and service types','Cat grooming prices in Canada').replace('Understand common cat grooming service types, price factors and booking questions before contacting a Canadian groomer.','Compare published Canadian cat grooming prices by city, coat and service. Check taxes and extras, save groomers and prepare a quote request.')
    s=s.replace('<article class="section article">','<div class="shell">'+planner('prices')+'</div>'+guide_intro(lookup)+'<article class="section article">')
    s=s.replace('<h1>Cat grooming prices in Canada</h1>', '<h1>Cat grooming prices in Canada</h1><nav class="service-nav" aria-label="Price guide tools"><a href="#finder">Compare prices</a><a href="#examples">What’s included</a><a href="#checklist">Quote checklist</a></nav>').replace('<div class="shell pl-guide">','<div class="shell pl-guide" id="examples">')
    p.write_text(s)
    p=out/'privacy/index.html';s=p.read_text().replace('<h2>Advertising and cookies</h2>','<h2>Finder, saved groomers and quotes</h2><p>The finder filters directory data in your browser. Saving a shortlist stores up to three listing IDs locally until you remove them or clear site data. A provider selection can pass between pages in this tab. Quote amounts, handling notes and checklist answers are kept on the open page and are not submitted to us or a groomer. Copy and print use your device. External booking pages have their own privacy policies.</p><h2>Advertising and cookies</h2>')
    p.write_text(s)
