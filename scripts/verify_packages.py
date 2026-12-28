#!/usr/bin/env python3
"""Verify every architecture archive, original JAR and combined installer."""
import hashlib,json,pathlib,re,struct,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=pathlib.Path(sys.argv[1]).resolve()
portable=json.loads((ROOT/'plugin/plugin.json').read_bytes());candidate=json.loads((OUT/'candidate-manifest-all.json').read_bytes());tracked=json.loads((ROOT/'plugins/scala-metals/plugin.json').read_bytes());version=portable['version'];deps=json.loads((ROOT/'DEPENDENCIES.json').read_bytes())
MAX=256*1024*1024;MAX_TOTAL=512*1024*1024

def digest(x):return hashlib.sha256(x).hexdigest()
def check_zip(p):
    assert p.stat().st_size<=MAX
    z=zipfile.ZipFile(p);assert z.testzip() is None
    names=z.namelist();assert len(names)<=10000 and len(names)==len({n.casefold() for n in names})
    assert sum(x.file_size for x in z.infolist())<=MAX_TOTAL
    for i in z.infolist():
        n=i.filename;r=pathlib.PurePosixPath(n);assert not r.is_absolute() and '..' not in r.parts and n==r.as_posix() and '\\' not in n
        assert i.file_size<=MAX and (i.external_attr>>16)&0o170000==0o100000
    return z

def elf_pe(data,target):
    arm=target.endswith('arm64')
    if target.startswith('windows'):
        assert data[:2]==b'MZ';pe=struct.unpack_from('<I',data,0x3c)[0];assert data[pe:pe+4]==b'PE\0\0';assert struct.unpack_from('<H',data,pe+4)[0]==(0xaa64 if arm else 0x8664)
    else:assert data[:4]==b'\x7fELF' and data[4:6]==b'\x02\x01' and struct.unpack_from('<H',data,18)[0]==(183 if arm else 62)

def runtime(z,prefix):
    assert {n for n in z.namelist() if n.startswith(prefix+'lib/') and n.endswith('.jar')}=={prefix+d['path'] for d in deps}
    for d in deps:assert digest(z.read(prefix+d['path']))==d['sha256'],d['path']
    assert z.read(prefix+'DEPENDENCIES.json')==(ROOT/'DEPENDENCIES.json').read_bytes()
    with zipfile.ZipFile(__import__('io').BytesIO(z.read(prefix+'metals-server.jar'))) as mz:assert b'Main-Class: scala.meta.metals.Main' in mz.read('META-INF/MANIFEST.MF')

def legal(z):
    for n in ['LICENSE','LICENSE-GO.txt','LICENSE-GO-PATENTS.txt','LICENSE-THIRD-PARTY.md','LICENSE-THIRD-PARTY-NOTICES.zip','LICENSE-THIRD-PARTY-SOURCES.json']:
        assert z.read(n)==(ROOT/'plugin'/n).read_bytes(),n
assert len(deps)==161 and set(candidate['main']['binaries'])=={'linux-x64','windows-x64','linux-arm64','windows-arm64'}
for target,pin in candidate['main']['binaries'].items():
    p=OUT/pathlib.PurePosixPath(pin['url']).name;assert p.stat().st_size==pin['size'] and digest(p.read_bytes())==pin['sha256']
    if target in tracked['main']['binaries']:assert tracked['main']['binaries'][target]==pin
    with check_zip(p) as z:
        assert 'plugin.json' not in z.namelist() and not any(n.startswith('.winc-bin/') for n in z.namelist())
        name='metals.exe' if target.startswith('windows') else 'metals';elf_pe(z.read(name),target);assert (z.getinfo(name).external_attr>>16)&0o111
        runtime(z,'');legal(z)
    print(target,'archive hash/format/161 JARs/notice layout verified',flush=True)
with check_zip(OUT/f'winc-scala-metals-{version}.zip') as z:
    assert json.loads(z.read('plugin.json'))==portable and 'binaries' not in portable['main'];runtime(z,'runtime/');legal(z)
    for name,target in [('metals','linux-x64'),('metals.exe','windows-x64')]:elf_pe(z.read('runtime/'+name),target)
print('Combined x64 installer hash-independent layout, original JARs and native binaries verified')
