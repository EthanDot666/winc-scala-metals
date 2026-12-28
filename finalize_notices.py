#!/usr/bin/env python3
"""Resolve final exceptional notices using exact-source/POM evidence."""
import hashlib,io,json,pathlib,re,sys,urllib.request,zipfile
p=pathlib.Path(sys.argv[1]);z=zipfile.ZipFile(p);entries=json.loads(z.read('LICENSE-THIRD-PARTY-INVENTORY.json'));headers={};source_refs={}
for row in entries:
 if '/org/ow2/asm/' not in row['binary']:continue
 name='maven-sources/'+row['sourceUrl'].split('/maven2/')[1];s=zipfile.ZipFile(io.BytesIO(z.read(name)))
 for n in s.namelist():
  if n.endswith('.java'):
   data=s.read(n);head=b'\n'.join(data.splitlines()[:30]);m=re.match(rb'(?s)(// ASM:.*?// THE POSSIBILITY OF SUCH DAMAGE\.)',head)
   if not m:continue
   x=m.group(1);sha=hashlib.sha256(x).hexdigest();headers[sha]=x;source_refs.setdefault(sha,[]).append(name+'!'+n)
assert headers
z.close()
url='https://raw.githubusercontent.com/coursier/dependency/v0.3.2/LICENSE'
with urllib.request.urlopen(url,timeout=20) as r:license=r.read(200000)
assert b'Apache License' in license
with zipfile.ZipFile(p,'a',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for sha,x in headers.items():z.writestr('upstream-copyright/ASM-9.10.1-'+sha[:16]+'.txt',x+b'\n')
 z.writestr('upstream-copyright/ASM-9.10.1-PROVENANCE.json',json.dumps(source_refs,indent=2))
 z.writestr('upstream-copyright/coursier-dependency-v0.3.2-LICENSE',license)
 z.writestr('FINAL-LICENSE-EVIDENCE.md',f'''# Final license evidence notes

- ASM 9.10.1: original full BSD copyright/disclaimer text extracted without edits from the exact Maven sources. {len(headers)} distinct source headers are reproduced under upstream-copyright, with source-entry provenance (the POM's license site was inaccessible).
- io.get-coursier:dependency_2.13:0.3.2: the shipped POM declares BSD-3-Clause, while the upstream **exact tag v0.3.2** LICENSE is Apache-2.0 (also confirmed by the GitHub license API). Both original metadata and exact upstream license are preserved, plus both full standard texts. Source: {url}; SHA-256 {hashlib.sha256(license).hexdigest()}. This discrepancy is not hidden or resolved by inventing a copyright notice.
- com.lihaoyi:unroll-annotation_2.13:0.3.0: the published exact POM explicitly declares the MIT license and identifies its developer Li Haoyi. Its exact tag 0.3.0 repository tree contains no standalone LICENSE, and the exact single-source-file JAR has no copyright header. The original POM, full source and standard MIT text are reproduced; no copyright assertion was fabricated. The POM supplies the publisher's license declaration. See https://github.com/com-lihaoyi/unroll/tree/0.3.0.
- MCP 2.0.1 aggregate JAR and Guava listenablefuture empty conflict marker: no Java class files, Maven does not publish source classifiers for these two only. Their exact original POMs, license records and original notices (where present) are included.
- Where dual licensed, JNA may be used under Apache-2.0 and Jakarta Servlet/Annotation under EPL-2.0, as their original metadata permits. All original alternatives remain available from the upstream components. This supplement does not restrict them with MITNC.
- UPSTREAM-COPYRIGHT-INVENTORY.json preserves exact URL, ref and digest of additional original copyright texts. Some POMs link the project's main/master license instead of a pinned version; the collected evidence distinguishes those from exact-tag license files.
''')
print('ASM headers',len(headers),'course license',hashlib.sha256(license).hexdigest())
