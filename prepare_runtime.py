"""Recreate the pinned bundle from unchanged Maven release artifacts.
Use --standalone with the previous ZIP to avoid network downloads. No JDK bundled."""
import argparse, hashlib, json, shutil, urllib.request, zipfile
from pathlib import Path,PurePosixPath
from urllib.parse import quote
base=Path(__file__).resolve().parent
runtime=base/"plugin/runtime"
deps=json.loads((base/"DEPENDENCIES.json").read_text())
p=argparse.ArgumentParser();p.add_argument("--standalone",type=Path);args=p.parse_args()
runtime.mkdir(parents=True,exist_ok=True)
for entry in deps:
    rel=PurePosixPath(entry["path"])
    assert rel.parts[0]=="lib" and ".." not in rel.parts and not rel.is_absolute()
    jar=runtime/Path(rel)
    if not jar.exists():
        jar.parent.mkdir(parents=True,exist_ok=True)
        if args.standalone:
            with zipfile.ZipFile(args.standalone) as z:raw=z.read("Metals-1.6.9/"+str(rel))
        else:
            assert entry["upstream"].startswith("https://repo.maven.apache.org/maven2/")
            with urllib.request.urlopen(entry["upstream"],timeout=90) as request:raw=request.read()
        if hashlib.sha256(raw).hexdigest()!=entry["sha256"]:raise ValueError(f"checksum mismatch: {rel}")
        jar.write_bytes(raw)
    if hashlib.sha256(jar.read_bytes()).hexdigest()!=entry["sha256"]:raise ValueError(f"checksum mismatch: {rel}")
    with zipfile.ZipFile(jar) as z:
        for n in z.namelist():
            if n.endswith("/"):continue
            name=PurePosixPath(n).name.upper()
            if name.startswith(("LICENSE","NOTICE","COPYING","COPYRIGHT","THIRD-PARTY","THIRDPARTY")):
                destination=runtime/"licenses"/Path(*rel.parts[1:-1])/rel.stem/n.replace("/","_").replace("\\","_")
                destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(z.read(n))
runtime.joinpath("licenses").mkdir(exist_ok=True)
shutil.copyfile(base/"redistributable-licenses/Apache-2.0.txt",runtime/"licenses/Apache-2.0.txt")
shutil.copyfile(base/"redistributable-licenses/GO-LICENSE.txt",base/"plugin/LICENSE-GO.txt")
shutil.copyfile(base/"DEPENDENCIES.json",runtime/"DEPENDENCIES.json")
cp=" ".join(quote(x["path"],safe="/-_.") for x in deps)
def fold(s):
    b=s.encode("ascii");lines=[b[:70]];b=b[70:]
    while b:lines.append(b" "+b[:69]);b=b[69:]
    return b"\r\n".join(lines)+b"\r\n"
manifest=fold("Manifest-Version: 1.0")+fold("Main-Class: scala.meta.metals.Main")+fold("Class-Path: "+cp)+b"\r\n"
with zipfile.ZipFile(runtime/"metals-server.jar","w",zipfile.ZIP_DEFLATED) as z:
    zi=zipfile.ZipInfo("META-INF/MANIFEST.MF",(2026,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,manifest)
with zipfile.ZipFile(base/"plugin/LICENSE-THIRD-PARTY-NOTICES.zip","w",zipfile.ZIP_DEFLATED) as out:
    for entry in deps:
        jar=runtime/entry["path"]
        with zipfile.ZipFile(jar) as z:
            for n in z.namelist():
                name=PurePosixPath(n).name.lower()
                if not n.endswith("/") and (name in ("about.html","about.htm","epl-v10.html","epl-v20.html","epl-1.0.html","epl-2.0.html") or "about_files/" in n.lower() or name.startswith(("license","notice","copying","copyright","third-party","thirdparty"))):
                    out.writestr(entry["path"]+"/"+n,z.read(n))
sources=[]
for entry in deps:
    item=dict(entry)
    item["mavenSourceArtifact"]=entry["upstream"][:-4]+"-sources.jar"
    item["mavenPom"]=entry["upstream"][:-4]+".pom"
    sources.append(item)
(base/"plugin/LICENSE-THIRD-PARTY-SOURCES.json").write_text(json.dumps(sources,indent=2,ensure_ascii=False)+"\n")
print(len(deps),"unchanged pinned jars")
