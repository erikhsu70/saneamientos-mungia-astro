import json,zipfile,subprocess,hashlib,sys
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import quote
p=json.load(open('/Users/erikhsu/Documents/Codex/2026-11-12/ten/work/ciudades-publicacion.json'))['archive']
with zipfile.ZipFile(p) as z:
 entries={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.endswith('.html')}
def check(item):
 n,expected=item
 path='/' if n=='index.html' else '/'+n.removesuffix('index.html') if n.endswith('/index.html') else '/'+n
 r=subprocess.run(['curl','--max-time','25','--retry','1','-sS','https://saneamientosmungia.com'+quote(path)],capture_output=True)
 return n,r.returncode==0 and hashlib.sha256(r.stdout).hexdigest()==expected
bad=[]
with ThreadPoolExecutor(max_workers=16) as pool:
 for i,f in enumerate(as_completed([pool.submit(check,x) for x in entries.items()]),1):
  n,ok=f.result()
  if not ok:bad.append(n)
  if i%200==0:print(i,'checked',len(bad),'differences',flush=True)
print(json.dumps({'checked':len(entries),'differences':bad}),flush=True)
open('/tmp/mungia-gsc-livecheck.json','w').write(json.dumps({'checked':len(entries),'differences':bad}))

sys.exit(1 if bad else 0)
