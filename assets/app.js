
const navToggle = document.querySelector('.nav-toggle');
const nav = document.querySelector('.site-nav');
if (navToggle && nav) {
  navToggle.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', String(open));
  });
}

const search = document.querySelector('#site-search');
const province = document.querySelector('#province-filter');
const mobileOnly = document.querySelector('#mobile-only');
const useLocation = document.querySelector('#use-location');
const clearLocation = document.querySelector('#clear-location');
const radiusFilter = document.querySelector('#radius-filter');
const locationStatus = document.querySelector('#location-status');
const results = document.querySelector('#search-results');
let listings = [];
let userLocation = null;

function setLocationStatus(message) {
  if (locationStatus) locationStatus.textContent = message;
}

function hasCoordinates(item) {
  return Number.isFinite(item.latitude) && Number.isFinite(item.longitude);
}

function distanceKm(from, item) {
  if (!from || !hasCoordinates(item)) return null;
  const earthRadiusKm = 6371;
  const lat1 = from.latitude * Math.PI / 180;
  const lat2 = item.latitude * Math.PI / 180;
  const dLat = (item.latitude - from.latitude) * Math.PI / 180;
  const dLng = (item.longitude - from.longitude) * Math.PI / 180;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2;
  return earthRadiusKm * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatDistance(distance) {
  if (!Number.isFinite(distance)) return '';
  if (distance < 10) return `${distance.toFixed(1)} km away`;
  return `${Math.round(distance)} km away`;
}

function normalizeSearch(value) {
  return value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

function requestUserLocation() {
  if (!navigator.geolocation || !window.isSecureContext) {
    setLocationStatus('Location needs HTTPS. Search by city or postal code until secure browsing is active.');
    return;
  }
  useLocation.disabled = true;
  setLocationStatus('Finding your location...');
  navigator.geolocation.getCurrentPosition(
    position => {
      userLocation = {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
      };
      useLocation.disabled = false;
      clearLocation.hidden = false;
      const radius = radiusFilter?.value || 'all distances';
      setLocationStatus(radius === 'all distances' ? 'Closest first within each price group. Distances use listed locations.' : `Showing cat groomers within ${radius} km.`);
      renderResults();
    },
    () => {
      useLocation.disabled = false;
      setLocationStatus('Location was not shared. Search by city or postal code instead.');
    },
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 }
  );
}

[search, province, mobileOnly, radiusFilter].forEach(control => control?.addEventListener('input', () => {
  if (userLocation) {
    const radius = radiusFilter?.value || 'all distances';
    setLocationStatus(radius === 'all distances' ? 'Closest first within each price group. Distances use listed locations.' : `Showing cat groomers within ${radius} km.`);
  }
  renderResults();
}));
useLocation?.addEventListener('click', requestUserLocation);
clearLocation?.addEventListener('click', () => {
  userLocation = null;
  clearLocation.hidden = true;
  setLocationStatus('Location sorting off.');
  renderResults();
});

// Local comparison tools. No tracking events, network geocoding or remote user state.
(() => {
  const byId = id => document.getElementById(id);
  const root = byId('finder');
  if (!root && !document.querySelector('[data-save]')) return;
  const key = 'ccg.shortlist.v1';
  const selectedKey = 'ccg.openProvider';
  const clean = text => String(text ?? '').replace(/[&<>"']/g, c => ({
    '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
  }[c]));
  const names = {salon:'Salon', home:'In your home', van:'Mobile van'};
  const money = cents => (cents / 100).toLocaleString('en-CA', {style:'currency',currency:'CAD'});
  const date = m => m.date === '2026-12-26' ? 'Dec 26, 2026' : 'Dec 10, 2026';
  const categories = Object.fromEntries(Array.from(byId('pl-service')?.options||[]).filter(o=>o.value).map(o=>[o.value,o.textContent]));
  const place = x => [x.district,x.city,x.province].filter(Boolean).map(clean).join(', ');
  const link = (url,label) => '<a href="'+clean(url)+'" rel="nofollow noopener">'+clean(label)+'</a>';
  const price = o => {
    if (o.amount == null) return 'Quote needed';
    const suffix = {from:'+',range:'–$'+o.upper,estimate:' estimate',hour:'/hour',listed:''};
    return '$'+(Number.isInteger(o.amount)?o.amount:o.amount.toFixed(2))+suffix[o.kind];
  };
  const offerList = offers => '<dl class="pl-rates">'+offers.map(o =>
    '<div><dt>'+clean(o.title)+'</dt><dd>'+price(o)+'</dd></div>').join('')+'</dl>';
  const settings = (m,offers) => [...new Set([m.setting,...offers.map(o=>o.setting)].filter(Boolean))].map(k=>names[k]).join(' / ')||'Setting unconfirmed';
  const booking = m => m.book ? link(m.book,m.label) : '';
  const policy = x => [x.networkOnly?'Confirm this branch offers cat grooming.':'',x.restricted?'Intake restricted. Check eligibility.':'', x.menu.policy].filter(Boolean).join(' ');
  const source = m => link(m.source,'Provider information')+' · '+date(m);
  const saveButton = x => '<button type="button" class="pl-save" data-save="'+x.id+'" aria-pressed="false">Save to compare</button>';
  let saved = [], persistent=true, limit=6, index=new Map(), pending='', ready=false;
  try {
    const ids=JSON.parse(localStorage.getItem(key)||'[]');
    if (Array.isArray(ids)) saved=[...new Set(ids.filter(id=>typeof id==='string' && /^\d+$/.test(id)))].slice(0,3);
  } catch { persistent=false; }
  function sync() {
    document.querySelectorAll('[data-save]').forEach(b=>{
      const active=saved.includes(b.dataset.save);
      b.setAttribute('aria-pressed',String(active));
      b.textContent=active?'Saved ✓ · Remove':'Save to compare';
      const name=index.get(b.dataset.save)?.name || b.closest('article')?.querySelector('h3')?.textContent || document.querySelector('h1')?.textContent;
      b.setAttribute('aria-label', b.textContent+' — '+name);
    });
    document.querySelectorAll('[data-prepare]').forEach(b=>{
      b.setAttribute('aria-label','Prepare request for '+index.get(b.dataset.prepare)?.name);
    });
    document.querySelectorAll('.pl-count').forEach(a=>a.textContent='Shortlist ('+saved.length+')');
    if (!persistent && byId('pl-storage')) byId('pl-storage').textContent='Storage is unavailable. Saved profiles will last only on this page.';
  }
  function inform(button,msg) {
    let status=button.parentElement.querySelector('.pl-message');
    if (!status) {
      status=document.createElement('span'); status.className='pl-message'; status.setAttribute('role','status');
      button.parentElement.append(status);
    }
    status.textContent=msg;
  }
  function showSection(id) {
    const section=byId(id);
    if (!section) return;
    if (section.closest('#local-tool')) byId('local-tool').open=true;
    if (section.tagName==='DETAILS') section.open=true;
    section.scrollIntoView({block:'start',behavior:'instant'});
    (section.tagName==='DETAILS'?section.querySelector('summary'):section).focus({preventScroll:true});
  }
  function compare() {
    sync();
    if (!root || !ready) return;
    const rows=saved.map(id=>index.get(id)).filter(Boolean);
    const col=(label,fn) => '<tr><th scope="row">'+label+'</th>'+rows.map(x=>'<td>'+fn(x)+'</td>').join('')+'</tr>';
    byId('pl-swipe').hidden=rows.length<2;
    const categoriesUsed=Object.keys(categories).filter(k=>rows.some(x=>x.menu.offers.some(o=>o.service===k)));
    const rates=categoriesUsed.map(k=>col(categories[k],x=>{
      const matched=x.menu.offers.filter(o=>o.service===k);
      return matched.length?offerList(matched):'Service unconfirmed';
    })).join('');
    byId('pl-saved').innerHTML=rows.length?
      '<div class="pl-scroll" role="region" tabindex="0" aria-label="Saved groomers, scroll sideways to compare"><table><caption>Saved groomers · CAD</caption><thead><tr><th scope="col">Compare</th>'+
      rows.map(x=>'<th scope="col"><a href="'+clean(x.url)+'">'+clean(x.name)+'</a><br>'+place(x)+'</th>').join('')+'</tr></thead><tbody>'+
      col('Service evidence',x=>clean(x.evidenceStatus)+' '+clean(policy(x)))+
      col('Setting',x=>clean(settings(x.menu,x.menu.offers))+(x.menu.catOnly?' · Cat-only salon':'')+'<br>'+clean(x.menu.handling||'Handling approach unconfirmed'))+
      rates+col('Service notes',x=>clean(x.services)+(x.menu.offers.length?'':'<br>Quote needed'))+
      col('Tax and extras',x=>clean([x.menu.tax||'Tax treatment unlisted',x.menu.extras].filter(Boolean).join('. ')))+
      col('Visit notes',x=>clean(x.menu.note||x.description))+
      col('Source and booking',x=>source(x.menu)+'<br>'+booking(x.menu))+
      col('Actions',x=>'<button type="button" class="pl-link" data-prepare="'+x.id+'">Prepare request</button><br>'+saveButton(x))+
      '</tbody></table></div><button type="button" class="pl-link" id="pl-remove-all">Clear shortlist</button>':
      '<p>Use “Save to compare” on a result or profile. You’ll see service limits, fees and booking options together.</p>';
    sync();
  }
  function persist() {
    try { if (saved.length) localStorage.setItem(key,JSON.stringify(saved)); else localStorage.removeItem(key); }
    catch { persistent=false; }
    compare();
  }
  document.addEventListener('click',event=>{
    const b=event.target.closest('button,a');
    if (!b) return;
    if (b.dataset.plan) {
      if (root) {event.preventDefault();prepare(b.dataset.plan);return;}
      try {sessionStorage.setItem(selectedKey,b.dataset.plan);} catch {}
    }
    if (b.hasAttribute('data-save')) {
      const id=b.dataset.save;
      const active=saved.includes(id);
      if (!active && saved.length===3) {
        inform(b,'Three saved. Remove one to add another.');return;
      }
      saved=active?saved.filter(k=>k!==id):[...saved,id];
      const inside=!!b.closest('#pl-saved');
      persist();
      if (inside) {byId('shortlist').focus();byId('pl-feedback').textContent='Removed. '+saved.length+' saved.';}
      else inform(b,persistent?(active?'Removed from shortlist.':'Added to shortlist.'):'Storage disabled. Changes apply to this page only.');
    }
    if (b.id==='pl-remove-all') {saved=[];persist();byId('shortlist').focus();byId('pl-feedback').textContent='Shortlist cleared.';}
    if (b.dataset.prepare) prepare(b.dataset.prepare);
    if (b.hash && ['#finder','#shortlist','#checklist'].includes(b.hash) && b.pathname===location.pathname && root) {
      if (byId('local-tool')) byId('local-tool').open=true;
      if (b.hash==='#checklist') byId('checklist').open=true;
    }
  });
  window.addEventListener('storage',e=>{
    if (e.key!==key && e.key!==null) return;
    try {const ids=JSON.parse(e.newValue||'[]');saved=Array.isArray(ids)?ids.filter(id=>typeof id==='string'&&/^\d+$/.test(id)).slice(0,3):[];} catch {saved=[];}
    compare();
  });
  sync();
  if (!root) return;
  const val=id=>byId('pl-'+id).value;
  const service=byId('pl-service'), setting=byId('pl-setting'), budget=byId('pl-budget');
  const status=byId('pl-state'), city=root.dataset.city, mode=root.dataset.mode;
  status.textContent='Loading directory…';
  function report(message) {
    status.textContent=message;
    if (mode==='home') byId('pl-preview').textContent=message;
  }
  const allowed = (o,cap) => o.amount!=null && o.kind!=='hour' && o.amount<=cap;
  function card({x,offers,distance},unknown) {
    const m=x.menu;
    const tags=[x.evidenceStatus,settings(m,offers),m.catOnly?'Cat-only salon':'',distance!=null?formatDistance(distance):''].filter(Boolean);
    const quote=unknown && !offers.length?'<p><strong>Quote needed</strong> · '+clean(x.services)+'</p>':'';
    const fees=offers.some(o=>o.amount!=null)?'<p class="pl-fine">'+clean([m.tax,m.extras].filter(Boolean).join('. '))+'</p>':'';
    return '<article class="pl-card" data-record="'+x.id+'"><div class="pl-kicker">'+place(x)+'</div><h3><a href="'+clean(x.url)+'">'+clean(x.name)+'</a></h3>'+
      '<div class="pl-tags">'+tags.map(t=>'<span>'+clean(t)+'</span>').join('')+'</div>'+
      (policy(x)?'<p class="pl-alert">'+clean(policy(x))+'</p>':'')+
      quote+(offers.length?offerList(offers):'')+
      '<p>'+clean(m.note||x.description)+'</p>'+(m.handling?'<p>'+clean(m.handling)+'</p>':'')+
      fees+
      '<p class="pl-fine">'+source(m)+'</p><div class="pl-actions">'+booking(m)+'<a href="'+clean(x.url)+'">Full profile</a></div>'+
      '<div class="pl-actions">'+saveButton(x)+'<button class="pl-link" type="button" data-prepare="'+x.id+'">Prepare request</button></div></article>';
  }
  function render() {
    if (!ready) return;
    const q=normalizeSearch(search.value), postal=q.replace(/ /g,'');
    const isPostal=/^[a-z]\d[a-z](?:\d[a-z]\d)?$/.test(postal);
    const exactCity=listings.some(x=>[x.city,x.district].some(n=>n && normalizeSearch(n)===q));
    const selected=service.value, where=setting.value, cats=byId('pl-cats').checked, calm=byId('pl-calm').checked;
    const cap=budget.value===''?Infinity:Number(budget.value);
    const radius=radiusFilter?.value?Number(radiusFilter.value):null;
    if (!budget.validity.valid) {
      report('Enter a budget between $0 and $100,000, using up to two decimal places.');results.replaceChildren();return;
    }
    if (!q&&!selected&&!where&&!cats&&!calm&&cap===Infinity&&!userLocation&&!province?.value&&!mobileOnly?.checked&&mode==='home') {
      report('Choose a service or enter a location to start.');results.replaceChildren();return;
    }
    const priced=[], unknown=[], branches=[];
    for (const x of listings) {
      const m=x.menu, distance=distanceKm(userLocation,x);
      if (province?.value && province.value!==x.province) continue;
      if (userLocation && radius && (distance==null||distance>radius)) continue;
      if (isPostal) {
        if (!(x.postalCode||'').toLowerCase().replace(/ /g,'').startsWith(postal)) continue;
      } else if (exactCity) {
        if (![x.city,x.district].some(n=>n && normalizeSearch(n)===q)) continue;
      } else if (q && !normalizeSearch([x.city,x.district,x.province,x.name,x.address,x.services].join(' ')).includes(q)) continue;
      if (mobileOnly?.checked && x.mobile!=='Mobile') continue;
      if (cats&&!m.catOnly || calm&&!m.handling) continue;
      const matches=o=>(!selected||o.service===selected)&&(!where||o.setting===where)&&(!mobileOnly?.checked||o.setting!=='salon');
      const offers=m.offers.filter(matches);
      if (selected&&!offers.length || where&&!offers.length&&m.setting!==where) continue;
      if (x.networkOnly) {branches.push({x,offers:[],distance});continue;}
      const within=offers.filter(o=>allowed(o,cap));
      const unrated=offers.filter(o=>o.amount==null||o.kind==='hour');
      if (within.length) priced.push({x,offers:within,distance});
      if (unrated.length||!offers.length) unknown.push({x,offers:unrated,distance});
    }
    const sort=(a,b)=>userLocation&&a.distance!==b.distance?(a.distance??Infinity)-(b.distance??Infinity):
      Number(a.x.restricted)-Number(b.x.restricted)||a.x.name.localeCompare(b.x.name);
    priced.sort((a,b)=>selected&&!userLocation?Number(a.x.restricted)-Number(b.x.restricted)||Math.min(...a.offers.map(o=>o.amount))-Math.min(...b.offers.map(o=>o.amount))||sort(a,b):sort(a,b));
    unknown.sort(sort);branches.sort(sort);
    const count=new Set([...priced,...unknown,...branches].map(r=>r.x.id)).size;
    report(count?count+' '+(count===1?'provider':'providers')+' · '+priced.length+' with comparable menu prices'+(cap<Infinity?' starting at or below '+money(Math.round(cap*100)):'')+'.':
      'No matches for this combination. Try another service, a city or the first three characters of a postal code.');
    const group=(heading,list,other=false)=>{
      if (!list.length) return '';
      const summary=heading+' ('+list.length+')';
      const cards='<div class="pl-grid">'+list.slice(0,limit).map(r=>card(r,other)).join('')+'</div>';
      if (other && !q && !selected && !where && !cats && !calm && !userLocation && mode==='prices' && limit===6)
        return '<details class="pl-group"><summary>'+summary+'</summary>'+cards+'</details>';
      return '<section class="pl-group"><h3>'+summary+'</h3>'+cards+'</section>';
    };
    results.innerHTML=group(cap===Infinity?'Published menu prices':'Menu prices starting within budget',priced)+
      group('Quote needed or billed by time'+(cap<Infinity?' · outside budget comparison':''),unknown,true)+
      group('Confirm cat service at this branch · no local price verified',branches,true)+
      ([priced,unknown,branches].some(a=>a.length>limit)?'<button type="button" class="button secondary" id="pl-more">Show more results</button>':'')+
      (count?'<button class="pl-link" type="button" id="pl-back">Back to filters</button>':'');
    sync();
  }
  mobileOnly?.addEventListener('input',()=>{
    if (mobileOnly.checked && setting.value==='salon') {setting.value='';render();}
  });
  setting.addEventListener('input',()=>{
    if (setting.value==='salon' && mobileOnly) mobileOnly.checked=false;
  });
  window.renderResults=()=>{limit=6;render();};
  byId('pl-show').addEventListener('click',()=>{render();showSection('pl-results');});
  for (const el of [service,setting,budget,byId('pl-cats'),byId('pl-calm')]) el.addEventListener('input',()=>{limit=6;render();});
  search.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();byId('pl-show').click();}});
  results.addEventListener('click',e=>{
    if (e.target.id==='pl-back') {search.scrollIntoView({block:'center',behavior:'instant'});search.focus({preventScroll:true});}
    if (e.target.id==='pl-more') {
      const firstNew=limit;limit+=6;render();
      const next=Array.from(results.querySelectorAll('.pl-group')).map(g=>g.querySelectorAll('h3 a')[firstNew]).find(Boolean);
      next?.focus();
    }
  });
  byId('pl-reset').addEventListener('click',()=>{
    search.value=city;service.value='';setting.value='';budget.value='';
    byId('pl-cats').checked=false;byId('pl-calm').checked=false;
    if (province) province.value='';
    if (mobileOnly) mobileOnly.checked=false;
    if (radiusFilter) radiusFilter.value='50';
    if (clearLocation) clearLocation.click();
    limit=6;render();search.focus();
  });
  const fields=['base','extra','tax','credit'].map(x=>byId('pl-'+x));
  const provider=byId('pl-provider');
  const brief=byId('pl-brief');
  const selectedLabel=id=>byId('pl-'+id).selectedOptions[0].textContent;
  const cents=field=>field.value===''?null:Math.round(field.valueAsNumber*100);
  function calculate() {
    const [base,extra,tax,credit]=fields.map(cents);
    if (fields.some(field=>!field.validity.valid)) return 'Check the amounts. Use non-negative CAD values with up to two decimal places.';
    if (base==null||extra==null||tax==null) return 'Total pending. Enter the quote, extras and tax to calculate it.';
    const total=base+extra+tax;
    if (credit==null) return 'Total '+money(total)+'. Enter the credited deposit or 0 to work out the balance.';
    if (credit>total) return 'The credit exceeds the total. Confirm the deposit before calculating a balance.';
    return 'Total '+money(total)+' CAD · Balance after credit '+money(total-credit)+' CAD';
  }
  function updateBrief() {
    const x=index.get(provider.value), m=x?.menu;
    const advice=x?[x.name,policy(x),m.note||x.description,m.handling,m.tax,m.extras].filter(Boolean).join(' — '):'';
    byId('pl-advice').textContent=advice;
    const total=calculate();
    byId('pl-total').textContent=total;
    const requested=val('want');
    const line=fields.map((f,i)=>['Service','Extras/travel','Tax to add','Credited deposit'][i]+' '+(f.value===''||!f.validity.valid?'unconfirmed':money(cents(f)))).join(' · ');
    const text=[
      x?'For '+x.name+' · '+[x.district,x.city,x.province].filter(Boolean).join(', '):'Cat grooming enquiry',
      selectedLabel('visit')+' · '+selectedLabel('want')+' · Coat '+(val('coat')?selectedLabel('coat'):'to discuss'),
      val('notes').trim(),
      x?.restricted?'Your intake is restricted. Can you confirm whether this visit is eligible?':'Are you taking cat appointments for this service? Is an assessment needed first?',
      requested && x && !m.offers.some(o=>o.service===requested)?'This service is unconfirmed here. Do you offer it for cats?':'',
      'What is included, how long should I allow and what time should I collect my cat?',
      'How do you handle a nervous cat? When would you pause or stop, and what would I owe?',
      'Which carrier and vaccination records should I bring? Are there coat, age or handling limits?',
      !x || x.mobile==='Mobile'?'For a mobile visit, is my area covered? Is the appointment inside my home or a van? What space, parking, water or power do you need?':'',
      'What is the total with tax, matting, handling and travel? Is any deposit credited? What are the cancellation and rescheduling terms?',
      x?'Provider notes to confirm — '+advice:'',
      'Quote worksheet (CAD)',line,total,
      val('policy').trim()?'Agreed time or policy — '+val('policy').trim():'Appointment and cancellation terms to confirm.'
    ].filter(Boolean);
    brief.textContent=text.join('\n\n');
    byId('pl-copied').textContent='';
  }
  function resetQuote() {
    fields.forEach(f=>f.value='');byId('pl-policy').value='';updateBrief();
  }
  function prepare(id) {
    if (!ready) {pending=id;return;}
    if (provider.value!==id) {provider.value=id;byId('pl-want').value=service.value;resetQuote();}
    if (service.value && service.value!==val('want')) {
      byId('pl-want').value=service.value;resetQuote();
    }
    updateBrief();showSection('checklist');provider.focus({preventScroll:true});
  }
  provider.addEventListener('change',resetQuote);
  byId('pl-want').addEventListener('change',resetQuote);
  byId('pl-coat').addEventListener('change',resetQuote);
  byId('checklist').addEventListener('input',updateBrief);
  byId('pl-clear').addEventListener('click',()=>{
    for (const el of byId('checklist').querySelectorAll('input,textarea,select')) {
      if (el.tagName==='SELECT') el.selectedIndex=0;else el.value='';
    }
    updateBrief();provider.focus();
  });
  byId('pl-copy').addEventListener('click',async()=>{
    try {
      await navigator.clipboard.writeText(brief.textContent);
      byId('pl-copied').textContent='Copied. You can paste the request wherever you choose.';
    } catch {
      const range=document.createRange();range.selectNodeContents(brief);
      const sel=window.getSelection();sel.removeAllRanges();sel.addRange(range);
      byId('pl-copied').textContent='Copy is unavailable. The request is selected for manual copying.';
    }
  });
  byId('pl-paper').addEventListener('click',()=>{
    document.body.classList.add('pl-printing');window.print();
  });
  window.addEventListener('afterprint',()=>document.body.classList.remove('pl-printing'));
  function openHash() {
    const id=location.hash.slice(1);
    if (['checklist','shortlist','finder'].includes(id)) showSection(id);
  }
  window.addEventListener('hashchange',openHash);
  updateBrief();
  async function load() {
    try {
      const response=await fetch('/data/listings.json');
      if (!response.ok) throw Error('Directory unavailable');
      listings=await response.json();
      index=new Map(listings.map(x=>[x.id,x]));
      saved=saved.filter(id=>index.has(id));
      const params=new URLSearchParams(location.search);
      if (mode==='home'&&params.has('q')) search.value=params.get('q');
      const label=x=>x.name+' — '+[x.district,x.city,x.province].filter(Boolean).join(', ');
      const labels=new Map();
      listings.forEach(x=>labels.set(label(x),(labels.get(label(x))||0)+1));
      for (const x of [...listings].sort((a,b)=>a.name.localeCompare(b.name))) {
        provider.add(new Option(label(x)+(labels.get(label(x))>1?' · '+(x.address||x.id):''),x.id));
      }
      ready=true;render();compare();
      if (location.hash==='#checklist') {
        try {pending=pending||sessionStorage.getItem(selectedKey);sessionStorage.removeItem(selectedKey);} catch {}
      }
      if (pending && index.has(pending)) prepare(pending);else openHash();
    } catch (err) {
      report('Directory data could not load. Browse the city listings or use the general checklist.');
    }
  }
  load();
})();
