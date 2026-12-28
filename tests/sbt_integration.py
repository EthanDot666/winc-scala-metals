#!/usr/bin/env python3
"""Real Metals build-import + language-service test on synthetic Scala 2.12/sbt.
Run with a JDK 17+, network access to Maven Central, and ample time/disk. The test
does not touch a user's project or existing home/caches. Use a fresh run folder.
This tests the packaged LSP process, not the Windows Winc GUI."""
import argparse, json, os, pathlib, queue, re, signal, subprocess, sys, threading, time, urllib.parse, zipfile
parser=argparse.ArgumentParser()
parser.add_argument("--mode",choices=["sbt","bloop"],required=True)
parser.add_argument("--work",type=pathlib.Path,required=True)
parser.add_argument("--cache",type=pathlib.Path,required=True)
parser.add_argument("--timeout",type=int,default=420)
parser.add_argument("--metals-xms",type=int,default=128)
parser.add_argument("--metals-xmx",type=int,default=1024)
parser.add_argument("--bloop-xms",type=int,default=128)
parser.add_argument("--bloop-xmx",type=int,default=768)
parser.add_argument("--bloop-gc-profile",choices=["g1","upstream-zgc"],default="g1")
parser.add_argument("--long-idle",action="store_true",help="Complete semantics, naturally idle for 120s, sample at 0/30/60/120, then re-run semantics")
parser.add_argument("--verify-heap",action="store_true",help="Check the real JVM flags with jcmd on the current isolated process tree")
parser.add_argument("--strict-low-heap",action="store_true",help="Do not start an additional user sbt JVM if reduced-heap assertions fail")
parser.add_argument("--sbt-script",type=pathlib.Path,help="Explicit installed official sbt script (.bat on Windows)")
parser.add_argument("--no-shell-server",action="store_true",help="Use documented sbt flags to disable shell server auto-start in the test project; never require extra OS socket access")
parser.add_argument("--use-env-proxy",action="store_true",help="Use the test host's configured HTTP proxy and optional CA in a private trust store")
a=parser.parse_args()
if not 16<=a.metals_xms<=a.metals_xmx or not 256<=a.metals_xmx<=32768:parser.error("invalid Metals heap")
if not 16<=a.bloop_xms<=a.bloop_xmx or not 256<=a.bloop_xmx<=32768:parser.error("invalid Bloop heap")
root=pathlib.Path(__file__).resolve().parent.parent
windows=os.name=="nt"
launcher=pathlib.Path(os.environ.get("METALS_TEST_LAUNCHER",str(root/"plugin/runtime"/("metals.exe" if windows else "metals")))).resolve()
jdk=pathlib.Path(os.environ["JAVA_HOME"]).resolve()
java=jdk/"bin"/("java.exe" if windows else "java")
assert (jdk/"bin"/("javac.exe" if windows else "javac")).is_file()
work=a.work.resolve();work.mkdir(parents=True,exist_ok=False)
home=work/"home";home.mkdir();cache=a.cache.resolve();cache.mkdir(parents=True,exist_ok=True)
proj=work/"workspace";proj.mkdir();(proj/"project").mkdir()
(proj/".metals").mkdir();(proj/".metals/bsp.trace.json").touch()
src=proj/"src/main/scala/smoke";src.mkdir(parents=True)
(proj/"project/build.properties").write_text("sbt.version=1.12.0\n")
(proj/"build.sbt").write_text('''ThisBuild / scalaVersion := "2.12.20"
name := "metals-smoke"
libraryDependencies += "com.github.spinalhdl" %% "spinalhdl-core" % "1.12.0"
''')
repo_config=work/"repositories";repo_config.write_text("[repositories]\n  local\n  maven-central: https://repo.maven.apache.org/maven2\n")
opts=["-Xms128m","-Xmx768m","-XX:ActiveProcessorCount=4","-Dsbt.supershell=false",f"-Duser.home={home}",f"-Dsbt.repository.config={repo_config}","-Dsbt.override.build.repos=true",f"-Dsbt.boot.directory={cache/'sbt-boot'}",f"-Dsbt.global.base={home/'.sbt'}",f"-Dsbt.ivy.home={cache/'ivy'}"]
if a.no_shell_server:opts.extend(["-Dsbt.server.forcestart=true","-Dsbt.server.autostart=false"])
(proj/".jvmopts").write_text("\n".join(opts)+"\n")
if windows:
    # Native sbt local IPC: named pipe on Windows, never TCP.
    with (proj/"build.sbt").open("a") as f:f.write('\nGlobal / serverConnectionType := ConnectionType.Local\n')
lib=src/"Library.scala";lib.write_text("package smoke\nobject Library { def twice(x: Int): Int = x * 2; val answer = 42 }\n")
demo=src/"Demo.scala"
text='''package smoke
import spinal.core.Component
class Demo extends Component
object Usage {
  val twiceValue = Library.twice(21)
  val inferred = Library.answer
}
'''
demo.write_text(text)
(src/"Main.scala").write_text("package smoke\nobject Main extends App { println(Library.twice(21)) }\n")
env=dict(os.environ);env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/".config"),XDG_DATA_HOME=str(home/".local/share"),XDG_STATE_HOME=str(home/".local/state"),XDG_CACHE_HOME=str(cache/"xdg-cache"),COURSIER_CACHE=str(cache/"coursier"),COURSIER_REPOSITORIES="https://repo.maven.apache.org/maven2",JAVA_HOME=str(jdk),JAVA_TOOL_OPTIONS=" ".join([f"-Duser.home={home}",f"-Dsbt.repository.config={repo_config}","-Dsbt.override.build.repos=true",f"-Dsbt.boot.directory={cache/'sbt-boot'}",f"-Dsbt.global.base={home/'.sbt'}",f"-Dsbt.ivy.home={cache/'ivy'}","-XX:ActiveProcessorCount=4"]))
if windows:
    env.update(USERPROFILE=str(home),APPDATA=str(home/"AppData/Roaming"),LOCALAPPDATA=str(home/"AppData/Local"))
    for k in ("APPDATA","LOCALAPPDATA"):pathlib.Path(env[k]).mkdir(parents=True,exist_ok=True)
if a.no_shell_server:env["JAVA_TOOL_OPTIONS"]+=" -Dsbt.server.forcestart=true -Dsbt.server.autostart=false"
if a.use_env_proxy:
    proxy=urllib.parse.urlparse(env.get("HTTPS_PROXY") or env.get("https_proxy") or "")
    if proxy.scheme not in ("http","https") or not proxy.hostname or not proxy.port or proxy.username or proxy.password:
        raise ValueError("expected configured HTTP proxy without embedded credentials")
    # Apply the actual configured proxy, not an alternate network route.
    extra=[f"-Dhttps.proxyHost={proxy.hostname}",f"-Dhttps.proxyPort={proxy.port}",f"-Dhttp.proxyHost={proxy.hostname}",f"-Dhttp.proxyPort={proxy.port}"]
    cert=env.get("CODEX_PROXY_CERT")
    if cert and pathlib.Path(cert).is_file():
        import shutil
        store=work/"test-truststore"
        shutil.copyfile(jdk/"lib/security/cacerts",store)
        subprocess.run([str(jdk/"bin/keytool"),"-importcert","-noprompt","-alias","configured-test-ca","-file",cert,"-keystore",str(store),"-storepass","changeit"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        extra.extend([f"-Djavax.net.ssl.trustStore={store}","-Djavax.net.ssl.trustStorePassword=changeit"])
    env["JAVA_TOOL_OPTIONS"]+=" "+" ".join(extra)
# Exact Bloop Rifle 2.1.2 hardCodedDefaultJavaOpts (from the bundled exact
# upstream source classifier). Explicit heaps/CPU supplement the defaults;
# Metals replaces the list rather than appending it automatically.
upstream_bloop_options=["-Xss4m","-XX:MaxInlineLevel=20","-XX:+UseZGC","-XX:ZUncommitDelay=30","-XX:ZCollectionInterval=5","-XX:+IgnoreUnrecognizedVMOptions","-Dbloop.ignore-sig-int=true"]
bloop_properties=[f"-Xms{a.bloop_xms}m",f"-Xmx{a.bloop_xmx}m","-XX:ActiveProcessorCount=4"]
if a.bloop_gc_profile=="upstream-zgc":bloop_properties=upstream_bloop_options+bloop_properties
args=[str(launcher),"--jdk="+str(jdk),f"--min-heap={a.metals_xms}",f"--max-heap={a.metals_xmx}","--setting:string:autoImportBuilds=initial","--setting:string:targetBuildTool=sbt",
      "--setting:boolean:defaultBspToBuildTool="+str(a.mode=="sbt").lower(),
      "--setting:boolean:inlayHints.inferredTypes.enable=true",
      "--setting:array:bloopJvmProperties="+json.dumps(bloop_properties,separators=(",",":"))]
if a.sbt_script:
    script=a.sbt_script.resolve();assert script.is_file()
    args.append("--setting:string:sbtScript="+str(script))
trace=work/"protocol.jsonl";stderr=work/"stderr.log"
received=queue.Queue();events=[];observed={"configuration":False}
start=time.monotonic();import_peak={"rss_kib":0,"processes":[]};last_sample=0
with stderr.open("wb") as ferr, trace.open("w") as record:
    p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=ferr,cwd=proj,env=env,**({"creationflags":subprocess.CREATE_NEW_PROCESS_GROUP} if windows else {"start_new_session":True}))
    def send(data):
        raw=json.dumps(data,separators=(",",":")).encode()
        p.stdin.write(f"Content-Length: {len(raw)}\r\n\r\n".encode()+raw);p.stdin.flush()
        record.write(json.dumps({"client":data},ensure_ascii=False)+"\n");record.flush()
    def reader():
        try:
            while True:
                headers={}
                while True:
                    line=p.stdout.readline()
                    if not line:received.put(EOFError("Metals stdout closed"));return
                    if line in (b"\r\n",b"\n"):break
                    k,v=line.decode().strip().split(":",1);headers[k.lower()]=v.strip()
                n=int(headers["content-length"]);received.put(json.loads(p.stdout.read(n)))
        except Exception as e:received.put(e)
    threading.Thread(target=reader,daemon=True).start()
    def req(id,method,params=None):
        m=dict(jsonrpc="2.0",id=id,method=method)
        if params is not None:m["params"]=params
        send(m)
    def notify(method,params):send(dict(jsonrpc="2.0",method=method,params=params))
    def pump(timeout=.2):
        try:r=received.get(timeout=timeout)
        except queue.Empty:return None
        if isinstance(r,Exception):raise r
        record.write(json.dumps({"server":r},ensure_ascii=False)+"\n");record.flush()
        if "method" in r and "id" in r:
            method=r["method"]
            if method=="workspace/configuration":
                observed["configuration"]=True
                result=[{} if x.get("section") in ("metals","") else None for x in r["params"]["items"]]
            elif method=="workspace/workspaceFolders":result=[{"uri":proj.as_uri(),"name":"smoke"}]
            elif method=="workspace/applyEdit":result={"applied":False}
            elif method in ("client/registerCapability","client/unregisterCapability","window/workDoneProgress/create","workspace/semanticTokens/refresh","workspace/inlayHint/refresh","workspace/diagnostic/refresh"):result=None
            elif method=="window/showDocument":result={"success":False}
            else:
                send({"jsonrpc":"2.0","id":r["id"],"error":{"code":-32601,"message":"Method not found"}});return r
            send({"jsonrpc":"2.0","id":r["id"],"result":result})
        elif "method" in r:events.append(r)
        return r
    def response(id,max_wait=60):
        end=time.monotonic()+max_wait
        while time.monotonic()<end:
            r=pump(.5)
            if r and "method" not in r and r.get("id")==id:return r
        raise TimeoutError(f"response {id}")
    def check_oom(contents):
        # Only the isolated test logs. Stop promptly instead of consuming the full
        # timeout if a JVM reports a real allocation/heap failure.
        patterns=("java.lang.OutOfMemoryError","Java heap space","GC overhead limit exceeded","Could not reserve enough space for object heap","Native memory allocation (malloc) failed")
        if any(x.lower() in contents.lower() for x in patterns):raise RuntimeError("OOM/allocation failure in isolated test JVM")
    def await_log(markers,seconds):
        logfile=proj/".metals/metals.log";deadline=time.monotonic()+seconds;last=0;global last_sample
        while time.monotonic()<deadline:
            pump(.2)
            if time.monotonic()-last_sample>=2:
                last_sample=time.monotonic();ms=memory();total=sum(x["rss_kib"] for x in ms)
                if total>import_peak["rss_kib"]:import_peak.update(rss_kib=total,processes=ms)
            contents=logfile.read_text(errors="replace") if logfile.exists() else ""
            check_oom(contents)
            if stderr.exists():check_oom(stderr.read_text(errors="replace"))
            if all(m in contents for m in markers):return contents
            if "Failed to connect with build server, no functionality will work." in contents or "Creation of .bsp/sbt failed with exit code:" in contents or "Bloop install failed" in contents or ("Bloop" in contents and ("SocketException: Operation not permitted" in contents or "Could not connect to Bloop" in contents)):raise RuntimeError("build import failed; check the project Metals log")
            if time.monotonic()-last>=15:
                last=time.monotonic();lines=contents.splitlines();print(f"[{a.mode}] {int(last-start)}s",re.sub(r"(proxyHost|proxyPort|trustStorePassword)=[^ ]+",r"\1=<redacted>",lines[-1])[:220] if lines else "waiting for log",flush=True)
        raise TimeoutError(f"log markers {markers}\n{contents[-2000:]}")
    def position(line,needle,offset=0):return {"line":line,"character":text.splitlines()[line].index(needle)+offset}
    def q(id,method,params):
        req(id,method,params);result=response(id,100)
        if "error" in result:raise RuntimeError(f"{method}: {result['error']}")
        return result.get("result")
    snapshot_cache=(0,{})
    known_processes={}  # PID -> exact process identity; no commands printed
    def process_snapshot():
        global snapshot_cache
        if windows:
            if time.monotonic()-snapshot_cache[0]<2:return snapshot_cache[1]
            command="Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,WorkingSetSize,PrivatePageCount,CommandLine,Name,CreationDate | ConvertTo-Json -Compress"
            raw=subprocess.check_output(["powershell.exe","-NoProfile","-NonInteractive","-Command",command],encoding="utf-8",errors="replace",timeout=30)
            rows=json.loads(raw);rows=rows if isinstance(rows,list) else [rows]
            tree={int(x["ProcessId"]):(int(x["ParentProcessId"]),int(x["WorkingSetSize"] or 0)//1024,x["CommandLine"] or "",x["Name"] or "",str(x.get("CreationDate")),int(x["PrivatePageCount"])//1024 if x.get("PrivatePageCount") is not None else None) for x in rows}
            snapshot_cache=(time.monotonic(),tree);return tree
        lines=subprocess.check_output(["ps","-eo","pid,ppid,rss,comm,args"],text=True).splitlines()[1:]
        tree={}
        for line in lines:
            parts=line.strip().split(maxsplit=4)
            if len(parts)==5:tree[int(parts[0])]=(int(parts[1]),int(parts[2]),parts[4],parts[3],"",None)
        return tree
    def memory():
        tree=process_snapshot()
        ours={p.pid};changed=True
        while changed:
            found={pid for pid,(ppid,*_) in tree.items() if ppid in ours}
            changed=not found.issubset(ours);ours|=found
        # Include isolated daemon if it detached. Its command must carry this unique HOME.
        for pid,(ppid,rss,cmd,name,birth,private_commit) in tree.items():
            java_process=name.lower() in ("java","java.exe","javaw.exe")
            # Track isolated detached JVMs by both unique work path and executable.
            identity=(name,birth,cmd)
            if java_process and str(work).lower() in cmd.lower():ours.add(pid)
            if pid in known_processes and known_processes[pid]==identity:ours.add(pid)
        result=[]
        for pid in sorted(ours):
            if pid not in tree:continue
            ppid,rss,cmd,name,birth,private_commit=tree[pid]
            known_processes[pid]=(name,birth,cmd)
            label="launcher" if pid==p.pid else "child ("+name+")"
            if name.lower() in ("java","java.exe","javaw.exe"):
                if "metals-server.jar" in cmd:label="Metals JVM"
                elif re.search(r"\bbloop\.(?:Bloop|BloopServer|Server|rifle)\b",cmd):label="Bloop JVM"
                elif "xsbt.boot.Boot" in cmd and "-bsp" in cmd:label="sbt BSP relay JVM"
                elif "sbt-launch.jar" in cmd or "sbt.xMain" in cmd or "xsbt.boot.Boot" in cmd:label="sbt build JVM"
                else:label="other JVM"
            row={"pid":pid,"parent_pid":ppid,"role":label,"rss_kib":rss}
            if private_commit is not None:row["private_commit_kib"]=private_commit
            result.append(row)
        return result
    summary={"mode":a.mode,"platform":sys.platform,"memory_metric":"WorkingSetSize (KiB)" if windows else "RSS (KiB)","private_commit_metric":"Win32_Process.PrivatePageCount / 1024 (KiB; not resident)" if windows else None,"bloop_gc_profile":a.bloop_gc_profile,"long_idle":a.long_idle,"requested_heap_mib":{"metals":[a.metals_xms,a.metals_xmx],"bloop":[a.bloop_xms,a.bloop_xmx],"user_sbt":[128,768]},"bloop_jvm_properties":bloop_properties}
    def heap_probe(processes):
        results=[];expected={"Metals JVM":(a.metals_xms,a.metals_xmx),"Bloop JVM":(a.bloop_xms,a.bloop_xmx)}
        snapshot=process_snapshot()
        jcmd=jdk/"bin"/("jcmd.exe" if windows else "jcmd")
        for role,(xms,xmx) in expected.items():
            if role=="Bloop JVM" and a.mode!="bloop":continue
            selected=[p for p in processes if p["role"]==role]
            if len(selected)!=1:
                results.append({"role":role,"status":"missing or ambiguous JVM","count":len(selected),"verified":False});continue
            pid=selected[0]["pid"]
            cmd=snapshot.get(pid,(0,0,"","","",None))[2]
            # Never log a complete command line or arbitrary -D options.
            heap_args=re.findall(r'(?<!\S)"?(-X(?:ms|mx)\d+[kKmMgG]?)',cmd)
            out={"role":role,"pid":pid,"command_heap_args":heap_args,"requested_initial_mib":xms,"requested_max_mib":xmx,"verified":False}
            try:
                result=subprocess.run([str(jcmd),str(pid),"VM.flags"],capture_output=True,text=True,errors="replace",timeout=25)
                out["jcmd_exit"]=result.returncode
                flags=dict(re.findall(r'-(?:XX:)(InitialHeapSize|MaxHeapSize|SoftMaxHeapSize|ThreadStackSize|ActiveProcessorCount)=(\d+)',result.stdout))
                out["actual_vm_flags"]={k:int(v) for k,v in flags.items()}
                out["collectors"]=re.findall(r'-XX:\+(Use(?:G1|Z|Parallel|Serial|Shenandoah)GC)',result.stdout)
                out["verified"]=result.returncode==0 and int(flags.get("InitialHeapSize",-1))==xms*1024*1024 and int(flags.get("MaxHeapSize",-1))==xmx*1024*1024 and int(flags.get("ActiveProcessorCount",-1))==4
                # VM.flags without -all omits options whose value is default;
                # capture only the narrow allowlist, not private configuration.
                allflags=subprocess.run([str(jcmd),str(pid),"VM.flags","-all"],capture_output=True,text=True,errors="replace",timeout=25)
                wanted="UseG1GC|UseZGC|ZUncommit|ZUncommitDelay|ZCollectionInterval|ThreadStackSize|MaxInlineLevel|IgnoreUnrecognizedVMOptions"
                detailed=dict(re.findall(r"(?m)^\s*\S+\s+("+wanted+r")\s*:?=\s*(\S+)",allflags.stdout))
                out["gc_flags"]=detailed;out["jcmd_all_exit"]=allflags.returncode
                expected_gc="UseZGC" if role=="Bloop JVM" and a.bloop_gc_profile=="upstream-zgc" else "UseG1GC"
                out["verified"]=out["verified"] and allflags.returncode==0 and detailed.get(expected_gc)=="true"
                if expected_gc=="UseZGC":
                    out["verified"]=out["verified"] and detailed.get("ZUncommit")=="true" and int(detailed.get("ZUncommitDelay","-1"))==30 and float(detailed.get("ZCollectionInterval","-1"))==5.0
                if not out["verified"]:out["status"]="actual heap/GC/uncommit could not be verified or differs"
            except (OSError,ValueError,subprocess.TimeoutExpired) as exc:out["status"]=type(exc).__name__;out["verified"]=False
            results.append(out)
        return results
    try:
        req(0,"initialize",{"processId":os.getpid(),"rootUri":proj.as_uri(),"workspaceFolders":[{"uri":proj.as_uri(),"name":"smoke"}],"capabilities":{
            "general":{"positionEncodings":["utf-32","utf-16"]},
            "workspace":{"workspaceFolders":True,"configuration":True,"applyEdit":True,"workspaceEdit":{"documentChanges":True},"didChangeWatchedFiles":{"dynamicRegistration":True,"relativePatternSupport":True},"semanticTokens":{"refreshSupport":True},"inlayHint":{"refreshSupport":True},"diagnostics":{"refreshSupport":True}},
            "window":{"workDoneProgress":True,"showDocument":{"support":True}},
            "textDocument":{"publishDiagnostics":{"versionSupport":True,"tagSupport":{"valueSet":[1,2]},"dataSupport":True},"definition":{"linkSupport":True},"documentSymbol":{"hierarchicalDocumentSymbolSupport":True},"hover":{"contentFormat":["markdown","plaintext"]},"inlayHint":{"resolveSupport":{"properties":["tooltip","label.tooltip","label.location","textEdits"]}},"completion":{"contextSupport":True,"completionItem":{"snippetSupport":True,"insertReplaceSupport":True,"labelDetailsSupport":True,"documentationFormat":["markdown","plaintext"]}}}
        }})
        init=response(0,90);assert "error" not in init,init
        print("initialize",init["result"].get("serverInfo"),flush=True)
        notify("initialized",{})
        doc={"uri":demo.as_uri()}
        notify("textDocument/didOpen",{"textDocument":dict(doc,languageId="scala",version=1,text=text)})
        notify("textDocument/didOpen",{"textDocument":{"uri":lib.as_uri(),"languageId":"scala","version":1,"text":lib.read_text()}})
        contents=await_log(["Connected to build server","Imported build","indexed workspace"],a.timeout)
        assert observed["configuration"],"workspace/configuration not observed"
        summary["import_seconds"]=round(time.monotonic()-start,2)
        summary["peak_import_sample"]=dict(import_peak)
        # Indexing completion is NOT compilation completion. On Windows the
        # first compiler bridge may take >10s to build; do not issue PC queries
        # until the actual compile finishes, then sample after a quiet interval.
        contents=await_log(["time: compiled workspace in "],180)
        summary["initial_compile_completed_seconds"]=round(time.monotonic()-start,2)
        summary["peak_until_initial_compile"]=dict(import_peak)
        idle_until=time.monotonic()+15
        while time.monotonic()<idle_until:pump(.5)
        summary["memory_after_compile_15s"]=memory()
        if a.verify_heap:
            summary["actual_heap_evidence"]=heap_probe(summary["memory_after_compile_15s"])
            print("Actual JVM heap flags:",summary["actual_heap_evidence"],flush=True)
        summary["initial_compile_log"]=[x for x in contents.splitlines() if "compiling workspace" in x or "compiled workspace" in x or "Compilation completed" in x][-8:]
        summary["build_connection_log"]=[x for x in contents.splitlines() if "connected to build server" in x.lower() or "Imported build" in x or "indexed workspace" in x][-8:]
        if windows and a.mode=="sbt":
            # Evidence from the actual sbt endpoint (not merely targetBuildTool).
            active_files=list(proj.glob("target/**/active.json"))+list(home.glob(".sbt/**/active.json"))
            endpoints=[]
            for f in active_files:
                try:
                    data=json.loads(f.read_text());uri=data.get("uri","")
                    if uri:endpoints.append(uri)
                except (OSError,ValueError):pass
            summary["sbt_endpoints"]=endpoints
            local_logs=[line for line in contents.splitlines() if "sbt server started at local:" in line.lower()]
            summary["sbt_local_server_log"]=local_logs[-3:]
            if any(u.lower().startswith("tcp:") for u in endpoints) or "sbt server started at tcp:" in contents.lower():raise RuntimeError("unexpected TCP sbt endpoint")
            summary["named_pipe_evidence"]="local endpoint observed" if local_logs or any(u.lower().startswith("local:") or "pipe" in u.lower() for u in endpoints) else "explicit local config; endpoint log/file not observed"

        # Validate server identity using the real BSP trace response, not a user
        # preference (and do not upload the raw trace containing classpath data).
        trace_text=(proj/".metals/bsp.trace.json").read_text(errors="replace")
        display_names=re.findall(r'"displayName"\s*:\s*"([^"\r\n]+)"',trace_text)
        requested="bloop" if a.mode=="bloop" else "sbt"
        build_servers=[n for n in display_names if re.search(r"\b(?:bloop|sbt)\b",n,re.I)]
        proof={"requested_mode":a.mode,"server_display_names":build_servers[:16],"trace_has_build_targets":"workspace/buildTargets" in trace_text,"trace_has_initialize":"build/initialize" in trace_text}
        summary["transport_evidence"]=proof
        (work/"transport-evidence.json").write_text(json.dumps(proof,indent=2)+"\n")
        print("build import/index complete",summary["import_seconds"],summary["build_connection_log"],proof,flush=True)
        # Query the *call*, not the earlier variable name `twiceValue`. On the
        # first Windows run, definition on the declaration correctly returned
        # Demo.scala; that assertion was a test-position bug, not a server bug.
        call=position(4,"Library.twice",len("Library.")+1)
        failures=[]
        request_offset=0;document_version=1;restore_offset=0;semantic_stage="initial"
        if a.verify_heap and not all(x["verified"] for x in summary["actual_heap_evidence"]):failures.append("actual_heap_verification")
        def semantic(name,test):
            try:
                test();summary[name]="pass";print(name,"pass",flush=True)
            except Exception as e:
                summary[name]="fail";summary[name+"_error"]=repr(e)[:1400];failures.append(semantic_stage+":"+name);print(name,"fail",repr(e)[:300],flush=True)
            check_oom((proj/".metals/metals.log").read_text(errors="replace"))
        logpath=proj/".metals/metals.log"
        def hover():
            h=q(11+request_offset,"textDocument/hover",{"textDocument":doc,"position":call})
            summary["hover_excerpt"]=str(h)[:1200]
            assert h and "twice" in str(h) and "Int" in str(h),h
        def cross_definition():
            before=logpath.stat().st_size
            d=q(12+request_offset,"textDocument/definition",{"textDocument":doc,"position":call})
            summary["cross_file_definition_response"]=d
            with logpath.open("rb") as f:f.seek(before);delta=f.read().decode(errors="replace")
            fallback="Trying to guess the definition" in delta or "empty definition using pc" in delta
            summary["cross_file_definition_source"]="fallback logged" if fallback else "no fallback logged (specific PC vs semanticdb source not established)"
            assert d and "Library.scala" in str(d),d
        def dependency_definition():
            before=logpath.stat().st_size
            d=q(13+request_offset,"textDocument/definition",{"textDocument":doc,"position":position(2,"Component",2)})
            summary["spinal_dependency_definition_response"]=d
            with logpath.open("rb") as f:f.seek(before);delta=f.read().decode(errors="replace")
            summary["spinal_dependency_definition_source"]="fallback logged" if "Trying to guess the definition" in delta or "empty definition using pc" in delta else "no fallback logged (specific source not established)"
            assert d and ("Component.scala" in str(d) or "Component.class" in str(d)),d
        def completion():
            comp=q(14+request_offset,"textDocument/completion",{"textDocument":doc,"position":position(5,"answer",3),"context":{"triggerKind":1}})
            summary["completion_count"]=len(comp.get("items",[])) if isinstance(comp,dict) else len(comp or [])
            assert comp and "answer" in str(comp),str(comp)[:500]
        def inlays():
            hints=q(15+request_offset,"textDocument/inlayHint",{"textDocument":doc,"range":{"start":{"line":0,"character":0},"end":{"line":len(text.splitlines()),"character":0}}})
            summary["inlay_count"]=len(hints or [])
            assert hints and "Int" in str(hints),hints
        def diagnostics():
            global document_version,restore_offset
            bad=text.replace("val inferred = Library.answer","val inferred: String = Library.answer")
            events.clear();demo.write_text(bad);document_version+=1
            notify("textDocument/didChange",{"textDocument":{"uri":demo.as_uri(),"version":document_version},"contentChanges":[{"text":bad}]})
            notify("textDocument/didSave",{"textDocument":doc,"text":bad})
            try:
                deadline=time.monotonic()+100;diagnostic=None
                while time.monotonic()<deadline and not diagnostic:
                    pump(.5)
                    for ev in events:
                        if ev["method"]=="textDocument/publishDiagnostics" and urllib.parse.unquote(ev["params"]["uri"]).lower()==urllib.parse.unquote(demo.as_uri()).lower():
                            for diag in ev["params"]["diagnostics"]:
                                if diag.get("severity")==1 and ("type mismatch" in diag["message"].lower() or "required" in diag["message"].lower()):diagnostic=diag;break
                summary["diagnostic_notifications"]=sum(ev["method"]=="textDocument/publishDiagnostics" for ev in events)
                if diagnostic:summary["type_mismatch_excerpt"]=diagnostic.get("message","")[:1000]
                assert diagnostic,"missing type mismatch diagnostic"
            finally:
                events.clear();restore_offset=logpath.stat().st_size;document_version+=1
                demo.write_text(text);notify("textDocument/didChange",{"textDocument":{"uri":demo.as_uri(),"version":document_version},"contentChanges":[{"text":text}]})
                notify("textDocument/didSave",{"textDocument":doc,"text":text})
        semantic_tests=[("hover",hover),("cross_file_definition",cross_definition),("spinal_dependency_definition",dependency_definition),("completion",completion),("inlay_hints",inlays),("diagnostics",diagnostics)]
        def semantic_snapshot():
            prefixes=[name for name,_ in semantic_tests]+["diagnostic_notifications","type_mismatch_excerpt","inlay_count"]
            return {k:v for k,v in summary.items() if any(k==p or k.startswith(p+"_") for p in prefixes)}
        for name,fn in semantic_tests:semantic(name,fn)
        summary["memory_after_interactions"]=memory()
        print("semantic checks complete; working-set/RSS KiB",summary["memory_after_interactions"],flush=True)
        if a.long_idle:
            summary["initial_semantic"]=semantic_snapshot()
            if not failures:
                # Starting idle while recompilation is pending makes the GC
                # comparison invalid. Wait for fresh compile completion and
                # cleared diagnostics after restoring the deliberate mismatch.
                end=time.monotonic()+90;cleared=False;compiled=False
                while time.monotonic()<end and not(cleared and compiled):
                    pump(.5)
                    with logpath.open("rb") as f:f.seek(restore_offset);delta=f.read().decode(errors="replace")
                    check_oom(delta)
                    compiled="time: compiled workspace in " in delta
                    for ev in events:
                        if ev["method"]=="textDocument/publishDiagnostics" and urllib.parse.unquote(ev["params"]["uri"]).lower()==urllib.parse.unquote(demo.as_uri()).lower():
                            if not any(d.get("severity")==1 for d in ev["params"]["diagnostics"]):cleared=True
                            else:cleared=False
                summary["idle_precondition"]={"restored_compile_observed":compiled,"diagnostics_cleared":cleared}
                if not(compiled and cleared):failures.append("idle_precondition_not_verified")
                else:
                    idle_start=time.monotonic();samples=[]
                    for sec in [0,30,60,120]:
                        while time.monotonic()<idle_start+sec:pump(min(.5,max(.01,idle_start+sec-time.monotonic())))
                        sample=memory();row={"target_seconds":sec,"actual_seconds":round(time.monotonic()-idle_start,2),"processes":sample,"working_set_kib":sum(x["rss_kib"] for x in sample)}
                        if all("private_commit_kib" in x for x in sample):row["private_commit_kib"]=sum(x["private_commit_kib"] for x in sample)
                        samples.append(row);summary["natural_idle_samples"]=samples
                        print("natural idle",sec,"seconds",row,flush=True)
                        check_oom(logpath.read_text(errors="replace"))
                        if not all(any(x["role"]==role for x in sample) for role in ("Metals JVM","Bloop JVM")):raise RuntimeError("expected JVM disappeared during natural idle")
                    semantic_stage="reactivation";request_offset=100
                    # Clear prior status/details so a failure cannot masquerade
                    # as a successful result from the initial pass.
                    for key in list(semantic_snapshot()):summary.pop(key,None)
                    reactivate_start=time.monotonic()
                    for name,fn in semantic_tests:semantic(name,fn)
                    summary["reactivation_seconds"]=round(time.monotonic()-reactivate_start,2)
                    summary["reactivation_semantic"]=semantic_snapshot()
                    summary["memory_after_reactivation"]=memory()
        # Run an independent user-style sbt command while Metals is still live. It
        # may fail due to an environment lock; record the real result separately.
        # Do not increase memory pressure if a lower-heap profile already failed.
        if (a.strict_low_heap or a.long_idle) and failures:
            summary["concurrent_user_sbt"]={"skipped":"profile failed earlier assertions"}
        else:
            mjar=launcher.parent/"lib/org/scalameta/metals_2.13/1.6.9/metals_2.13-1.6.9.jar"
            sbtjar=work/"sbt-launch.jar"
            with zipfile.ZipFile(mjar) as z:sbtjar.write_bytes(z.read("sbt-launch.jar"))
            with (work/"user-sbt.log").open("wb") as tasklog:
                usercmd=[str(java),*opts,"-jar",str(sbtjar),"runMain smoke.Main"]
                userproc=subprocess.Popen(usercmd,cwd=proj,env=env,stdout=tasklog,stderr=subprocess.STDOUT)
                deadline=time.monotonic()+120;peak={"rss_kib":0,"processes":[]}
                while userproc.poll() is None and time.monotonic()<deadline:
                    pump(.5);ms=memory()
                    try:rr=process_snapshot().get(userproc.pid,(0,0,"","","",None))[1]
                    except Exception:rr=0
                    if userproc.pid in {x["pid"] for x in ms}:
                        for item in ms:
                            if item["pid"]==userproc.pid:item["role"]="user sbt JVM"
                    else:ms.append({"pid":userproc.pid,"role":"user sbt JVM","rss_kib":rr})
                    total=sum(x["rss_kib"] for x in ms)
                    if total>peak["rss_kib"]:peak={"rss_kib":total,"processes":ms}
                if userproc.poll() is None:userproc.terminate();userproc.wait(timeout=10)
                summary["concurrent_user_sbt"]={"exit":userproc.returncode,"sampled_peak":peak}
            check_oom((work/"user-sbt.log").read_text(errors="replace"))
            if userproc.returncode!=0:failures.append("concurrent_user_sbt")
        req(99,"shutdown");r=response(99,60);assert "error" not in r and r.get("result") is None,r
        notify("exit",{});p.stdin.close();assert p.wait(timeout=40)==0
        summary["shutdown"]="pass"
        time.sleep(3);summary["after_shutdown"]=memory()
        time.sleep(8);summary["after_shutdown_11s"]=memory()
        if failures:raise RuntimeError("semantic assertions failed: "+", ".join(failures))
    except Exception as e:
        summary["error"]=repr(e)
        print("FAIL",repr(e),flush=True)
        logfile=proj/".metals/metals.log"
        if logfile.exists():print(re.sub(r"(proxyHost|proxyPort|trustStorePassword)=[^ ]+",r"\1=<redacted>",logfile.read_text(errors="replace")[-3000:]),flush=True)
        raise
    finally:
        summary.setdefault("peak_import_sample",import_peak)
        if logpath:=proj/".metals/metals.log":
            if logpath.exists():summary["semantic_refresh_unsupported_logged"]="LanguageClient.refreshSemanticTokens(LanguageClient.java:189)" in logpath.read_text(errors="replace")
        if "memory_after_interactions" not in summary:summary["memory_at_end_or_failure"]=memory()
        (work/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
        # Only terminate the explicitly created process group (not unrelated Java).
        if windows:
            if p.poll() is None:
                subprocess.run(["taskkill.exe","/PID",str(p.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                p.wait(timeout=15)
        else:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.wait()
        print("summary",summary,flush=True)
