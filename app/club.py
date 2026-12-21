"""Public hunting tables, exact map UIDs and on-demand TMX previews."""
from diagnostics import trace
import re,io,os,json,time
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from services import exchange,get,player_url
BASE='https://kackiestkacky.com/hunting/editions/'
def number(name):
    m=re.search(r'#\s*([-−–—]?)\s*([0-9]+)\s*$',name)
    return ('-' if m[1] else '')+m[2] if m else None

def param(href,key):
    return parse_qs(urlsplit(href).query).get(key,[''])[0]

def catalog(rows):
    out={}
    for cells,links in rows:
        for href,label in links:
            uid=param(href,'uid')
            n=number(label)
            if n is None or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',uid):
                continue
            if len(cells)==1:
                if uid in out and out[uid]['status'].startswith('Rank #'):
                    continue
                status='Unfinished'
            elif len(cells)==3:
                rank=re.sub(r'[,\s]','',cells[-1]).lstrip('#')
                if not rank.isdecimal() or int(rank)<1:
                    continue
                status='Rank #'+rank+'  /  '+cells[0].strip()
            else:
                continue
            out[uid]=dict(uid=uid,n=n,name=' '.join(label.split()),status=status)
    if not out:
        raise ValueError('No hunting maps returned for this player.')
    return out

def merge(data,rows):
    for cells,links in rows:
        if len(cells)!=5 or not links:
            continue
        uid=param(links[0][0],'uid')
        if uid in data and data[uid]['n']==number(cells[0]):
            data[uid].update(wr=cells[2],holder=cells[3],count=cells[4],author=cells[1])
    return data

def personal(rows,pid):
    for cells,links in rows:
        if len(cells)==4 and any(param(h,'pid')==pid for h,_ in links):
            val=cells[3].strip().replace(',','')
            if val.isdigit():
                return int(val)
    return None

# Kacky loads these independently. A link in #missing can appear while
# #history is still displaying its initial loading placeholder.
PROFILE_READY = r"""() => ['history','missing'].every(id => {
    const table=document.getElementById(id)
    if(!table || !table.tBodies.length) return false
    const body=table.tBodies[0]
    if(body.querySelector('a[href*="uid="]')) return true
    return /^(no data available in table|no matching records found|no records found)$/i.test(body.innerText.trim())
})"""

def profile_rows(page):
    try:
        page.wait_for_function(PROFILE_READY,timeout=30000,polling=150)
    except Exception as exc:
        trace.error('profile_wait',exc)
        raise ValueError('Kacky history or missing maps did not load. Check Open profile and retry.') from exc
    rows=page.locator('#history tbody tr, #missing tbody tr').evaluate_all("""rows=>rows.map(r=>[
        Array.from(r.cells,c=>c.innerText.trim()),
        Array.from(r.querySelectorAll('a[href*="uid="]'),a=>[a.href,a.innerText.trim()])])""")
    return rows

def checked_profile(rows):
    data=catalog(rows)
    # Every linked map must parse, including negative numbers and grouped no-fins.
    for cells,links in rows:
        for href,label in links:
            row=data.get(param(href,'uid'))
            if not row or row['n']!=number(label) or (len(cells)==3 and row['status']=='Unfinished'):
                raise ValueError('Incomplete Kacky profile. Kept previous results. Try Refresh.')
    return data

# Scroll headers can look like DataTables but have no pagination metadata.
EXPAND_TABLES = """() => {
    const jq=window.jQuery
    const api=jq?.fn?.dataTable
    if(typeof api?.isDataTable !== 'function') return
    for(const el of document.querySelectorAll('table')){
        if(!el.tBodies.length || !api.isDataTable(el)) continue
        const t=jq(el).DataTable?.()
        const info=t?.page?.info?.()
        if(info?.pages > 1 && !info.serverSide && typeof t.page.len === 'function'){
            t.page.len(-1).draw(false)
        }
    }
}"""

def table(page,url,all_rows=False):
    try:
        res=page.goto(url,wait_until='domcontentloaded',timeout=30000)
    except Exception as exc:
        trace.error('hunting_navigation',exc)
        raise ValueError('Cannot reach Kacky Hunting. Check Open profile and retry.') from exc
    trace.event('hunting_page',page=urlsplit(url).path.split('/')[-1],status=res.status if res else None)
    if res and res.status>=400:
        raise ValueError(f'Kacky Hunting returned HTTP {res.status}. Try again later.')
    if urlsplit(url).path.endswith('/players.php'):
        return profile_rows(page)
    page.locator('tbody a').first.wait_for(state='attached',timeout=30000)
    selectors=page.locator('select:has(option[value="-1"])')
    if selectors.count():
        for i in range(selectors.count()):
            selector=selectors.nth(i)
            if selector.is_visible():
                selector.select_option(value='-1',timeout=8000)
        page.wait_for_timeout(450)
    elif all_rows:
        page.wait_for_timeout(350)
    page.evaluate(EXPAND_TABLES)
    return page.locator('tbody tr').evaluate_all("""rows=>rows.map(r=>[
        Array.from(r.cells,c=>c.innerText.trim()),
        Array.from(r.querySelectorAll('a[href]'),a=>[a.href,a.innerText.trim()])])""")

def edge(fn):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise ValueError('Select Kacky support in SplitForever setup and reinstall.')
    with sync_playwright() as playwright:
        try:
            browser=playwright.chromium.launch(channel='msedge',headless=True)
        except Exception as exc:
            trace.error('edge_start',exc)
            raise ValueError('Could not start Microsoft Edge. Check Edge and rerun setup with Kacky support.') from exc
        try:
            page=browser.new_page()
            page.route('**/*',lambda r:r.abort() if r.request.resource_type in ('image','media','font') else r.continue_())
            return fn(page)
        finally:
            browser.close()

def fetch(pid):
    url=player_url(pid)
    def read(page):
        data=checked_profile(table(page,url))
        try:
            merge(data,table(page,BASE+'records.php?edition=0',True))
        except Exception as exc:
            trace.error('hunting_records',exc)
        return data
    return edge(read)

def profile_summary(data):
    missing=sum(row['status']=='Unfinished' for row in data.values())
    return f'{len(data)-missing} finished  •  {missing} unfinished  •  {len(data)} maps'

def visits(token):
    pid,uid=token
    if not re.fullmatch('[0-9]{1,10}',pid) or not re.fullmatch('[A-Za-z0-9_-]{1,64}',uid):
        raise ValueError('Invalid profile or map')
    rows=edge(lambda p: table(p,BASE+'maps.php?uid='+uid,True))
    return personal(rows,pid)

def preview(uid):
    from PIL import Image,ImageOps
    _,url=exchange(uid)
    data=get(url)
    with Image.open(io.BytesIO(data)) as im:
        if im.width*im.height>16000000:
            raise ValueError('Image too large')
        buf=io.BytesIO()
        ImageOps.pad(im.convert('RGB'),(264,139),color='#101923').save(buf,'PNG')
        return buf.getvalue()

def filtered(data,stars,mode,query):
    query=query.strip().casefold()
    rows=[r for r in data.values() if (mode=='All' or
        (mode=='Missing' and r['status']=='Unfinished') or
        (mode=='Favorites' and r['uid'] in stars))
        and (not query or query in (r['name']+' '+r.get('author','')).casefold())]
    return sorted(rows,key=lambda r:(abs(int(r['n'])),r['n'].startswith('-')))

def cache_path(home,pid):
    player_url(pid)
    return home/('hunting-'+pid+'.json')

def persist(home,pid,data):
    dst=cache_path(home,pid)
    tmp=dst.with_suffix('.tmp')
    tmp.write_text(json.dumps({'time':time.time(),'maps':data}),encoding='utf8')
    tmp.replace(dst)

def restore(home,pid):
    try:
        saved=json.loads(cache_path(home,pid).read_text(encoding='utf8'))
        return saved['maps'],time.strftime('%d %b %H:%M',time.localtime(saved['time']))
    except (OSError,ValueError,KeyError,TypeError):
        return {},''

def edition_records(editions):
    """Read only requested editions. Link by exact UID, never by number ranges."""
    def read(page):
        result={}
        for edition in editions:
            if type(edition)!=int or not 1<=edition<=99:
                raise ValueError('Invalid edition')
            rows=table(page,BASE+'records.php?edition='+str(edition),True)
            records={}
            for cells,links in rows:
                if len(cells)==5 and links and number(cells[0]) is not None:
                    uid=param(links[0][0],'uid')
                    if uid:
                        records[uid]=(number(cells[0]),cells[4])
            if not records:
                raise ValueError(f'No records for KK {edition}. Check the edition or try again.')
            result[edition]=records
        return result
    return edge(read)

def official_number(title):
    from core import clean
    title=clean(title)
    if re.fullmatch(r'Kackiest\s+Kacky\s*#\s*[-−–—]?\s*[0-9]+',title,re.I):
        return number(title.replace('—','-'))

def known_uid(title,data,db):
    """Match a complete online title against both sources, preserving UID case."""
    n=official_number(title)
    if n is None:
        return None
    matches=set()
    for uid,row in data.items():
        if row.get('n')==n or official_number(row.get('name',''))==n:
            if row.get('uid')!=uid or row.get('n')!=n or official_number(row.get('name',''))!=n:
                return None
            matches.add(uid)
    for uid,name in db.execute('SELECT uid,name FROM maps'):
        if name and official_number(name)==n:
            matches.add(uid)
        elif uid in matches:
            return None
    if len(matches)==1:
        uid=matches.pop()
        if re.fullmatch(r'[A-Za-z0-9_-]{1,64}',uid):
            return uid

# Browser uses the cached hunting profile. Only edition membership needs an extra request.
SORTS={'Edition':('edition',False),'Newest edition':('edition',True),
       'Unfinned first':('unfinished',False),'Finned first':('unfinished',True),'Map number':('number',False),'Best placement':('rank',False),
       'Worst placement':('rank',True),'Most finishers':('count',True),
       'Fewest finishers':('count',False),'Most playtime':('ms',True),
       'Least playtime':('ms',False),'Most local fins':('local',True),
       'Fewest local fins':('local',False),'Fastest WR':('record',False),
       'Slowest WR':('record',True),'Author A–Z':('author',False)}
BOUNDS={'rank':'Your placement','count':'Finishers','ms':'Playtime (min)','local':'Local finishes'}

def filters(low='',high='',editions=''):
    def bound(text):
        if not text.strip():
            return None
        if not re.fullmatch('[0-9]{1,9}',text.strip()):
            raise ValueError('Use whole numbers for finisher limits.')
        return int(text)
    low,high=bound(low),bound(high)
    if low is not None and high is not None and high<low:
        raise ValueError('Maximum must be at least the minimum.')
    selected=set()
    if editions.strip():
        for group in editions.split(','):
            match=re.fullmatch(r'\s*([1-9]\d?)\s*(?:-\s*([1-9]\d?))?\s*',group)
            if not match:
                raise ValueError('Use edition numbers like 1, 3-5.')
            a,b=int(match[1]),int(match[2] or match[1])
            if a>b or b-a>19:
                raise ValueError('Check the edition range.')
            selected.update(range(a,b+1))
        if len(selected)>20:
            raise ValueError('Select up to 20 editions or leave blank for all.')
    return low,high,sorted(selected)

def browser_limits(values):
    editions=filters('','',values.get('editions',''))[2]
    bounds={}
    for key,label in BOUNDS.items():
        try:
            low,high,_=filters(values.get(key+'0',''),values.get(key+'1',''))
        except ValueError:
            raise ValueError(label+' • check min and max') from None
        if low is not None or high is not None:
            if key=='rank' and 0 in (low,high):
                raise ValueError('Placement starts at 1.')
            bounds[key]=(low,high)
    return editions,bounds

def record_seconds(text):
    fields=text.strip().replace(',','.').split(':')
    if len(fields)>3 or not re.fullmatch(r'\d+(?:\.\d+)?',fields[-1]) or any(not s.isdecimal() for s in fields[:-1]):
        return None
    return sum(float(v)*60**i for i,v in enumerate(reversed(fields)))

def browser_rows(data,stars,mode,query,favorites,limits,records,sort,local,secondary=None):
    editions,bounds=limits
    key,descending=SORTS[sort]
    result=[]
    for r in filtered(data,stars,'All',query):
        uid=r['uid']
        if favorites and uid not in stars:
            continue
        missing=r['status']=='Unfinished'
        if (mode=='Missing' and not missing) or (mode=='Finned' and not r['status'].startswith('Rank #')):
            continue
        count=r.get('count','')
        e=next((e for e in (editions or sorted(records)) if records.get(e,{}).get(uid,(None,))[0]==r['n']),None)
        if editions and e is None:
            continue
        if e is not None:
            count=count or records[e][uid][1]
            r=dict(r,edition=e,count=count)
        count=re.sub(r'[,\s]','',str(count))
        rank=re.match(r'Rank #([0-9]+)\b',r['status'])
        ms,fins=local.get(uid,(0,0))
        values=dict(edition=e,number=(abs(int(r['n'])),r['n'].startswith('-')),
                    unfinished=0 if missing else 1 if rank else None,rank=int(rank[1]) if rank else None,count=int(count) if count.isdecimal() else None,
                    ms=ms,local=fins,record=record_seconds(r.get('wr','')),author=r.get('author','').casefold() or None)
        if key=='rank' and not rank:
            continue
        for field,(low,high) in bounds.items():
            val=values[field]
            if field=='ms':
                val/=60000
            if val is None or (low is not None and val<low) or (high is not None and val>high):
                break
        else:
            result.append(dict(r,metrics=values))
    # Stable passes keep map number as the final tie-breaker. Missing metrics stay last.
    for order in (secondary,sort):
        if not order or order=='None':
            continue
        key,descending=SORTS[order]
        known=[r for r in result if r['metrics'][key] is not None]
        known.sort(key=lambda r:r['metrics'][key],reverse=descending)
        result=known+[r for r in result if r['metrics'][key] is None]
    return result

def records_map(rows):
    out={}
    for cells,links in rows:
        if len(cells)!=5:
            continue
        name=' '.join(cells[0].split())
        n=number(name)
        uid=next((param(h,'uid') for h,_ in links if param(h,'uid')),None)
        if n is None or not uid or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',uid):
            continue
        out[uid]=dict(uid=uid,name=name,n=n,author=cells[1],wr=cells[2],holder=cells[3],
                      count=cells[4],status='Unknown')
    return out

def combined(public,profile):
    data=public.copy()
    for uid,r in profile.items():
        if uid not in public:
            data[uid]=r
        elif public[uid]['n']==r['n']:
            data[uid]=dict(public[uid],status=r['status'])
    return data

def inventory(previous):
    """Build an independent public catalogue, keyed by exact UID."""
    def read(page):
        def read_records(e):
            return records_map(table(page,BASE+'records.php?edition='+str(e),True))
        public=read_records(0)
        if not public:
            raise ValueError('No public hunting records. Kept cached maps.')
        urls=page.locator('a[href*="edition="]').evaluate_all('links=>links.map(a=>a.href)')
        ids={int(param(url,'edition')) for url in urls if re.fullmatch('[1-9][0-9]?',param(url,'edition'))}
        if not ids:
            ids=set(range(1,11))
        for uid,row in public.items():
            old=previous.get(uid,{})
            if old.get('n')==row['n'] and old.get('edition') in ids:
                row['edition']=old['edition']
        for e in sorted(ids):
            if len(public)>=len(previous) and all('edition' in row for row in public.values()):
                break
            try:
                edition=read_records(e)
            except Exception as exc:
                trace.error('edition_index',exc)
                continue
            for uid,row in edition.items():
                item=public.setdefault(uid,row)
                if item['n']==row['n']:
                    item['edition']=e
        if len(previous)>len(public):
            # Preserve catalogue entries if the site temporarily returns a partial table.
            for uid,old in previous.items():
                public.setdefault(uid,old)
        return public
    return edge(read)

def read_inventory(home):
    try:
        obj=json.loads((home/'hunting-maps.json').read_text(encoding='utf8'))
        rows=obj['maps']
        if not isinstance(rows,dict) or any(not isinstance(r,dict) or r.get('uid')!=u or
                not re.fullmatch(r'-?[0-9]{1,3}',r.get('n','')) or r.get('status')!='Unknown' or
                not isinstance(r.get('edition',1),int) for u,r in rows.items()):
            return {},0
        return rows,float(obj['time'])
    except (OSError,TypeError,ValueError,KeyError):
        return {},0

def index_editions(data,records):
    for uid,r in data.items():
        if r.get('edition'):
            records.setdefault(r['edition'],{})[uid]=(r['n'],r.get('count',''))
