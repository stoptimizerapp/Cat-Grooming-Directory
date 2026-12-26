#!/usr/bin/env python3
"""Check URL continuity and the reviewed release against an untouched baseline."""
from html.parser import HTMLParser
from verify_planner import audit
from pathlib import Path
from urllib.parse import urlsplit,unquote
import argparse,collections,json,re,xml.etree.ElementTree as ET

class Page(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True);self.ids=[];self.links=[];self.canonical=[];self.robots=[];self.titles=[];self.h1=0;self.ld=[];self.scripts=[];self._title=False;self._json=False;self.buf='';self.feed(text)
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if d.get('id'):self.ids.append(d['id'])
        if tag=='a' and d.get('href'):self.links.append(d['href'])
        if tag=='link' and d.get('rel')=='canonical':self.canonical.append(d.get('href'))
        if tag=='meta' and d.get('name')=='robots':self.robots.append(d.get('content'))
        if tag=='title':self._title=True;self.buf=''
        if tag=='h1':self.h1+=1
        if tag=='script':
            self.scripts.append(d.get('src','inline'))
            if d.get('type')=='application/ld+json':self._json=True;self.buf=''
    def handle_data(self,data):
        if self._title or self._json:self.buf+=data
    def handle_endtag(self,tag):
        if tag=='title' and self._title:self.titles.append(self.buf);self._title=False
        if tag=='script' and self._json:self.ld.append(json.loads(self.buf));self._json=False

def main():
    ap=argparse.ArgumentParser();ap.add_argument('site',type=Path);ap.add_argument('baseline',type=Path);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args()
    old={str(p.relative_to(a.baseline)):p for p in a.baseline.rglob('*.html') if '.git' not in p.parts}
    new={str(p.relative_to(a.site)):p for p in a.site.rglob('*.html') if '.git' not in p.parts}
    errors=[];changes=[];pages={};canonical_changes=[];indexing_changes=[]
    if set(old)!=set(new):errors.append({'route_difference':sorted(set(old)^set(new))})
    for name,path in new.items():
        text=path.read_text();parsed=Page(text);pages[name]=parsed
        if name.startswith('google'):continue
        before=Page(old[name].read_text())
        if parsed.canonical!=before.canonical:canonical_changes.append(name)
        if parsed.robots!=before.robots:indexing_changes.append(name)
        if len(parsed.canonical)!=1 or len(parsed.titles)!=1 or parsed.h1!=1:errors.append([name,'heading/title/canonical count'])
        if len(parsed.ids)!=len(set(parsed.ids)):errors.append([name,'duplicate element id'])
        if text!=old[name].read_text():changes.append(name)
        if parsed.scripts!=before.scripts:errors.append([name,'script loaders changed'])
    if canonical_changes:errors.append({'canonical_changes':canonical_changes})
    if indexing_changes:errors.append({'indexing_changes':indexing_changes})
    for name,parsed in pages.items():
        for href in parsed.links:
            u=urlsplit(href)
            if u.scheme or u.netloc:continue
            target=u.path.lstrip('/') if u.path.startswith('/') else str((Path(name).parent/u.path)) if u.path else name
            if not target or target.endswith('/'):target+='index.html'
            file=a.site/target
            if not file.is_file():errors.append([name,'missing target',href]);continue
            if u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:errors.append([name,'missing fragment',href])
    def urls(root):return [e.text for e in ET.parse(root/'sitemap.xml').getroot().iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    def stamps(root):
        return {el.findtext('{*}loc'):el.findtext('{*}lastmod') for el in
                ET.parse(root/'sitemap.xml').getroot().findall('{*}url')}
    previous=stamps(a.baseline)
    for loc,stamp in stamps(a.site).items():
        rel=urlsplit(loc).path.lstrip('/')
        if not rel or rel.endswith('/'):rel+='index.html'
        if rel not in changes and previous.get(loc)!=stamp:
            errors.append('Unchanged page timestamp modified '+loc)
    oldurls=urls(a.baseline);newurls=urls(a.site)
    if set(oldurls)!=set(newurls) or len(newurls)!=len(set(newurls)):errors.append('Sitemap URL inventory changed or duplicated')
    for name in ['robots.txt','CNAME','ads.txt','.nojekyll','BingSiteAuth.xml','google05251ff21e56c321.html']:
        if (a.site/name).read_bytes()!=(a.baseline/name).read_bytes():errors.append('Protected file changed: '+name)
    data=json.loads((a.site/'data/listings.json').read_text());before=json.loads((a.baseline/'data/listings.json').read_text())
    ed=json.loads((Path(__file__).parent/'editorial-20261210.json').read_text())['records']
    excluded={id for id,v in ed.items() if v.get('exclude_active')}
    profile_urls={'/'+name.removesuffix('index.html') for name in pages if name.startswith('listings/')}
    expected={url for url in profile_urls if url.rstrip('/').rsplit('-',1)[1] not in excluded}
    if {x['url'] for x in data}!=expected:errors.append('Unexpected search listing URL change')
    # The preserved legacy slugs identify all 35 corrections, including held profiles.
    corrected=[{'url':url} for url in profile_urls if re.search(r'-ca-on-\d+/$',url)]
    active_corrected=[x for x in data if x.get('district')]
    if len(corrected)!=35 or any(x['city']!='Toronto' for x in active_corrected):errors.append('Toronto classification incomplete')
    if {x['url'] for x in active_corrected}!={x['url'] for x in corrected if x['url'].rstrip('/').rsplit('-',1)[1] not in excluded}:errors.append('Active Toronto district inventory incorrect')
    if any(x['city']=='CA' for x in data):errors.append('Invalid CA city remains')
    for x in corrected:
        p=pages[x['url'].lstrip('/')+'index.html'];business=next(s for s in p.ld if s.get('@type')=='LocalBusiness')
        if business.get('address') and business['address']['addressLocality']!='Toronto':errors.append('Incorrect geographic schema: '+x['url'])
    for id,v in ed.items():
        matches=[{'url':'/'+name.removesuffix('index.html')} for name in pages if name.startswith('listings/') and name.endswith('-'+id+'/index.html')]
        if len(matches)!=1:errors.append('Missing reviewed id '+id);continue
        text=(a.site/(matches[0]['url'].lstrip('/')+'index.html')).read_text()
        if 'cat groomers near me' in v['description'].lower():errors.append('Keyword filler in reviewed description '+id)
        if 'Manually reviewed December 10, 2026' not in text:errors.append('Review date missing '+id)
        if 'How this listing can help your search' in text:errors.append('Old generic reviewed section '+id)
        if v.get('exclude_active') and v.get('services'):errors.append('Unverified profile retains service claims '+id)
        if v.get('review_status')=='chain_confirmation' and v.get('groups'):errors.append('Network-only claim used in service filters '+id)
        if v.get('accepting_new') is False and 'review-notice' not in text:errors.append('Intake restriction missing '+id)
        if not v.get('waitlist_url') and 'New clients may join the waitlist' in text:errors.append('Invented waitlist '+id)
        if v.get('review_status') in ['confirmed','limited','chain_confirmation'] and not v['sources']:errors.append('Service assertion without source '+id)
    if len(ed)!=931:errors.append('Full profile coverage incomplete')
    descriptions=[v['description'] for v in ed.values()]
    if len(descriptions)!=len(set(descriptions)):errors.append('Duplicate reviewed descriptions')
    mt=(a.site/'cities/montreal-qc/index.html').read_text()
    if 'lang="fr-CA"' not in mt or 'id="francais"' not in mt:errors.append('French section missing')
    for slug in ['surrey-bc','calgary-ab','mississauga-on','edmonton-ab','montreal-qc']:
        s=(a.site/'cities'/slug/'index.html').read_text()
        if 'Browse reviewed services' not in s:errors.append('Service navigation absent '+slug)
    coverage=audit(a.site,data,ed,errors)
    report={'finder':coverage,'html_files':len(new),'listing_urls':sum(name.startswith('listings/') for name in new),'search_records':len(data),'excluded_active_ids':sorted(excluded),'sitemap_urls':len(newurls),'changed_html':len(changes),'canonical_changes':canonical_changes,'robots_meta_changes':indexing_changes,'removed_or_added_html_routes':sorted(set(old)^set(new)),'reviewed_descriptions':len(ed),'geographic_corrections':len(corrected),'errors':errors,'changed_pages':changes}
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='changed_pages'},indent=2))
    raise SystemExit(bool(errors))

if __name__=='__main__':main()
