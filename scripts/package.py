#!/usr/bin/env python3
"""Build deterministic combined and per-architecture runtime archives.
Architecture candidates are not support claims; only --confirmed-targets pins
actual confirmed targets in the checked-in Registry manifest. No upload.
"""
import argparse, copy, hashlib, json, os, pathlib, shutil, subprocess, tempfile, zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
PLUGIN=ROOT/'plugin'; MARKET=ROOT/'plugins/scala-metals'; RUNTIME=PLUGIN/'runtime'
GO_VERSION='go1.27.5'; TARGETS=(('linux','amd64','x64'),('windows','amd64','x64'),('linux','arm64','arm64'),('windows','arm64','arm64'))
TARGET_KEYS={f'{os_}-{arch}' for os_,_,arch in TARGETS}
STATIC=['LICENSE','LICENSE-GO.txt','LICENSE-GO-PATENTS.txt','LICENSE-THIRD-PARTY.md','LICENSE-THIRD-PARTY-NOTICES.zip','LICENSE-THIRD-PARTY-SOURCES.json','DEPENDENCIES.json']
MAX_BINARY=256*1024*1024; MAX_EXPANDED=512*1024*1024

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def jsonbytes(m):return (json.dumps(m,indent=2,ensure_ascii=False)+'\n').encode('utf-8')

def package(path,items):
    names=set();size=0
    with zipfile.ZipFile(path,'w',zipfile.ZIP_STORED) as z:
        for name,data,mode in sorted(items,key=lambda x:x[0]):
            rel=pathlib.PurePosixPath(name)
            assert name==rel.as_posix() and not rel.is_absolute() and '..' not in rel.parts and '\\' not in name
            assert name.casefold() not in names,name
            names.add(name.casefold());size+=len(data)
            assert len(names)<=10000 and len(data)<=MAX_BINARY and size<=MAX_EXPANDED
            zi=zipfile.ZipInfo(name,(1980,1,1,0,0,0));zi.create_system=3
            zi.external_attr=(0o100000|mode)<<16;zi.compress_type=zipfile.ZIP_STORED
            z.writestr(zi,data)
    assert path.stat().st_size<=MAX_BINARY,path

def market_manifest(portable,pins):
    def convert(v):
        if isinstance(v,str):return v.replace('/runtime/metals','/.winc-bin/metals')
        if isinstance(v,list):return [convert(x) for x in v]
        if isinstance(v,dict):return {k:convert(x) for k,x in v.items()}
        return v
    m=convert(copy.deepcopy(portable));m['main']['files']=STATIC.copy();m['main']['binaries']=pins
    return m

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,default=ROOT/'dist/registry');p.add_argument('--write-pins',action='store_true');p.add_argument('--confirmed-targets',nargs='+',choices=sorted(TARGET_KEYS));a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    portable=json.loads((PLUGIN/'plugin.json').read_bytes());version=portable['version'];deps=json.loads((ROOT/'DEPENDENCIES.json').read_bytes())
    assert len(deps)==161
    for d in deps:assert digest(RUNTIME/d['path'])==d['sha256'],d['path']
    env=dict(os.environ,GOTOOLCHAIN='local',GOPROXY='off',CGO_ENABLED='0',GO111MODULE='on',GOAMD64='v1',GOARM64='v8.0')
    assert subprocess.check_output(['go','env','GOVERSION'],cwd=ROOT/'launcher',env=env,text=True).strip()==GO_VERSION
    goroot=pathlib.Path(subprocess.check_output(['go','env','GOROOT'],env=env,text=True).strip())
    assert (goroot/'LICENSE').read_bytes()==(PLUGIN/'LICENSE-GO.txt').read_bytes()
    assert (goroot/'PATENTS').read_bytes()==(PLUGIN/'LICENSE-GO-PATENTS.txt').read_bytes()
    runtime_items=[(f.relative_to(RUNTIME).as_posix(),f.read_bytes(),0o644) for f in sorted(RUNTIME.rglob('*')) if f.is_file() and f.name not in ('metals','metals.exe')]
    runtime_names={name for name,_,_ in runtime_items};assert {n for n in runtime_names if n.startswith('lib/') and n.endswith('.jar')}=={d['path'] for d in deps}
    static={n:((ROOT/n) if n=='DEPENDENCIES.json' else (PLUGIN/n)).read_bytes() for n in STATIC}
    static['README.md']=(PLUGIN/'README.md').read_bytes()
    for f in sorted((PLUGIN/'locales').glob('*.json')):static['locales/'+f.name]=f.read_bytes()
    assert static['LICENSE']==(ROOT/'LICENSE').read_bytes()
    assert static['README.md']==(ROOT/'README.md').read_bytes()
    # Every market binary ZIP carries its runtime lock, original notices and
    # applicable first-party/Go license. Corresponding exact third-party source
    # is a separate same-release supplement; never silently alter runtime JARs.
    binary_notices=[(n,data,0o644) for n,data in static.items() if n.startswith('LICENSE')]
    combined_notices=[(n,data,0o644) for n,data in static.items() if n!='DEPENDENCIES.json']
    pins={};combined_bin=[]
    with tempfile.TemporaryDirectory(prefix='winc-metals-cross-') as td:
        for system,arch,keyarch in TARGETS:
            name='metals'+('.exe' if system=='windows' else '');target=system+'-'+keyarch
            f=pathlib.Path(td)/target/name;f.parent.mkdir()
            subprocess.run(['go','build','-mod=readonly','-trimpath','-buildvcs=false','-ldflags=-s -w -buildid=','-o',str(f),'.'],cwd=ROOT/'launcher',env=dict(env,GOOS=system,GOARCH=arch),check=True)
            b=f.read_bytes();archive=out/f'winc-scala-metals-{version}-{target}.zip'
            package(archive,[(name,b,0o755)]+runtime_items+binary_notices)
            pins[target]={'url':f'https://github.com/EthanDot666/winc-scala-metals/releases/download/v{version}/{archive.name}','size':archive.stat().st_size,'sha256':digest(archive)}
            if arch=='amd64':combined_bin.append(('runtime/'+name,b,0o755))
    candidate=market_manifest(portable,pins)
    (out/'candidate-manifest-all.json').write_bytes(jsonbytes(candidate))
    if a.write_pins:
        if not a.confirmed_targets:p.error('--write-pins requires explicitly confirmed-targets')
        confirmed=set(a.confirmed_targets)
        tracked=market_manifest(portable,{k:v for k,v in pins.items() if k in confirmed})
        MARKET.mkdir(parents=True,exist_ok=True)
        for n,data in static.items():
            f=MARKET/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
        (MARKET/'plugin.json').write_bytes(jsonbytes(tracked))
    else:
        tracked=json.loads((MARKET/'plugin.json').read_bytes());confirmed=set(tracked['main']['binaries'])
        assert confirmed<=TARGET_KEYS
        assert (MARKET/'plugin.json').read_bytes()==jsonbytes(market_manifest(portable,{k:v for k,v in pins.items() if k in confirmed})), 'market pin or layout mismatch'
        for n,data in static.items():assert (MARKET/n).read_bytes()==data, f'market static file drift: {n}'
    assert {'linux-x64','windows-x64'}<=confirmed
    (out/'confirmed-targets.json').write_bytes(jsonbytes(sorted(confirmed)))
    archive=out/f'winc-scala-metals-{version}.zip'
    package(archive,[('plugin.json',jsonbytes(portable),0o644)]+combined_notices+combined_bin+[('runtime/'+n,d,m) for n,d,m in runtime_items])
    files=sorted([archive.name]+[pathlib.PurePosixPath(v['url']).name for v in pins.values()]);(out/f'SHA256SUMS-{version}.txt').write_bytes(''.join(f'{digest(out/n)}  {n}\n' for n in files).encode('ascii'))
    for n in files:print(n,(out/n).stat().st_size,digest(out/n),flush=True)
    print('Market pins confirmed:',sorted(confirmed),'experimental only:',sorted(TARGET_KEYS-confirmed),flush=True)
if __name__=='__main__':main()
