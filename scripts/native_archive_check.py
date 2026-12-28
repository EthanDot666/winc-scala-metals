#!/usr/bin/env python3
"""Materialize Winc 0.4.0's downloaded .winc-bin layout and test real native code."""
import hashlib,json,os,pathlib,platform,re,shutil,subprocess,sys,tempfile,urllib.request,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=pathlib.Path(sys.argv[1]).resolve();TARGET=sys.argv[2]
DATA={
'linux-x64':('Winc-0.4.0-linux-x64.deb',11899014,'b41f2f9d15b7cf090285f8a7755f0ee30917716e0a0eb7cd38a6a937068a4834'),
'linux-arm64':('Winc-0.4.0-linux-arm64.deb',11618642,'a47736f88c5cccdde5e934e643a658629de4a58f3d2072622b2f2c04d23d7f64'),
'windows-x64':('Winc-0.4.0-windows-x64-portable.zip',15005172,'04b994681547079e4b1af0cb527ea6e828e75900c58a777a395e724e471e2ada'),
'windows-arm64':('Winc-0.4.0-windows-arm64-portable.zip',14131597,'5c623de0228f4b5124c88c9393d2855d6cfe8dac93ab29c7383184696113d484'),
}
win=TARGET.startswith('windows');arch='arm64' if TARGET.endswith('arm64') else 'amd64'
assert (os.name=='nt')==win
actual_go=subprocess.check_output(['go','env','GOARCH'],text=True).strip();assert actual_go==arch,(actual_go,arch)
jdk=pathlib.Path(os.environ['JAVA_HOME']);java=jdk/'bin'/('java.exe' if win else 'java')
java_properties=subprocess.run([str(java),'-XshowSettings:properties','-version'],capture_output=True,text=True,check=True).stderr
java_arch=re.search(r'(?m)^\s*os\.arch\s*=\s*(\S+)',java_properties).group(1)
assert java_arch.lower() in ({'aarch64','arm64'} if arch=='arm64' else {'amd64','x86_64'}),(arch,java_arch)
print('Actual native Go arch',actual_go,'Java arch',java_arch,'Python',platform.machine(),flush=True)
print('Actual Java version:',subprocess.run([str(java),'-version'],capture_output=True,text=True,check=True).stderr,flush=True)
evidence=OUT/('native-evidence-'+TARGET);evidence.mkdir(exist_ok=True)
status={'target':TARGET,'native_go_arch':actual_go,'native_java_arch':java_arch,'java_version':subprocess.run([str(java),'-version'],capture_output=True,text=True,check=True).stderr,'steps':{}}
def mark(name,result):
    status['steps'][name]=result;(evidence/'status.json').write_text(json.dumps(status,indent=2)+"\n",encoding='utf-8')
mark('architecture','pass')
manifest=json.loads((OUT/'candidate-manifest-all.json').read_text());version=manifest['version'];asset=OUT/f'winc-scala-metals-{version}-{TARGET}.zip';pin=manifest['main']['binaries'][TARGET]
assert asset.stat().st_size==pin['size'] and hashlib.sha256(asset.read_bytes()).hexdigest()==pin['sha256']

def extract(path,dest):
    dest.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path) as z:
        for member in z.infolist():
            r=pathlib.PurePosixPath(member.filename);assert not r.is_absolute() and '..' not in r.parts and '\\' not in member.filename
            f=dest/r;f.parent.mkdir(parents=True,exist_ok=True)
            if member.is_dir():f.mkdir(exist_ok=True);continue
            with z.open(member) as src,f.open('wb') as dst:shutil.copyfileobj(src,dst)
            if not win:f.chmod((member.external_attr>>16)&0o777 or 0o644)

def check_cli(exe,folder):
    result=subprocess.run([str(exe),'plugin','check',str(folder)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
    print('Actual stable Winc check',folder.name,result.stdout,result.stderr,flush=True)
    assert result.returncode==0 and '0 errors, 0 warnings' in result.stdout+result.stderr

with tempfile.TemporaryDirectory(prefix='metals market test ') as td:
    tmp=pathlib.Path(td);filename,size,sha=DATA[TARGET];winc_archive=tmp/filename
    url=f'https://github.com/DEEIX-AI/Winc/releases/download/v0.4.0/{filename}'
    with urllib.request.urlopen(url,timeout=180) as r,winc_archive.open('wb') as f:shutil.copyfileobj(r,f)
    assert winc_archive.stat().st_size==size and hashlib.sha256(winc_archive.read_bytes()).hexdigest()==sha
    winc=tmp/'winc'
    if win:
        with zipfile.ZipFile(winc_archive) as z:z.extractall(winc)
        matches=list(winc.rglob('winc.exe'));assert len(matches)==1;exe=matches[0]
    else:
        subprocess.run(['dpkg-deb','-x',str(winc_archive),str(winc)],check=True);exe=winc/'usr/bin/winc'
    actual_version=subprocess.check_output([str(exe),'--version'],text=True,timeout=30).strip();assert '0.4.0' in actual_version,actual_version
    folder=tmp/'market source with spaces';shutil.copytree(ROOT/'plugins/scala-metals',folder);shutil.copyfile(OUT/'candidate-manifest-all.json',folder/'plugin.json')
    runtime=folder/'.winc-bin';extract(asset,runtime);(runtime/'.sha256').write_text(pin['sha256'])
    check_cli(exe,folder);mark('official_stable_market_manifest_check','pass')
    launcher=runtime/('metals.exe' if win else 'metals')
    # This is the exact program the materialized plugin would discover; no
    # hard-coded skipped folder or emulated launcher path.
    discovered=subprocess.check_output([str(launcher),'--launcher-path'],text=True,encoding='utf-8',errors='replace').strip().split('\t')[0]
    assert os.path.samefile(discovered,launcher),(discovered,launcher)
    subprocess.run([str(launcher),'--winc-main'],check=True,timeout=30)
    env=dict(os.environ,METALS_TEST_LAUNCHER=str(launcher))
    direct_args=[]
    arm_support=None
    if TARGET=='windows-arm64':
        arm_support=tempfile.TemporaryDirectory(prefix='arm-sbt-',dir=os.environ['RUNNER_TEMP'])
        arm_root=pathlib.Path(arm_support.name)
        # The default Bloop 2.1.2 process on native Windows ARM64 loads a
        # transitive x64 csjniutils DLL. Check direct, local named-pipe BSP.
        sbtzip=arm_root/'sbt.zip'
        with urllib.request.urlopen('https://github.com/sbt/sbt/releases/download/v1.12.0/sbt-1.12.0.zip',timeout=180) as fr, sbtzip.open('wb') as fw:shutil.copyfileobj(fr,fw)
        assert hashlib.sha256(sbtzip.read_bytes()).hexdigest()=='215b1dd4155a96cd839ab6dd7f42b781aa7606943cc2509ba0f44f7983dc5a92'
        sbtdest=arm_root/'sbt-nospace';extract(sbtzip,sbtdest)
        sbtscript=(sbtdest/'sbt/bin/sbt.bat').resolve()
        assert sbtscript.is_file() and not re.search(r'\s|%',str(sbtscript))
        sysroot=pathlib.Path(env['SYSTEMROOT'])
        env['PATH']=os.pathsep.join(map(str,[sbtscript.parent,jdk/'bin',sysroot/'System32',sysroot,sysroot/'System32/WindowsPowerShell/v1.0']))
        for key in ('SBT_HOME','SBT_OPTS','JAVA_OPTS','JDK_JAVA_OPTIONS','JAVA_TOOL_OPTIONS'):env.pop(key,None)
        found=subprocess.check_output([str(sysroot/'System32/where.exe'),'sbt.bat'],env=env,text=True).splitlines()
        assert [pathlib.Path(f).resolve() for f in found]==[sbtscript]
        env['METALS_TEST_SBT_SCRIPT']=str(sbtscript)
        direct_args=['--setting:string:targetBuildTool=sbt','--setting:boolean:defaultBspToBuildTool=true','--setting:string:sbtScript='+str(sbtscript)]
        def reject(label,args,case_env=env):
            # No Java started, no stdout LSP frame and actionable stderr.
            r=subprocess.run([str(launcher),'--jdk='+str(jdk)]+args,capture_output=True,text=True,encoding='utf-8',errors='replace',env=case_env,timeout=10)
            assert r.returncode==1 and not r.stdout and 'Windows ARM64 requires direct sbt BSP' in r.stderr,(label,r.returncode,r.stderr)
            print(label, 'rejected before JVM',flush=True)
        reject('default Bloop',[])
        reject('direct without script',direct_args[:-1])
        reject('direct with relative script',direct_args[:-1]+['--setting:string:sbtScript=sbt.bat'])
        spaced=arm_root/'spaced path';spaced.mkdir();shutil.copyfile(sbtscript,spaced/'sbt.bat')
        reject('direct spaced script',direct_args[:-1]+['--setting:string:sbtScript='+str(spaced/'sbt.bat')])
        reject('direct missing PATH',direct_args,dict(env,PATH=str(jdk/'bin')))
        conflict=arm_root/'other-sbt';conflict.mkdir();shutil.copyfile(sbtscript,conflict/'sbt.bat')
        reject('direct conflicting PATH',direct_args,dict(env,PATH=str(conflict)+os.pathsep+env['PATH']))
        reject('direct conflicting system property',direct_args,dict(env,JDK_JAVA_OPTIONS='-Dmetals.default-bsp-to-build-tool=false'))
        # Synthetic wrong-architecture PE metadata: no altered JAVA executable is
        # ever run. Actual native JDK is independently probed and used below.
        fake=arm_root/'wrong-arch-jdk';(fake/'bin').mkdir(parents=True)
        shutil.copyfile(jdk/'release',fake/'release')
        for n in ('java.exe','javac.exe'):
            data=bytearray((jdk/'bin'/n).read_bytes());offset=int.from_bytes(data[60:64],'little')
            assert data[offset:offset+4]==b'PE\0\0'
            data[offset+4:offset+6]=b'\x64\x86';(fake/'bin'/n).write_bytes(data)
        reject('direct wrong project JDK',direct_args+['--project-jdk='+str(fake)])
        mark('arm64_negative_preflight','8/8 pass')
    subprocess.run([str(launcher),'--check','--jdk='+str(jdk)]+direct_args,env=env,check=True,timeout=60)
    mark('discovery_and_jdk_check','pass')
    deps=subprocess.run([str(java),'-cp',str(runtime/'metals-server.jar'),str(ROOT/'tests/NativeDependenciesProbe.java')],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90)
    probe_log=deps.stdout+deps.stderr;(evidence/'native-dependency-probe.log').write_text(probe_log,encoding='utf-8');print(probe_log,flush=True)
    mark('native_dependency_probe',{'exit':deps.returncode,'optional_coursier_zstd_unavailable':'OPTIONAL_COURSIER_ZSTD_UNAVAILABLE' in probe_log})
    # The script probes real optional libraries as well as required paths;
    # continue the actual LSP/project independently to expose their outcome.
    subprocess.run([sys.executable,str(ROOT/'tests/lsp_smoke.py')],env=env,check=True,timeout=150)
    if TARGET=='windows-arm64':
        subprocess.run([sys.executable,str(ROOT/'tests/lsp_smoke.py')],env=dict(env,METALS_EXPECT_CONFIG_REJECT='1'),check=True,timeout=150)
        mark('arm64_live_lsp_override_rejection','pass')
    mark('real_market_lsp_smoke','pass')
    # Combined installer remains an x64 artifact (no market download needed).
    if arch=='amd64':
        combined=tmp/'combined installer';extract(OUT/f'winc-scala-metals-{version}.zip',combined);check_cli(exe,combined)
        packed=tmp/'winc-checked-combined.zip';subprocess.run([str(exe),'plugin','pack',str(combined),'-o',str(packed)],check=True,timeout=240)
        # The CLI's own repack is just a test, not the reproducible release asset.
        with zipfile.ZipFile(packed) as z:assert z.testzip() is None;assert 'plugin.json' in z.namelist();assert len([n for n in z.namelist() if n.startswith('runtime/lib/') and n.endswith('.jar')])==161, 'official CLI pack dropped runtime'
        portable_launcher=combined/'runtime'/('metals.exe' if win else 'metals');subprocess.run([sys.executable,str(ROOT/'tests/lsp_smoke.py')],env=dict(os.environ,METALS_TEST_LAUNCHER=str(portable_launcher)),check=True,timeout=150)
        mark('combined_x64_stable_check_pack_and_real_lsp','pass')
    # Real default Bloop integration on every architecture, from the market ZIP.
    # Use short isolated project/cache folders without spaces to avoid sbt path
    # parsing and UNIX-domain socket length hazards. No external user project.
    # On Linux the temporary directory is local to this workflow and no TCP.
    runner_temp=pathlib.Path(os.environ.get('RUNNER_TEMP',str(tmp.parent)))
    with tempfile.TemporaryDirectory(prefix='mkt-',dir=runner_temp) as sbt_dir:
        sbt_root=pathlib.Path(sbt_dir)
        mode='sbt' if TARGET=='windows-arm64' else 'bloop'
        extra=[]
        if mode=='sbt':extra=['--sbt-script',str(sbtscript)]
        proc=subprocess.run([sys.executable,str(ROOT/'tests/sbt_integration.py'),'--mode',mode,'--work',str(sbt_root/'work'),'--cache',str(sbt_root/'cache'),'--timeout','720']+extra,env=env,timeout=1200)
        # Preserve the narrow synthetic evidence even when a native upstream
        # library fails. Do not upload environment dumps or complete LSP traces.
        for name in ('summary.json','transport-evidence.json','stderr.log','user-sbt.log','workspace/.metals/metals.log'):
            f=sbt_root/'work'/name
            if f.is_file():shutil.copyfile(f,evidence/f.name)
        mark('real_synthetic_'+mode+'_integration',{'exit':proc.returncode})
        if proc.returncode:raise SystemExit(proc.returncode)
    if deps.returncode:raise SystemExit(deps.returncode)
    if arm_support:arm_support.cleanup()
print(TARGET,'official Winc stable CLI, native dependency/launcher, real Metals LSP and project BSP passed',flush=True)
