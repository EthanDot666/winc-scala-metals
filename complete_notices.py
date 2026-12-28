#!/usr/bin/env python3
"""Add original upstream MIT/BSD copyright notices missing from Maven JARs."""
import concurrent.futures, hashlib, json, pathlib, re, sys, urllib.request, urllib.error, zipfile
p=pathlib.Path(sys.argv[1]);z=zipfile.ZipFile(p);rows=json.loads(z.read('LICENSE-THIRD-PARTY-INVENTORY.json'));z.close()
groups={}
for r in rows:
 if not any(re.search(r'\bmit\b|\bbsd\b',l['name'],re.I) for l in r['licenses']) or r['embeddedNoticePaths']:continue
 # MIT-0 does not mandate attribution; keep available standard license text.
 if all(l['name']=='MIT-0' for l in r['licenses']):continue
 key=(r['scm'].get('url',''),r['binary'].split('/')[-2]);groups.setdefault(key,[]).append(r)
def fetch(url):
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Scala-Metals-for-Winc-license-audit/1'}),timeout=7) as f:
   data=f.read(500001)
   if len(data)<500001 and b'copyright' in data.lower() and (b'permission is hereby granted' in data.lower() or b'redistribution and use' in data.lower()):return data
 except (OSError,ValueError):pass
 return None
def find(item):
 (url,ver),members=item
 m=re.search(r'github\.com[:/]([^/]+)/([^/]+)',url);candidates=[]
 if m:
  repo=m.group(1)+'/'+m.group(2).removesuffix('.git');name=repo.split('/')[-1];tag=members[0]['scm'].get('tag','');refs=list(dict.fromkeys(filter(None,[tag,'v'+ver,ver,name+'-'+ver,'release-'+ver])))
  # POM's explicit repository license link is also evidence if exact version tag is unavailable.
  for ref in refs+['main','master']:
   for f in ['LICENSE','LICENSE.md','LICENSE.txt','COPYING','COPYING.txt']:
    candidates.append(('https://raw.githubusercontent.com/'+repo+'/'+ref+'/'+f,ref,ref in refs))
 elif 'gitlab.ow2.org/asm/asm' in url:
  repo='ow2-asm';candidates=[('https://asm.ow2.io/license.html','official POM license URL',False),('https://gitlab.ow2.org/asm/asm/-/raw/ASM_'+ver.replace('.','_')+'/LICENSE.txt',ver,True)]
 else:return None,{'repository':url,'version':ver,'artifacts':[m['binary'] for m in members],'status':'no repo mapping'}
 # First try likely names in parallel; preserve result ordering.
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
  for start in range(0,len(candidates),8):
   chunk=candidates[start:start+8]
   for (u,ref,exact),data in zip(chunk,ex.map(lambda x:fetch(x[0]),chunk)):
    if data:
     name='upstream-copyright/'+repo.replace('/','_')+'-'+ver+'.LICENSE'
     return (name,data),{'repository':url,'version':ver,'artifacts':[m['binary'] for m in members],'url':u,'ref':ref,'exactReleaseRef':exact,'sha256':hashlib.sha256(data).hexdigest(),'path':name,'status':'found'}
 return None,{'repository':url,'version':ver,'artifacts':[m['binary'] for m in members],'status':'license not retrieved'}
found=[];material=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for data,info in ex.map(find,groups.items()):
  if data:material.append(data)
  found.append(info);print(info['repository'],info['status'],info.get('ref',''),flush=True)
with zipfile.ZipFile(p,'a',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for name,data in material:z.writestr(name,data)
 z.writestr('UPSTREAM-COPYRIGHT-INVENTORY.json',json.dumps(found,indent=2))
print('Retrieved',len(material),'/',len(groups),'original copyright texts')
