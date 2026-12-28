#!/usr/bin/env python3
"""Real packaged Metals stdio smoke using capabilities Winc 0.4.0 declares.
No editor GUI, network-free initialize/shutdown; no build import is asserted."""
import json, os, pathlib, queue, subprocess, sys, tempfile, threading, time
root=pathlib.Path(__file__).resolve().parent.parent
launcher=pathlib.Path(os.environ.get("METALS_TEST_LAUNCHER",str(root/"plugin/runtime"/("metals.exe" if os.name=="nt" else "metals")))).resolve()
jdk=os.environ["JAVA_HOME"]
reject_override=os.environ.get("METALS_EXPECT_CONFIG_REJECT")=="1"
with tempfile.TemporaryDirectory(prefix="metals-smoke-") as path:
    folder=pathlib.Path(path); source=folder/"Demo.scala"
    source.write_text("object Demo { def twice(x: Int): Int = x * 2 }\n")
    errorlog=folder/"stderr.log"
    jdkpath=pathlib.Path(jdk)
    assert (jdkpath/"bin"/("java.exe" if os.name=="nt" else "java")).exists()
    args=[str(launcher),"--jdk="+jdk,"--max-heap=768","--setting:string:autoImportBuilds=off",
          "--setting:boolean:defaultBspToBuildTool=true","--setting:string:targetBuildTool=sbt",
          "--setting:boolean:inlayHints.inferredTypes.enable=true","--setting:number:worksheetScreenWidth=100"]
    if os.environ.get("METALS_TEST_SBT_SCRIPT"):args.append("--setting:string:sbtScript="+os.environ["METALS_TEST_SBT_SCRIPT"])
    received=queue.Queue()
    with errorlog.open("wb") as stderr:
        p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr,cwd=folder)
        def send(data):
            raw=json.dumps(data,separators=(",",":")).encode()
            p.stdin.write(f"Content-Length: {len(raw)}\r\n\r\n".encode()+raw);p.stdin.flush()
        def reader():
            try:
                while True:
                    headers={}
                    while True:
                        line=p.stdout.readline()
                        if not line: return
                        if line in (b"\r\n",b"\n"):break
                        k,v=line.decode().strip().split(":",1);headers[k.lower()]=v.strip()
                    n=int(headers["content-length"])
                    received.put(json.loads(p.stdout.read(n)))
            except Exception as e:received.put(e)
        threading.Thread(target=reader,daemon=True).start()
        seen_config=False
        def req(id,method,params=None):
            m=dict(jsonrpc="2.0",id=id,method=method)
            if params is not None:m["params"]=params
            send(m)
        def next_response(id=None,limit=80):
            global seen_config
            deadline=time.monotonic()+limit
            while time.monotonic()<deadline:
                try:r=received.get(timeout=max(.05,deadline-time.monotonic()))
                except queue.Empty:raise TimeoutError(str(id))
                if isinstance(r,Exception):raise r
                if "method" in r and "id" in r:
                    if r["method"]=="workspace/configuration":
                        seen_config=True
                        # Explicit host overrides must survive bridge; test sets default
                        # autoImport off so startup never silently triggers build import.
                        result=[({"autoImportBuilds":"off","defaultBspToBuildTool":False} if reject_override else {"autoImportBuilds":"off"}) if x.get("section")=="metals" else None for x in r["params"]["items"]]
                    elif r["method"]=="workspace/workspaceFolders":result=[{"uri":folder.as_uri(),"name":"smoke"}]
                    elif r["method"]=="workspace/applyEdit":result={"applied":False}
                    else:result=None
                    send({"jsonrpc":"2.0","id":r["id"],"result":result})
                    if id is None and seen_config:return r
                if id is not None and "method" not in r and r.get("id")==id:return r
            raise TimeoutError(str(id))
        try:
            req(0,"initialize",{"processId":os.getpid(),"rootUri":folder.as_uri(),"workspaceFolders":[{"uri":folder.as_uri(),"name":"smoke"}],"capabilities":{
                "general":{"positionEncodings":["utf-32","utf-16"]},
                "workspace":{"configuration":True,"workspaceFolders":True,"applyEdit":True,"workspaceEdit":{"documentChanges":True},
                    "didChangeWatchedFiles":{"dynamicRegistration":True,"relativePatternSupport":True}},
                "window":{"workDoneProgress":True,"showDocument":{"support":True}},
                "textDocument":{"hover":{"contentFormat":["markdown","plaintext"]},"definition":{"linkSupport":True},"documentSymbol":{"hierarchicalDocumentSymbolSupport":True},"completion":{"completionItem":{"snippetSupport":True}}}
            }})
            r=next_response(0);assert "error" not in r,r
            result=r["result"];assert result["capabilities"]["hoverProvider"],r
            print("initialize:",result.get("serverInfo"),flush=True)
            send({"jsonrpc":"2.0","method":"initialized","params":{}})
            next_response(None)
            assert seen_config
            print("workspace/configuration request observed; Winc response relayed",flush=True)
            if reject_override:
                assert p.wait(timeout=30)==1
                assert "Default Bloop is not supported" in errorlog.read_text(errors="replace")
                print("Conflicting host workspace configuration rejected without rewriting",flush=True)
            else:
                req(9,"shutdown");r=next_response(9);assert "error" not in r and r.get("result") is None,r
                send({"jsonrpc":"2.0","method":"exit"});p.stdin.close()
                assert p.wait(timeout=30)==0
                print("shutdown/exit: null, clean exit",flush=True)
        finally:
            if p.poll() is None:p.kill();p.wait()
            print(errorlog.read_text(errors="replace")[-1200:],file=sys.stderr)
