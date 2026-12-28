#!/usr/bin/env python3
"""Real Metals presentation compiler without any build target (not evidence
of working sbt BSP). Probe typed settings and semantic operations separately."""
import argparse,json,os,pathlib,queue,re,shutil,subprocess,threading,time,urllib.parse
p=argparse.ArgumentParser();p.add_argument("--work",type=pathlib.Path,required=True);p.add_argument("--cache",type=pathlib.Path,required=True);p.add_argument("--use-env-proxy",action="store_true");a=p.parse_args()
base=pathlib.Path(__file__).resolve().parent.parent
jdk=pathlib.Path(os.environ["JAVA_HOME"]).resolve();work=a.work.resolve();work.mkdir(parents=True,exist_ok=False)
home=work/"home";home.mkdir();proj=work/"workspace";proj.mkdir();cache=a.cache.resolve()
src=proj/"Demo.scala"
code="""object Demo {
  def twice(x: Int): Int = x * 2
  val inferred = twice(21)
  val same = Demo.twice(2)
}
"""
src.write_text(code)
env=dict(os.environ);env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/".config"),XDG_DATA_HOME=str(home/".local/share"),XDG_STATE_HOME=str(home/".local/state"),XDG_CACHE_HOME=str(cache/"xdg-cache"),COURSIER_CACHE=str(cache/"coursier"),COURSIER_REPOSITORIES="https://repo.maven.apache.org/maven2",JAVA_HOME=str(jdk),JAVA_TOOL_OPTIONS=f"-Duser.home={home} -XX:ActiveProcessorCount=4")
if a.use_env_proxy:
    proxy=urllib.parse.urlparse(env.get("HTTPS_PROXY") or env.get("https_proxy") or "")
    if proxy.scheme not in ("http","https") or not proxy.hostname or not proxy.port or proxy.username or proxy.password:raise ValueError("expected configured HTTP proxy without embedded credentials")
    extra=[f"-Dhttps.proxyHost={proxy.hostname}",f"-Dhttps.proxyPort={proxy.port}",f"-Dhttp.proxyHost={proxy.hostname}",f"-Dhttp.proxyPort={proxy.port}"]
    cert=env.get("CODEX_PROXY_CERT")
    if cert and pathlib.Path(cert).is_file():
        store=work/"test-truststore";shutil.copyfile(jdk/"lib/security/cacerts",store)
        subprocess.run([str(jdk/"bin/keytool"),"-importcert","-noprompt","-alias","configured-test-ca","-file",cert,"-keystore",str(store),"-storepass","changeit"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        extra.extend([f"-Djavax.net.ssl.trustStore={store}","-Djavax.net.ssl.trustStorePassword=changeit"])
    env["JAVA_TOOL_OPTIONS"]+=" "+" ".join(extra)
args=[str(base/"plugin/runtime/metals"),"--jdk="+str(jdk),"--max-heap=768","--setting:string:autoImportBuilds=off","--setting:string:fallbackScalaVersion=2.12.20","--setting:boolean:inlayHints.inferredTypes.enable=true"]
seen_config=False;results={};events=[];q=queue.Queue()
with (work/"stderr.log").open("wb") as log,(work/"protocol.jsonl").open("w") as record:
    proc=subprocess.Popen(args,env=env,cwd=proj,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log)
    def send(d):
        b=json.dumps(d,separators=(",",":")).encode();proc.stdin.write(f"Content-Length: {len(b)}\r\n\r\n".encode()+b);proc.stdin.flush()
        record.write(json.dumps({"client":d},ensure_ascii=False)+"\n");record.flush()
    def reader():
        try:
            while True:
                headers={}
                while True:
                    line=proc.stdout.readline()
                    if not line:q.put(EOFError());return
                    if line in (b"\r\n",b"\n"):break
                    k,v=line.decode().strip().split(":",1);headers[k.lower()]=v.strip()
                q.put(json.loads(proc.stdout.read(int(headers["content-length"]))))
        except Exception as e:q.put(e)
    threading.Thread(target=reader,daemon=True).start()
    def pump(timeout=.2):
        global seen_config
        try:r=q.get(timeout=timeout)
        except queue.Empty:return None
        if isinstance(r,Exception):raise r
        record.write(json.dumps({"server":r},ensure_ascii=False)+"\n");record.flush()
        if "method" in r and "id" in r:
            m=r["method"]
            if m=="workspace/configuration":
                seen_config=True;v=[{} if x.get("section")=="metals" else None for x in r["params"]["items"]]
            elif m=="workspace/workspaceFolders":v=[{"uri":proj.as_uri(),"name":"presentation"}]
            elif m in ("client/registerCapability","client/unregisterCapability","window/workDoneProgress/create","workspace/semanticTokens/refresh","workspace/inlayHint/refresh","workspace/diagnostic/refresh"):v=None
            elif m=="window/showDocument":v={"success":False}
            else:send({"jsonrpc":"2.0","id":r["id"],"error":{"code":-32601,"message":"Method not found"}});return r
            send({"jsonrpc":"2.0","id":r["id"],"result":v})
        elif "method" in r:events.append(r)
        return r
    def request(n,method,params=None,limit=120):
        frame=dict(jsonrpc="2.0",id=n,method=method)
        if params is not None:frame["params"]=params
        send(frame);until=time.monotonic()+limit
        while time.monotonic()<until:
            r=pump(.5)
            if r and "method" not in r and r.get("id")==n:return r
        raise TimeoutError(method)
    def note(method,params):send(dict(jsonrpc="2.0",method=method,params=params))
    d={"uri":src.as_uri()}
    try:
        init=request(0,"initialize",{"processId":os.getpid(),"rootUri":proj.as_uri(),"workspaceFolders":[{"uri":proj.as_uri(),"name":"presentation"}],"capabilities":{"general":{"positionEncodings":["utf-32","utf-16"]},"workspace":{"configuration":True,"workspaceFolders":True,"didChangeWatchedFiles":{"dynamicRegistration":True}},"textDocument":{"publishDiagnostics":{"versionSupport":True,"tagSupport":{"valueSet":[1,2]},"dataSupport":True},"hover":{"contentFormat":["markdown","plaintext"]},"definition":{"linkSupport":True},"completion":{"completionItem":{"snippetSupport":True}},"inlayHint":{"resolveSupport":{"properties":["tooltip"]}}},"window":{"workDoneProgress":True}}})
        assert init.get("result",{}).get("serverInfo",{}).get("version")=="1.6.9"
        note("initialized",{})
        note("textDocument/didOpen",{"textDocument":dict(d,languageId="scala",version=1,text=code)})
        pos={"line":2,"character":code.splitlines()[2].index("twice")+2}
        for n,method,params,key,check in [
            (1,"textDocument/hover",{"textDocument":d,"position":pos},"hover",lambda r:r and "twice" in str(r) and "Int" in str(r)),
            (2,"textDocument/definition",{"textDocument":d,"position":pos},"same_file_definition",lambda r:r and "Demo.scala" in str(r)),
            (3,"textDocument/completion",{"textDocument":d,"position":{"line":3,"character":code.splitlines()[3].index("twice")+3},"context":{"triggerKind":1}},"completion",lambda r:r and "twice" in str(r)),
            (4,"textDocument/inlayHint",{"textDocument":d,"range":{"start":{"line":0,"character":0},"end":{"line":5,"character":0}}},"inlay_hints",lambda r:r and "Int" in str(r))]:
            try:
                r=request(n,method,params)
                results[key]="pass" if check(r.get("result")) else "not verified"
                print(key,results[key],str(r)[:350],flush=True)
            except Exception as e:
                results[key]="not verified: "+str(e)
        # Distinguish parser diagnostics from typed build-target diagnostics.
        bad=code.replace("val inferred = twice(21)","val inferred = )")
        src.write_text(bad);note("textDocument/didChange",{"textDocument":dict(d,version=2),"contentChanges":[{"text":bad}]});note("textDocument/didSave",{"textDocument":d,"text":bad})
        until=time.monotonic()+15
        while time.monotonic()<until:
            pump(.2)
            errs=[x for r in events if r["method"]=="textDocument/publishDiagnostics" and r["params"].get("uri")==src.as_uri() for x in r["params"].get("diagnostics",[]) if x.get("severity")==1]
            if errs:break
        results["syntax_diagnostics"]="pass" if errs else "not verified"
        logfile=proj/".metals/metals.log";logs=logfile.read_text(errors="replace") if logfile.exists() else ""
        results["configuration_request"]=seen_config
        results["fallback_2_12_20_log"]=any("2.12.20" in line and ("presentation compiler" in line.lower() or "scala-library" in line) for line in logs.splitlines())
        results["no_build_target"]=any("no build target" in line.lower() for line in logs.splitlines())
        r=request(99,"shutdown",limit=30);assert r.get("result") is None and "error" not in r,r
        note("exit",{});proc.stdin.close();assert proc.wait(timeout=20)==0
        results["shutdown"]="pass"
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
        (work/"summary.json").write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n");print("summary",results,flush=True)
