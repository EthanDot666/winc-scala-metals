#!/usr/bin/env python3
"""Collect unchanged exact upstream Maven source/POM artifacts and license material.
The resulting accompanying source/notice ZIP is separate from historical binary
releases. Never apply the first-party MITNC license to the downloaded content."""
import argparse, collections, concurrent.futures, functools, hashlib, html, io, json, pathlib, re, tarfile, threading, urllib.error, urllib.request, zipfile
parser=argparse.ArgumentParser();parser.add_argument("--output",type=pathlib.Path,required=True);args=parser.parse_args()
repo=pathlib.Path(__file__).resolve().parent
import xml.etree.ElementTree as E
deps=json.loads((repo/"DEPENDENCIES.json").read_text())
base="https://repo.maven.apache.org/maven2/"
ns={"m":"http://maven.apache.org/POM/4.0.0"}
parent_material={};lock=threading.Lock()
def fetch(url,limit=100*1024*1024):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Scala-Metals-for-Winc-license-audit/1"}),timeout=45) as r:
            data=r.read(limit+1)
            if len(data)>limit:raise ValueError("artifact exceeds collection limit")
            return data,200
    except urllib.error.HTTPError as e:return None,e.code
    except Exception as e:return None,type(e).__name__
def prop(root,name):return root.findtext("m:"+name,namespaces=ns) or ""
@functools.lru_cache(None)
def getpom(url):
    data,status=fetch(url,2*1024*1024)
    if data is None:return None,None,status
    try:return data,E.fromstring(data),200
    except Exception:return data,None,"invalid XML"
def effective(root,url,depth=0):
    if root is None or depth>8:return [],{}
    licenses=[{"name":prop(x,"name"),"url":prop(x,"url"),"evidence":url} for x in root.findall("./m:licenses/m:license",ns)]
    scmnode=root.find("m:scm",ns)
    scm={k:prop(scmnode,k) for k in ("url","connection","developerConnection","tag")} if scmnode is not None else {}
    parent=root.find("m:parent",ns)
    if parent is not None and (not licenses or not scm):
        g,a,v=[prop(parent,k) for k in ("groupId","artifactId","version")]
        if g and a and v and "$" not in v:
            path=g.replace(".","/")+"/"+a+"/"+v+"/"+a+"-"+v+".pom";purl=base+path
            data,r,st=getpom(purl)
            if data and r is not None:
                with lock:parent_material[path]=data
                pl,ps=effective(r,purl,depth+1)
                if not licenses:licenses=pl
                if not scm:scm=ps
    return licenses,scm
def notices(z):
    for n in z.namelist():
        if n.endswith("/"):continue
        if re.search(r"(?i)(^|/)(LICENSE|NOTICE|COPYING|COPYRIGHT|about[._-]|THIRD.?PARTY)",n):
            yield n,z.read(n)
def license_class(licenses):
    names=" ".join(x.get("name","")+" "+x.get("url","") for x in licenses).lower()
    return bool(re.search(r"eclipse|\bepl\b|\bmpl\b|mozilla|\blgpl\b|\bgpl\b|general public licen[cs]e",names))
def item(e):
    rel=pathlib.PurePosixPath(e["path"]);g=rel.parts[1:-3];ar,ver=rel.parts[-3:-1]
    path="/".join((*g,ar,ver));folder=base+path+"/";pomurl=folder+ar+"-"+ver+".pom"
    pomdata,tree,pomstatus=getpom(pomurl);licenses,scm=effective(tree,pomurl)
    # Direct metadata from the exact original lock remains a useful independent record.
    if not licenses and e["licenses"]:licenses=[dict(v,evidence="original pinned artifact POM inventory") for v in e["licenses"]]
    binary=repo/"plugin/runtime"/e["path"]
    if hashlib.sha256(binary.read_bytes()).hexdigest()!=e["sha256"]:raise RuntimeError("unexpected binary checksum: "+e["path"])
    material={};note_paths=[]
    with zipfile.ZipFile(binary) as z:
        for n,data in notices(z):
            dest="notices/binaries/"+path+"/"+n
            material[dest]=data;note_paths.append(dest)
        if not licenses and "/org/eclipse/" in e["path"]:
            has_epl=any(b"epl-2.0" in data.lower() or b"eclipse public license 2.0" in data.lower() for n,data in notices(z))
            if has_epl:licenses=[{"name":"EPL-2.0","url":"https://www.eclipse.org/legal/epl-2.0/","evidence":"original JAR about.html"}]
        if not licenses and "/com/h2database/h2/" in e["path"]:
            raw=z.read("META-INF/MANIFEST.MF")
            if b"https://h2database.com/html/license.html" in raw:
                licenses=[{"name":"MPL-2.0 OR EPL-1.0","url":"https://h2database.com/html/license.html","evidence":"original JAR Bundle-License + official H2 license page"}]
    if pomdata:material["maven-poms/"+path+"/"+ar+"-"+ver+".pom"]=pomdata
    sourceurl=folder+ar+"-"+ver+"-sources.jar"
    source,ss=fetch(sourceurl)
    if source is not None:
        try:
            with zipfile.ZipFile(io.BytesIO(source)) as z:
                if z.testzip():raise ValueError("ZIP CRC error")
                for n,data in notices(z):
                    dest="notices/sources/"+path+"/"+n;material[dest]=data;note_paths.append(dest)
            material["maven-sources/"+path+"/"+ar+"-"+ver+"-sources.jar"]=source
        except Exception:
            source=None;ss="invalid source JAR"
    info={"binary":e["path"],"binarySha256":e["sha256"],"binaryUrl":e["upstream"],"pomUrl":pomurl,"pomStatus":pomstatus,"licenses":licenses,"scm":scm,"sourceUrl":sourceurl,"sourceStatus":ss,"sourceSha256":hashlib.sha256(source).hexdigest() if source is not None else None,"embeddedNoticePaths":note_paths}
    return info,material
# Store in a private local artifact; no data from user/company systems.
entries=[];bad=[]
args.output.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(args.output,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as out:
    written=set()
    def emit(path,data):
        if path not in written:
            if any(p in ("","..") for p in pathlib.PurePosixPath(path).parts) or path.startswith("/"):raise ValueError("unsafe archive path")
            out.writestr(path,data);written.add(path)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futures=[ex.submit(item,e) for e in deps]
        for i,f in enumerate(futures,1):
            info,material=f.result();entries.append(info)
            for path,data in material.items():emit(path,data)
            if not info["licenses"] or (license_class(info["licenses"]) and info["sourceStatus"]!=200):bad.append((info["binary"],info["sourceStatus"],info["licenses"]))
            if i%20==0 or i==len(futures):print("collected",i,"of",len(futures),flush=True)
    for path,data in sorted(parent_material.items()):emit("maven-poms/"+path,data)
    # Full exact JOL release source includes the build scripts/parent POM;
    # Maven source classifier additionally included above.
    jolurl="https://codeload.github.com/openjdk/jol/tar.gz/refs/tags/0.17"
    jol,status=fetch(jolurl)
    if jol is None:bad.append(("JOL full upstream tag",status,[]))
    else:
        with tarfile.open(fileobj=io.BytesIO(jol),mode="r:gz") as tar:
            names=tar.getnames();assert any(x.endswith("/LICENSE") for x in names);assert any(x.endswith("/pom.xml") for x in names);assert any("/jol-core/src/" in x for x in names)
            jol_license=next(x for x in names if x.endswith("/LICENSE") and x.count("/")==1)
            emit("licenses/JOL-0.17-LICENSE",tar.extractfile(jol_license).read())
        emit("upstream-snapshots/jol-0.17.tar.gz",jol)
        emit("upstream-snapshots/JOL-SOURCE.json",json.dumps({"url":jolurl,"sha256":hashlib.sha256(jol).hexdigest(),"tag":"0.17","verifiedContents":["LICENSE","pom.xml","jol-core/src"]},indent=2).encode())
    # Distinct upstream license documents for cross-cutting licenses.
    for spdx in ["Apache-2.0","MPL-2.0","EPL-1.0","EPL-2.0","GPL-2.0-only","LGPL-2.1-or-later","MIT","BSD-2-Clause","BSD-3-Clause","MIT-0"]:
        url="https://raw.githubusercontent.com/spdx/license-list-data/main/text/"+spdx+".txt"
        data,st=fetch(url,200000)
        if data:emit("licenses/"+spdx+".txt",data)
        else:bad.append((spdx+" full license text",st,[]))
    h2url="https://h2database.com/html/license.html"
    data,st=fetch(h2url,500000)
    if data:emit("licenses/H2-official-license.html",data)
    else:bad.append(("H2 official license",st,[]))
    emit("LICENSE-THIRD-PARTY-INVENTORY.json",json.dumps(entries,ensure_ascii=False,indent=2).encode())
    emit("README.md",("""# Corresponding third-party source and notices for Scala Metals v0.1.0
This archive accompanies the historical unchanged binary ZIP. First-party
launcher, plugin manifest, tests and project documentation are MITNC-1.0; no
additional restriction is applied to third-party components (including their
source archives). Third-party source and POM archives are exact upstream Maven
downloads. Unmodified original embedded license/notice material is included.
See LICENSE-THIRD-PARTY-INVENTORY.json for binary/source URL, SHA-256, original
license evidence and source availability. Source archives with missing Maven
source classifiers are explicitly listed, not silently invented. The JOL 0.17
full official source tag contains build files as well as source and the original
GPLv2 + Classpath Exception license. H2 is distributed under its published
MPL 2.0 / EPL 1.0 dual terms; the official full license page and full standard
license texts are included. H2 and other components are supplied AS IS without
warranties; to the maximum extent permitted by applicable law, their authors
and the distributor disclaim liability arising from their use, as provided
in their respective original licenses. This supplementary archive confers
no license beyond those original third-party terms.
""").encode())
    emit("AUDIT-UNRESOLVED.json",json.dumps(bad,ensure_ascii=False,indent=2).encode())
print("source JARs found",sum(e["sourceStatus"]==200 for e in entries),"/",len(entries),"reciprocal source/metadata issues",bad,flush=True)
if bad:raise SystemExit(2)
