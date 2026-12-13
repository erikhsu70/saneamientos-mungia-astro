"""Resumable date review campaign; Python standard library only."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from zipfile import ZipFile, ZIP_DEFLATED
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote
import json, subprocess, sys
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
WORK = Path('/Users/erikhsu/Documents/Codex/2026-11-12/ten/work')
CAMPAIGN = ROOT/'maintenance/blog-date-campaign.json'
STATE = WORK/'ciudades-publicacion.json'
TOKEN = 'Yb5HQHPAQFQO7W0D5m0AHkbeOOeuvQ5IbpmFVtondLU'
def read(p): return json.loads(p.read_text())
def save(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def git(*args): return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
def today(): return datetime.now(ZoneInfo('Europe/Madrid')).date().isoformat()
def next_batch():
 c=read(CAMPAIGN); done={p['path'] for b in c['batches'] if b['status']=='completed' for p in b['posts']}
 active=[b for b in c['batches'] if b['status']!='completed']
 if active: return {'pending_batch':active[0]}
 pending=[p for p in c['queue'] if p not in done]
 already=any(b['date']==today() and b['status']=='completed' for b in c['batches'])
 return {'date':today(),'completed':len(done),'remaining':len(pending),'batch':[] if already else pending[:10],'production':read(STATE)}
class Head(HTMLParser):
 def __init__(self): super().__init__();self.h1=0;self.script=False;self.schemas=[];self.chunk='';self.canonical=None;self.token=False
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='h1':self.h1+=1
  if tag=='link' and a.get('rel')=='canonical':self.canonical=a.get('href')
  if tag=='meta' and a.get('name')=='google-site-verification':self.token=a.get('content')==TOKEN
  if tag=='script' and a.get('type')=='application/ld+json':self.script=True;self.chunk=''
 def handle_data(self,data):
  if self.script:self.chunk+=data
 def handle_endtag(self,tag):
  if tag=='script' and self.script:self.schemas.append(json.loads(self.chunk));self.script=False

def verify_post(data,p,date):
 h=Head();h.feed(data.decode());assert h.h1==1 and h.canonical=='https://saneamientosmungia.com'+p['path'] and h.token,p['path']
 graph=[v for s in h.schemas for v in s.get('@graph',[s])]
 article=next(v for v in graph if v.get('@type')=='BlogPosting')
 assert article['datePublished']==p['original_date'][:10] and article['dateModified']==date,p['path']
 assert ('datetime="'+date+'"') in data.decode(),p['path']

def prepare():
 c=read(CAMPAIGN);b=next(b for b in c['batches'] if b['status']=='pending');date=b['date'];state=read(STATE)
 assert git('status','--porcelain')=='','Commit changes before packaging'
 assert git('rev-parse','origin/codex/servicios-bilbao-demo')==git('rev-parse','HEAD'),'Push exact commit before packaging'
 expected={p['path'].strip('/')+'/index.html' for p in b['posts']}
 files={p.relative_to(ROOT/'dist').as_posix():p for p in (ROOT/'dist').rglob('*') if p.is_file()}
 with ZipFile(state['archive']) as old:
  assert set(files)==set(old.namelist()),'Production file inventory changed'
  # Preserve a legacy entity serialization difference unrelated to this campaign.
  n='blog/tecnologia-de-vanguardia-para-un-mantenimiento-preciso/index.html'
  if n not in expected and files[n].read_bytes().replace(b'idDoc=R0216039&amp;numExpediente=3076',b'idDoc=R0216039&numExpediente=3076')==old.read(n):files[n].write_bytes(old.read(n))
  changed={n for n,p in files.items() if p.read_bytes()!=old.read(n)}
  assert expected<=changed and all(n in expected or n in {'blog/index.html','sitemap.xml'} or (n.startswith('blog/page/') and n.endswith('/index.html')) for n in changed),sorted(changed^expected)
  if 'sitemap.xml' in changed:
   def sitemap_dates(data):
    ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
    return {u.findtext('s:loc',namespaces=ns):u.findtext('s:lastmod',namespaces=ns) for u in ET.fromstring(data).findall('s:url',ns)}
   before=sitemap_dates(old.read('sitemap.xml'));after=sitemap_dates(files['sitemap.xml'].read_bytes())
   assert before.keys()==after.keys(),'Sitemap URL inventory changed'
   allowed={'https://saneamientosmungia.com/'+n.removesuffix('index.html') for n in changed if n.endswith('index.html')}
   assert all(before[url]==after[url] or url in allowed for url in after),'Unrelated sitemap dates changed'
   for p in b['posts']:assert after['https://saneamientosmungia.com'+p['path']]==date,p['path']
  for p in b['posts']:verify_post(files[p['path'].strip('/')+'/index.html'].read_bytes(),p,date)
 out=WORK/f'saneamientos_blog_{date.replace("-","")}_{datetime.now():%H%M%S}.zip'
 with ZipFile(out,'w',compression=ZIP_DEFLATED,compresslevel=3) as z:
  for n,p in sorted(files.items()):z.write(p,n)
 with ZipFile(out) as z:
  assert z.testzip() is None
  assert all(i.flag_bits&(1<<11) for i in z.infolist() if not i.filename.isascii())
 receipt={'date':date,'commit':git('rev-parse','HEAD'),'archive':str(out),'previous':state,'changed':sorted(changed),'posts':b['posts']}
 save(WORK/f'blog-campaign-{date}-pending.json',receipt)
 print(json.dumps(receipt,ensure_ascii=False,indent=2))

def finalize(date):
 receipt=read(WORK/f'blog-campaign-{date}-pending.json');c=read(CAMPAIGN);b=next(b for b in c['batches'] if b['date']==date and b['status']=='pending')
 assert receipt['commit']==git('rev-parse','HEAD')
 checks=set(receipt['changed'])|{'index.html','contacto/index.html','servicios/index.html','política-de-cookies/index.html','política-de-privacidad/index.html','términos-y-condiciones/index.html'}
 with ZipFile(receipt['archive']) as z:
  def check(n):
   path='/' if n=='index.html' else '/'+n.removesuffix('index.html')
   r=subprocess.run(['curl','--max-time','30','--retry','2','-sS','-w','%{http_code}','https://saneamientosmungia.com'+quote(path)],capture_output=True)
   assert r.returncode==0 and r.stdout[-3:]==b'200' and r.stdout[:-3]==z.read(n),n
  with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(check,checks))
  for p in b['posts']:verify_post(z.read(p['path'].strip('/')+'/index.html'),p,date)
 b.update(status='completed',production_verified=True,commit=receipt['commit'],archive=receipt['archive'],production_verification={'verified_at':datetime.now(ZoneInfo('Europe/Madrid')).isoformat(),'http_200_and_exact_file_matches':len(checks),'schema_posts':len(b['posts'])})
 save(CAMPAIGN,c)
 state=read(STATE);state.update(commit=receipt['commit'],archive=receipt['archive']);save(STATE,state)
 receipt['production_verified']=True;save(WORK/f'blog-campaign-{date}-verified.json',receipt)
 print(json.dumps({'published':len(b['posts']),'verified_urls':len(checks),'date':date}))
if __name__=='__main__':
 if sys.argv[1]=='next':print(json.dumps(next_batch(),ensure_ascii=False,indent=2))
 elif sys.argv[1]=='prepare':prepare()
 elif sys.argv[1]=='finalize':finalize(sys.argv[2])
 else:raise SystemExit('Use next, prepare or finalize DATE')
