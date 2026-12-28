#!/usr/bin/env python3
"""Run pinned official Registry schema + actual manifest validator, locally only.
No registration, no fork, no PR. Pending architectures require explicit flag.
"""
import argparse,hashlib,importlib.util,json,pathlib,re,subprocess,sys,tempfile,tomllib,types,urllib.request
from jsonschema import Draft202012Validator
ROOT=pathlib.Path(__file__).resolve().parents[1]; REPO='EthanDot666/winc-scala-metals'; COMMIT='fd3fe2b435b58e2e415e23171deda5d56cf9fec2'
UPSTREAM={'schemas/plugin.schema.json':'0fffc61ef141f42bdcc3af13b02ad152eadcf829bf15a520923bda2f956d6407','schemas/registration.schema.json':'d2ff611c418fb929c98693ce55ddadb0df1ecc0090ad226f8a239970c486f3d7','registry/manifest.py':'9e165413a4261bcc99972cebdae2ee500110a36ac549e4bcc3d581b17b710629'}
p=argparse.ArgumentParser();p.add_argument('--schema-dir',type=pathlib.Path);p.add_argument('--candidate',type=pathlib.Path);p.add_argument('--allow-pending-architectures',action='store_true');p.add_argument('--output',type=pathlib.Path);p.add_argument('--commit');a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='official-winc-registry-') as tmp:
    d=pathlib.Path(tmp)
    for name,sha in UPSTREAM.items():
        if a.schema_dir:raw=(a.schema_dir/name).read_bytes()
        else:
            with urllib.request.urlopen(f'https://raw.githubusercontent.com/DEEIX-AI/winc-registry/{COMMIT}/{name}',timeout=60) as f:raw=f.read(1000000)
        assert hashlib.sha256(raw).hexdigest()==sha,name
        dest=d/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    # Exact audited upstream module only imports ROOT/json/jsonschema. Provide
    # the directory root rather than execute the rest of Registry application.
    package=types.ModuleType('pinned_registry');package.ROOT=d;package.__path__=[str(d/'registry')];sys.modules[package.__name__]=package
    spec=importlib.util.spec_from_file_location('pinned_registry.manifest',d/'registry/manifest.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    m=module.parse_manifest((ROOT/'plugins/scala-metals/plugin.json').read_bytes())
    pending=False;missing=[]
    try:module.validate_manifest(m,repository=REPO)
    except ValueError as e:
        targets=set(m['main']['binaries']);missing=sorted({'linux-arm64','windows-arm64'}-targets)
        if not a.allow_pending_architectures or not missing or str(e)!='Missing prebuilt programs — '+', '.join(missing) or not {'linux-x64','windows-x64'}<=targets or not targets<={'linux-x64','windows-x64','linux-arm64','windows-arm64'}:raise
        pending=True;print('OFFICIAL REGISTRY BLOCKER:',e)
    if a.candidate:
        module.validate_manifest(module.parse_manifest(a.candidate.read_bytes()),repository=REPO)
        print('Four-architecture experimental manifest schema + official coverage validated; does not assert native support.')
    commit=a.commit or subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();assert re.fullmatch('[0-9a-f]{40}',commit)
    proposal=f'''repository = "{REPO}"
owner_id = 374635107
repository_id = 1515079587
path = "plugins/scala-metals"
version = "{m['version']}"
commit = "{commit}"

[[authors]]
name = "Ethan Dot"
github = "EthanDot666"
'''
    Draft202012Validator(json.loads((d/'schemas/registration.schema.json').read_bytes())).validate(tomllib.loads(proposal))
    note='# LOCAL DRY-RUN ONLY; NOT SUBMITTED'+(' — BLOCKED: official Registry requires '+', '.join(missing) if pending else ' — official manifest/registration validation passed; review still required')+'\n'
    text=note+proposal;print('Pinned official Registry commit:',COMMIT);print(text,end='')
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text,encoding='utf-8')
