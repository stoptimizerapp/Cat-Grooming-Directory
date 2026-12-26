#!/usr/bin/env python3
"""Rebuild the existing static site with reviewed December 10 corrections.

Requires the owner's original CSV and image assets; neither is uploaded here.
URL identity is established BEFORE editorial display/location overrides.
"""
import argparse
import collections
import json
import re
import shutil
from pathlib import Path
import legacy_builder as b
import planner
import menu_data

HERE=Path(__file__).resolve().parent
ED=json.loads((HERE/'editorial-20261210.json').read_text())
REV=ED['records']
menu_data.apply_reviews(REV)
PRIORITY={('Winnipeg','MB'),('Surrey','BC'),('Calgary','AB'),('Mississauga','ON'),('Edmonton','AB'),('Montreal','QC')}
original_read=b.read_rows
original_card=b.listing_card
original_booking=b.booking_text
original_listings=b.make_listing_pages
original_cities=b.make_city_pages
original_schema=b.listing_schema
original_assets=b.make_assets
original_sitemaps=b.make_sitemap_pages
original_sort=b.sort_best
original_title=b.listing_page_title

def review(r): return REV.get(r.get('ccg_original_index',''))
def active(r): return not (review(r) or {}).get('exclude_active',False)
def sort_best(rows):
    return sorted(original_sort(rows),key=lambda r:(not active(r),not (review(r) or {}).get('cat_confirmed',False)))
def listing_page_title(r):
    if not active(r):return b.title_trim(r['name'],50)+' | Service Status | Cat Groomers Canada'
    return original_title(r)
def display_city(r):
    return (r['_district']+', Toronto') if r.get('_district') else ('Montréal' if r['_city']=='Montreal' else r['_city'])

def read_rows():
    rows=original_read()
    for r in rows:
        r['_original_city_slug']=r['_city_slug']
        if r['_city']=='CA' and r['_province']=='ON':
            m=re.search(r',\s*(Etobicoke|North York|Scarborough|East York|York),\s*ON\b',r['address'])
            if not m: raise ValueError('Unresolved CA address: '+r['address'])
            r['_district']=m.group(1)
            r['_city']='Toronto';r['_city_slug']='toronto-on'
            r['city']=r['ccg_city']='Toronto'
            for field in ['ccg_directory_description','ccg_meta_description','ccg_location_keyword','ccg_service_area']:
                r[field]=r.get(field,'').replace('CA, ON',m.group(1)+', Toronto, ON').replace('in CA','in Toronto').replace('around CA','around Toronto')
        v=review(r)
        if not v:continue
        r['ccg_directory_description']=v['description'];r['ccg_meta_description']=v['summary']
        r['ccg_service_signals']='; '.join(v['services'])
        r['ccg_customer_signals']='See the reviewed appointment notes below'
        r['ccg_appointment_signal']=v['booking']
        r['booking_appointment_link']=v.get('booking_url','')
        # A service-information link is not a verified online booking flow.
        r['ccg_online_booking_available']='Yes' if v.get('booking_url') and v.get('booking_label') not in ['Read provider service information','Check branch service information'] else 'No'
        r['ccg_mobile_or_not']='Mobile' if v.get('mobile') else 'Not indicated as mobile'
        r['ccg_mobile_evidence']=v.get('mobile_note') or ('In-home/mobile service stated by the provider; check the service-specific limits in the description.' if v.get('mobile') else 'A mobile cat service has not been verified.')
        r['ccg_cat_grooming_evidence']='Cat services described in the linked provider pages; reviewed December 10, 2026.' if v.get('cat_confirmed',True) else 'Current cat acceptance not established in the reviewed provider pages. Confirm before booking.'
        r['ccg_cat_grooming_evidence']=v.get('evidence_label',r['ccg_cat_grooming_evidence'])
        r['ccg_source_urls']='; '.join(v['sources']);r['ccg_crawl_status']='Manually reviewed December 10, 2026 — public-source assessment; see evidence status.'
        if v.get('cat_not_offered'):r['ccg_cat_grooming_evidence']=v.get('availability_label','The operator explicitly states that cat grooming is not provided.')
        r['ccg_open_weekends']='Unknown';r['ccg_confidence']='Assessed; see evidence status'
        for field in ['name','website','address','street','phone']:
            if field in v:r[field]=v[field]
        if v.get('postal_code'):r['postal_code']=v['postal_code']
        if v.get('moved'):
            r.update(postal_code=v['postal_code'],latitude='',longitude='',location_link='',ccg_service_area=r['_city'])
        if 'hours' in v:r['ccg_hours_summary']=v['hours']
        elif r.get('ccg_hours_summary'):r['ccg_hours_summary']='Imported hours, not reverified: '+r['ccg_hours_summary']+'. Confirm directly.'
        if v.get('location_note'):r['postal_code']=''
        if 'weekends' in v:r['ccg_open_weekends']='Unknown' if v['weekends'] is None else ('Yes' if v['weekends'] else 'No')
    return rows

def booking_text(r): return review(r)['booking'] if review(r) else original_booking(r)

def listing_card(r,compact=False):
    s=original_card(r,compact)
    v=review(r)
    if v and not active(r):
        return '<article id="listing-'+r['ccg_original_index']+'" class="listing-card status-card"><div class="listing-body"><p class="meta-line">'+b.esc(display_city(r))+', '+r['_province']+'</p><h3><a href="/listings/'+r['_slug']+'/">'+b.esc(r['name'])+'</a></h3><p><strong>'+b.esc(v.get('availability_label',v.get('evidence_label','Cat services need confirmation')))+'.</strong></p><p>'+b.esc(v['summary'])+'</p><a href="/listings/'+r['_slug']+'/">Read the record and review notes</a></div></article>'
    if v:
        old=b.esc(b.truncate(b.site_copy(r.get('ccg_directory_description')),210 if compact else 280))
        s=s.replace('<p>'+old+'</p>','<p>'+b.esc(v['summary'])+'</p>')
        s=s.replace('<dt>Rating</dt>','<dt>Imported rating</dt>')
        s=s.replace('<p class="service-line">','<p class="evidence-label">'+b.esc(v.get('evidence_label','Provider service information reviewed'))+'</p><p class="service-line">')
    if r.get('_district'):
        s=s.replace('Toronto, ON ·',b.esc(display_city(r))+', ON ·')
    return s

def listing_schema(r):
    s=original_schema(r)
    # Historical imported ratings are not freshly verified aggregate ratings.
    if review(r):s.pop('aggregateRating',None)
    if (review(r) or {}).get('moved'):s.pop('geo',None)
    if r['ccg_original_index'] in menu_data.MENUS and not r.get('phone'):s.pop('telephone',None)
    if review(r) and review(r).get('location_note'):
        # Mobile businesses have service areas, not a verified public salon pin.
        s.pop('geo',None);s['address'].pop('streetAddress',None)
        s['address'].pop('postalCode',None)
        s['areaServed']=r['_city']+' and surrounding areas; confirm coverage with provider'
        s.pop('areaServed',None)
        if review(r).get('schema_locality'):s['address']['addressLocality']=review(r)['schema_locality']
        if review(r).get('review_status')=='identity_review':
            s.pop('sameAs',None);s.pop('address',None);s.pop('telephone',None)
    return s

def make_listing_pages(rows,cities):
    alternatives={k:[r for r in rs if active(r) and (review(r) or {}).get('cat_confirmed')] for k,rs in cities.items()}
    original_listings(rows,alternatives)
    for r in rows:
        v=review(r)
        if not v:continue
        p=b.OUT/'listings'/r['_slug']/'index.html';s=p.read_text()
        label=v.get('booking_label','Read appointment instructions')
        s=s.replace('>Book online</a>','>'+b.esc(label)+'</a>').replace('>Open booking link</a>','>'+b.esc(label)+'</a>')
        s=s.replace('rel="nofollow sponsored noopener"','rel="nofollow noopener"')
        s=s.replace('<dt>Rating</dt>','<dt>Imported rating</dt>')
        if not active(r):
            s=re.sub(r'<h1>.*?</h1>','<h1>'+b.esc(r['name'])+': provider record in '+b.esc(display_city(r))+'</h1>',s,count=1)
        s=s.replace('<h2>Cat grooming signals</h2>','<h2>Published cat services</h2>' if v.get('cat_confirmed',True) else '<h2>Cat services need confirmation</h2>')
        s=re.sub(r'      <h2>Helpful customer signals</h2>.*?(?=    </article>)',
                 '<h2>Planning your visit</h2><p>'+b.esc(v['planning_note'])+'</p><p class="review-date">Public-source assessment: December 10, 2026. This does not verify every imported contact detail, rating or opening hour. Confirm current services and your appointment directly.</p>\n',s,flags=re.S)
        if v.get('sms'):
            s=re.sub(r'<a class="button" href="tel:[^"]+">Call</a>','',s,count=1)
            s=s.replace('<strong>Phone:</strong> <a href="tel:'+b.esc(r['phone'])+'">','<strong>Text:</strong> <a href="sms:'+v['sms']+'">',1)
            s=s.replace('<div class="action-row">','<div class="action-row"><a class="button" href="sms:'+v['sms']+'">'+b.esc(v.get('sms_label','Text to arrange a visit'))+'</a>',1)
        if v.get('waitlist_url'):
            s=s.replace('<div class="action-row">','<div class="action-row"><a class="button" href="'+b.esc(v['waitlist_url'])+'" rel="nofollow noopener">Join the new-client waitlist</a>',1)
        if v.get('location_note'):
            s=re.sub(r'<div><dt>Location</dt><dd>.*?</dd></div>','<div><dt>Service area</dt><dd>'+b.esc(v['location_note'])+'</dd></div>',s,count=1)
            s=re.sub(r'<a class="button ghost" href="[^"]+" rel="nofollow noopener">Map</a>','',s,count=1)
        if v.get('accepting_new') is False:
            notice=v.get('intake_notice') or ('New cat-client intake is closed. The provider offers a waitlist; joining does not reserve an appointment.' if v.get('waitlist_url') else 'New cat-client intake is closed. Confirm eligibility directly with the provider.')
            s=s.replace('<div class="action-row">','<p class="review-notice">'+b.esc(notice)+'</p><div class="action-row">',1)
        if v.get('cat_not_offered'):
            s=re.sub(r'<h1>.*?</h1>','<h1>'+b.esc(r['name'])+': '+b.esc(v.get('availability_label','cat grooming not offered'))+'</h1>',s,count=1)
            s=re.sub(r'<div class="action-row">.*?</div>','<div class="action-row"><a class="button" href="/cities/'+r['_city_slug']+'/">Find cat grooming in '+b.esc(r['_city'])+'</a></div>',s,count=1,flags=re.S)
            s=s.replace('<h2>Cat services need confirmation</h2>','<h2>Provider service notice</h2>').replace('<span>Call to confirm cat grooming services</span>','<span>'+b.esc(v.get('availability_label','Cat grooming is not offered'))+'</span>')
        if v.get('review_status')=='chain_confirmation':
            s=s.replace('<h2>Cat services need confirmation</h2>','<h2>Network services: confirm this branch</h2>')
        # French descriptions have an explicit language boundary without new URLs.
        if r['_province']=='QC':
            description='<p>'+b.esc(v['description'])+'</p>'
            if re.search(r'\b(le|la|les|des|pour|toilettage|fiche)\b',v['description'],re.I):s=s.replace(description,'<p lang="fr-CA">'+b.esc(v['description'])+'</p>',1)
        p.write_text('\n'.join(line.rstrip() for line in s.splitlines())+'\n')

GROUPS=[('mobile','Mobile & in-home visits'),('nails','Cat nail care'),('bath','Bathing options'),('coat','Coat cuts & brushing')]
COPY={
 'surrey-bc':('Cat Grooming in Surrey, BC | Services & Appointments','Compare Surrey cat grooming services, nail care and coat treatments. Read reviewed provider details, appointment methods and questions to ask before booking.','Surrey cat grooming: compare the service before the visit.','Woofs & Whiskers publishes a cat-specific menu in Guildford. Bork Pet Spa separates cat packages from dog services, while Cedar Hills takes cat enquiries through its contact form. Check the appointment method and cat-service scope before travelling. None of the reviewed Surrey sources establishes an in-home visit.'),
 'calgary-ab':('Cat Grooming in Calgary, AB | In-Home & Salon Options','Compare Calgary cat grooming at home or in a salon. Explore nail care, baths and coat services, with reviewed booking instructions and provider restrictions.','Calgary cat grooming, at home or in a salon.','Les Is Meow visits clients at home and arranges bookings by text. Bath & Tidy, Fabulous Feline and Bath to Bow publish salon services with different coat-care options. Choose the setting first, then check whether your cat needs nails, brushing, a bath or a haircut.'),
 'mississauga-on':('Cat Grooming in Mississauga, ON | Services & Booking','Compare Mississauga cat baths, lion cuts, nail care and mobile options. Check booking methods, service limits and new-client availability before you call.','Find the right kind of cat appointment in Mississauga.','PawBasic and Derry Village Spaw distinguish full grooms from smaller maintenance services. Cat Island lists bathing and deshedding but no full shaving. KittyCat Mobile offers a waitlist for new cat clients while its immediate intake is closed; existing clients use its booking portal.'),
 'edmonton-ab':('Cat Grooming in Edmonton, AB | Cat Salons & Services','Compare Edmonton cat salons, baths, nail care and coat cuts. Check cat-only settings, appointment policies, vaccination requirements and service inclusions.','Compare Edmonton cat salons and appointment requirements.','A cat-only salon, a separate feline bay and a mixed-pet spa offer different visit arrangements. Pretty Kitty requests vaccination records; Catty Canines requires an ongoing grooming schedule. Read those conditions alongside the service menu, especially for a first visit.'),
 'montreal-qc':('Montréal Cat Grooming | Toilettage pour chats','Compare Montréal cat groomers and booking details. Conseils en français : coupe de griffes, entretien du pelage, bains et rendez-vous adaptés aux chats.','Cat grooming in Montréal / Toilettage pour chats','Compare the appointment arrangement as well as the coat service. Felinus is cat-only; Aux Deux Griffes schedules feline lion cuts without dogs present; Le Spa Poilu reserves Monday appointments for cats. French guidance and four reviewed salon summaries are below.')}

def french_section(rows):
    byid={r['ccg_original_index']:r for r in rows}
    entries=[
      ('249','Felinus — près du marché Atwater','Ce salon accueille uniquement les chats. Il propose la tonte, le peignage, les retouches localisées et la coupe de griffes. Le bain est offert seulement si le salon le juge nécessaire. Tous les services se font sur rendez-vous par téléphone; les prix affichés incluent les taxes.'),
      ('255','Aux Deux Griffes — Villeray','Pour une tonte de type lion, le salon prévoit deux personnes et un créneau sans chiens. Il offre aussi le bain pour chats. Un service de transport aller-retour peut être demandé : il ne s’agit pas de toilettage à domicile. Confirmez les frais et les heures de transport au moment de réserver.'),
      ('307','La Pagaille — Ahuntsic-Cartierville','Le menu félin comprend le bain, le brossage, la tonte hygiénique ou de confort et la coupe de griffes. Le formulaire de réservation en français permet de choisir un service pour chat. Décrivez les nœuds, la longueur du poil et les réactions de votre chat avant le rendez-vous.'),
      ('312','Le Spa Poilu — rue Masson','Les plages du lundi sont réservées aux chats. Pour une première visite avec bain, choisissez « Initiation pour le bain » dans le calendrier, plutôt que le bain régulier. Si cette option ne figure pas au calendrier, contactez le salon avant de réserver.')]
    cards=''.join('<article><h3>'+b.esc(title)+'</h3><p>'+b.esc(text)+'</p><a href="/listings/'+byid[id]['_slug']+'/">Fiche et sources du salon →</a></article>' for id,title,text in entries)
    return '''<section id="francais" lang="fr-CA" class="content-panel french-guide" aria-labelledby="fr-title"><h2 id="fr-title">Choisir un toilettage pour chat à Montréal</h2><p>Commencez par le besoin réel de votre chat : une coupe de griffes, un entretien du pelage, une tonte ou un bain ne correspondent pas à la même prestation. Les résumés ci-dessous s’appuient sur les pages des salons consultées le 10 décembre 2026. Ils ne constituent pas une garantie de disponibilité.</p><div class="reviewed-grid">'''+cards+'''</div><h3>Avant de prendre rendez-vous</h3><ul><li>Précisez que le rendez-vous est pour un chat et demandez si les chiens seront présents.</li><li>Décrivez les nœuds et demandez si un démêlage, une tonte localisée ou une autre solution sera proposée après évaluation.</li><li>Demandez ce que le prix comprend : griffes, bain, séchage, taxes et suppléments éventuels.</li><li>Confirmez les exigences du salon concernant le transporteur, les vaccins, l’heure d’arrivée et la récupération du chat.</li><li>Une demande envoyée par formulaire n’est pas forcément un rendez-vous confirmé. Attendez la réponse du salon.</li></ul><p>Le transport de l’animal vers un salon et le toilettage réalisé chez vous sont deux services différents. Pour une visite à domicile, faites confirmer votre adresse et les conditions d’installation. En cas de problème médical ou de question sur un médicament, adressez-vous à votre vétérinaire.</p><a href="#english">Back to the English directory ↑</a></section>'''

def service_sections(rows):
    sections=[];links=[]
    for key,title in GROUPS:
        relevant=[r for r in rows if review(r) and key in review(r)['groups']]
        if not relevant:continue
        links.append('<a href="#service-'+key+'">'+b.esc(title)+'</a>')
        patterns={'mobile':r'mobile|in-home','nails':r'nail','bath':r'bath','coat':r'coat|lion|comb|brush|deshed|mat|pelt|teddy|sanitary|clipping'}
        items=''
        for r in relevant:
            v=review(r)
            terms=[s for s in v['services'] if re.search(patterns[key],s,re.I) and not (key=='coat' and 'nail' in s.lower())]
            if r['_city_slug'] in planner.CITY_COPY:
                m=menu_data.MENUS.get(r['ccg_original_index'])
                if m and key!='mobile':
                    keys={'nails':['nails'],'bath':['bath','wash'],'coat':['lion','full','brush','tidy','shave']}[key]
                    options=[menu_data.SERVICES[t] for t in keys if any(o['service']==t for o in m['offers'])]
                    terms=options or terms
                if not terms:terms=v['services']
            note=' · '.join(terms) if r['_city_slug'] in planner.CITY_COPY else '; '.join(terms) or 'See provider conditions'
            if v.get('accepting_new') is False:note+=' — existing cat clients only'
            name=r['name']
            if r['ccg_original_index'] in ('153','372'):name+=' · '+('Dufferin' if r['ccg_original_index']=='153' else 'King West')
            items+='<li><a href="#listing-'+r['ccg_original_index']+'">'+b.esc(name)+'</a> — '+b.esc(note)+'</li>'
        sections.append('<section id="service-'+key+'" class="service-section"><h3>'+b.esc(title)+'</h3><ul>'+items+'</ul></section>')
    return '<section class="content-panel service-guide"><h2>Browse reviewed services</h2><p>These links use the provider information reviewed for this page. They are a starting point, not a complete inventory or a promise of availability. Check the restrictions in each summary.</p><nav class="service-nav" aria-label="Cat services on this page">'+''.join(links)+'<a href="#all-listings">All local listings</a></nav>'+''.join(sections)+'</section>'

def custom_city(city,prov,rows,legacy=False):
    slug='ca-on' if legacy else rows[0]['_city_slug']
    name='Montréal' if city=='Montreal' else city
    if legacy:
        title='Toronto Districts: Cat Grooming Listings | Cat Groomers Canada'
        desc='Browse existing cat grooming listings in Toronto districts including Etobicoke, North York, Scarborough, York and East York.'
        heading='Cat grooming listings across Toronto districts'
        intro='These listings were previously grouped under “CA, Ontario”, an import error. Their addresses identify Toronto districts. This collection keeps its original web address; each profile now identifies Toronto and retains its district. A location correction does not verify current grooming availability.'
    elif slug in planner.CITY_COPY:title,desc,heading,intro=planner.CITY_COPY[slug]
    else:title,desc,heading,intro=COPY[slug]
    groups=''
    if city=='Toronto':
        d=collections.defaultdict(list)
        for r in rows:d[r.get('_district','Other Toronto listings')].append(r)
        nav='<nav class="service-nav" aria-label="Toronto districts">'+''.join('<a href="#district-'+b.slugify(k)+'">'+b.esc(k)+'</a>' for k in sorted(d))+'</nav>'
        for district,rs in sorted(d.items()):groups+='<section id="district-'+b.slugify(district)+'"><h3>'+b.esc(district)+'</h3><div class="listing-stack">'+''.join(b.listing_card(r) for r in b.sort_best(rs))+'</div></section>'
        listing_html=nav+groups
    else:
        ordered=sorted(rows,key=lambda r:(not active(r),not (review(r) or {}).get('cat_confirmed',False),-b.rating_number(r),r['name']))
        listing_html='<div class="listing-stack">'+''.join(b.listing_card(r).replace('<article class="listing-card">','<article id="listing-'+r['ccg_original_index']+'" class="listing-card">',1) for r in ordered)+'</div>'
    language='<nav class="service-nav" aria-label="Page language sections"><a href="#francais" lang="fr-CA">Conseils et salons en français</a><a href="#english" lang="en">English directory</a></nav>' if city=='Montreal' else ''
    service=service_sections(rows) if (city,prov) in PRIORITY or (city=='Toronto' and not legacy) else ''
    if city=='Toronto' and not legacy:
        for r in rows:
            k=r['ccg_original_index']
            listing_html=listing_html.replace('<article class="listing-card">\n  <a class="listing-image" href="/listings/'+r['_slug']+'/"','<article id="listing-'+k+'" class="listing-card">\n  <a class="listing-image" href="/listings/'+r['_slug']+'/"',1)
    french=french_section(rows) if city=='Montreal' else ''
    geographic='<p><a href="/cities/toronto-on/">Browse all Toronto listings</a> · <a href="'+ED['geography']['source']+'">City of Toronto: former municipalities</a></p>' if legacy else ''
    body='<section class="subhero" id="english"><div class="shell"><p class="crumb"><a href="/">Home</a> / <a href="/provinces/'+prov.lower()+'/">'+b.esc(b.PROVINCES[prov])+'</a> / '+b.esc(name)+'</p><h1>'+b.esc(heading)+'</h1><p>'+b.esc(intro)+'</p>'+language+geographic+'</div></section><section class="section"><div class="shell">'+service+french+'<section id="all-listings"><h2>'+b.esc(name)+' directory listings</h2><p>'+str(len(rows))+' existing directory records. Reviewed summaries appear first where available; other entries still need direct confirmation of cat services. Review counts and general listing details may be older than the reviewed service notes.</p>'+listing_html+'</section><aside class="content-panel"><h2>Plan your visit</h2><p>Confirm the service, final price, handling limits and appointment time directly. A form or booking link does not guarantee that a provider accepts new cats.</p><nav class="service-nav" aria-label="Related grooming guides"><a href="/guides/cat-groomers-near-me/">Choosing a cat groomer</a><a href="/guides/cat-grooming-prices/">Understanding grooming prices</a><a href="/guides/prepare-your-cat-for-grooming/">Preparing for a visit</a></nav></aside></div></section>'
    b.write('cities/'+slug+'/index.html',b.layout(title,desc,'/cities/'+slug+'/',body,[b.breadcrumb_schema([('Home','/'),(b.PROVINCES[prov],'/provinces/'+prov.lower()+'/'),(name,'/cities/'+slug+'/')])]))

def make_city_pages(cities):
    original_cities({k:v for k,v in cities.items() if k not in PRIORITY and k!=('Toronto','ON')})
    for key,rows in cities.items():
        if key in PRIORITY or key==('Toronto','ON'):custom_city(*key,rows)
    legacy=[r for rows in cities.values() for r in rows if r.get('_district')]
    assert len(legacy)==35
    custom_city('Toronto','ON',legacy,legacy=True)

EXTRA_CSS='''
/* Reviewed service navigation and bilingual city content, December 2026. */
.service-nav{display:flex;flex-wrap:wrap;gap:.65rem;margin:1.25rem 0}
.service-nav a{display:inline-block;padding:.7rem 1rem;border:1px solid #a5c3b7;border-radius:.55rem;background:#f1f8f4;color:#0b5345;text-decoration:none;font-weight:700}
.service-nav a:hover,.service-nav a:focus-visible{background:#dcefe4;outline:2px solid #0b5345;outline-offset:2px}
.service-guide,.french-guide{margin-bottom:2rem}.service-section{margin:1.75rem 0}.service-section li{margin:.7rem 0;line-height:1.65}
.reviewed-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.5rem}.reviewed-grid article{padding:1.25rem;border:1px solid #d7e5df;border-radius:.8rem;background:#fff}
.status-card .listing-body{grid-column:1 / -1}.status-card{border-left:4px solid #aa701f}
.review-notice{padding:1rem;border-left:4px solid #aa701f;background:#fff5df}.review-date{font-size:.9rem;color:#52635b}
[id^="service-"],[id^="listing-"],[id^="district-"],#francais,#all-listings,#english{scroll-margin-top:6rem}
.listing-body,.content-panel,.shell{min-width:0}.listing-body a,.content-panel a{overflow-wrap:anywhere}
@media(max-width:650px){.reviewed-grid{grid-template-columns:1fr}.service-nav a{max-width:100%}.content-panel{padding:1.2rem}}
'''
def make_assets(rows):
    original_assets(rows)
    p=b.OUT/'assets/styles.css';p.write_text(p.read_text()+EXTRA_CSS)
    p=b.OUT/'data/listings.json';data=json.loads(p.read_text())
    byurl={'/listings/'+r['_slug']+'/':r for r in rows}
    for item in data:
        r=byurl[item['url']];v=review(r)
        if r.get('_district'):item['district']=r['_district']
        if v:
            item['description']=v['summary'];item['evidenceStatus']=v.get('evidence_label','Provider information reviewed');item['networkOnly']=v.get('review_status')=='chain_confirmation'
        if v and v.get('location_note'):
            item['address']=r['_city']+' service area — confirm coverage';item['latitude']=None;item['longitude']=None
            item['postalCode']=''
    data=[item for item in data if active(byurl[item['url']])]
    p.write_text(json.dumps(data,ensure_ascii=False))
    # Include district names in existing client-side searches without new URL routes.
    p=b.OUT/'assets/app.js';s=p.read_text();s=s.replace('${item.city} ${item.province}',"${item.city} ${item.district || ''} ${item.province}")
    s=s.replace('function renderResults() {', '''function normalizeSearch(value) {
  return value.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase()
    .replace(/[^\\p{L}\\p{N}]+/gu, ' ').trim();
}

function renderResults() {''')
    s=s.replace("(search?.value || '').trim().toLowerCase()", "normalizeSearch(search?.value || '')")
    s=s.replace('const haystack = `', 'const haystack = normalizeSearch(`').replace('${item.description}`.toLowerCase();', '${item.description}`);')
    s=s.replace("${item.rating || 'No rating'} stars", "Imported rating: ${item.rating || 'No rating'} stars")
    s=s.replace("${item.reviews || 0} reviews</span>","${item.reviews || 0} reviews</span><span>${item.evidenceStatus || 'Confirm services directly'}</span>")
    s=s.replace('    const aRating = Number(a.rating) || 0;', '    // Prefer the requested locality over incidental mentions in descriptions.\n    const localityMatch = item => q && [item.city, item.district].some(value => value && normalizeSearch(value) === q);\n    const localityDifference = Number(localityMatch(b)) - Number(localityMatch(a));\n    if (localityDifference) return localityDifference;\n    if (Boolean(a.networkOnly) !== Boolean(b.networkOnly)) return Number(Boolean(a.networkOnly)) - Number(Boolean(b.networkOnly));\n    const aRating = Number(a.rating) || 0;')
    p.write_text(s)

def update_public_explanations():
    counts=collections.Counter(v.get('review_status','confirmed') for v in REV.values())
    confirmed=counts['confirmed']+counts['limited'];network=counts['chain_confirmation']
    b.simple_page('editorial-policy','Editorial policy','How Cat Groomers Canada assesses provider sources, labels uncertain information and handles corrections.',
        '<p>We assess public provider websites, service menus and provider-linked appointment pages. A business name, customer review, cat-food catalogue or grooming course is not enough to establish a current feline service.</p>'
        '<h2>December 10, 2026 directory review</h2><p>All 931 imported records received a public-source assessment. '+str(confirmed)+' records have a provider statement advertising cat grooming or a limited feline service; '+str(network)+' rely on network-level service information and still need branch confirmation. The other records have unresolved service, identity or booking questions, an explicit service restriction, or a closure notice.</p>'
        '<p>This is a review of published information, not a guarantee of operating status, professional qualifications, appointment availability or grooming outcomes. Imported addresses, telephone numbers, opening hours and ratings have not all been independently reverified. We correct those details when a matching provider source establishes the change.</p>'
        '<h2>What the labels mean</h2><ul><li><strong>Provider advertises cat services:</strong> a provider page explicitly offers feline appointments.</li><li><strong>Limited feline service:</strong> the evidence supports a narrower service, such as nail trimming.</li><li><strong>Network service; confirm this branch:</strong> the brand advertises cat services, but local staffing or availability needs confirmation.</li><li><strong>Unverified or identity questions:</strong> the evidence does not establish a current feline appointment. These records remain accessible for reference and corrections, but are excluded from active search and nearby recommendations.</li></ul>'
        '<h2>Descriptions and service navigation</h2><p>Our summaries explain the published service scope and practical restrictions in our own words. Shared chain policies are identified as shared information. We do not invent branch-specific experience, guarantees, reviews, prices or credentials. Service links within city pages use explicit reviewed feline treatments; a taxi or boarding service is not labelled mobile grooming.</p>'
        '<h2>Corrections</h2><p>Use our <a href="/contact/">contact page</a> to report an error, including the listing URL and a current provider source. We assess public facts separately from a sender’s authority to act for a business.</p>')
    for p in b.OUT.rglob('*.html'):
        if 'listings' in p.relative_to(b.OUT).parts:continue
        s=p.read_text()
        s=s.replace('cat grooming listings across','directory records across').replace('cat grooming listings in','directory records in')
        s=s.replace('cat grooming listings</span>','reviewed directory records</span>').replace('931 Canadian listings','931 reviewed directory records')
        s=re.sub(r'(\d+) groomers ·',r'\1 records ·',s)
        s=s.replace('listings with weekend hours indicated','records with reverified weekend schedules').replace('listings with weekend hours and','records with reverified weekend schedules and')
        s=s.replace('with weekend hours signals','with reverified weekend schedules')
        s=s.replace('High-signal examples from the directory. Confirm current services directly with each provider.','Providers with published feline services. Confirm current intake and appointment availability directly.')
        s=s.replace('Listings marked “Mobile” show evidence such as mobile grooming, house-call grooming, in-home grooming, or business names that clearly indicate a mobile service.','Listings marked “Mobile” have provider information supporting an off-site feline service. Check the description: some visits cover only nails or other limited maintenance, and transport to a salon is different from grooming at home.')
        if p==b.OUT/'index.html':
            s=s.replace('<div id="search-results"','<p class="review-date">Search includes provider-advertised feline services and clearly labelled network options. Unverified records remain on city pages for reference. <a href="/editorial-policy/">Read the review method</a>.</p><div id="search-results"')
        p.write_text(s)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--csv',type=Path,required=True);parser.add_argument('--assets',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--baseline',type=Path,required=True)
    args=parser.parse_args()
    b.CSV_PATH=args.csv.resolve();b.ASSET_SOURCE=args.assets.resolve();b.OUT=args.out.resolve();baseline=args.baseline.resolve()
    if b.OUT==baseline or b.OUT==b.CSV_PATH.parent or baseline.is_relative_to(b.OUT):raise ValueError('Use a separate build output directory')
    b.read_rows=read_rows;b.listing_card=listing_card;b.booking_text=booking_text;b.listing_schema=listing_schema;b.make_listing_pages=make_listing_pages;b.make_city_pages=make_city_pages;b.make_assets=make_assets;b.sort_best=sort_best;b.listing_page_title=listing_page_title
    b.main()
    update_public_explanations()
    planner.enhance(b.OUT,REV)
    sitemap=(b.OUT/'sitemap.html').read_text()
    sitemap=sitemap.replace('</ul></div></section>','<li><a href="/cities/ca-on/">Toronto districts collection</a></li></ul></div></section>')
    (b.OUT/'sitemap.html').write_text(sitemap)
    # Every existing URL stays in the sitemap; do not reset unchanged lastmod dates.
    old=(baseline/'sitemap.xml').read_text()
    for loc in re.findall(r'<loc>(.*?)</loc>',old):
        rel=loc.removeprefix(b.SITE_URL).lstrip('/');rel=(rel+'index.html') if not rel or rel.endswith('/') else rel
        new=b.OUT/rel;prev=baseline/rel
        if not new.exists():raise ValueError('Missing existing URL: '+loc)
        if prev.read_bytes()!=new.read_bytes():
            old=re.sub('(<loc>'+re.escape(loc)+r'</loc><lastmod>)[^<]+',lambda m:m[1]+menu_data.CHECKED,old)
    (b.OUT/'sitemap.xml').write_text(old)
    # Preserve account, crawler and ownership files exactly from the deployed baseline.
    for name in ['ads.txt','robots.txt','CNAME','.nojekyll','BingSiteAuth.xml','google05251ff21e56c321.html','d344a8ddf93a65d4260f8521abc2360199ef167569796d97d858ea3ad9aaecf1.txt']:
        shutil.copy2(baseline/name,b.OUT/name)

if __name__=='__main__':main()
