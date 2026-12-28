#!/usr/bin/env python3
"""Real two-client Bloop lifecycle probe. Synthetic isolated home/project only.
Uses upstream explicit stop command only after every other created client exits.
No killall, broad Java process termination, or TCP workaround."""
import argparse, json, os, pathlib, queue, re, subprocess, sys, threading, time, zipfile, hashlib, urllib.parse
p=argparse.ArgumentParser()
p.add_argument('--archive',type=pathlib.Path,required=True)
p.add_argument('--work',type=pathlib.Path,required=True)
p.add_argument('--sha256',required=True)
a=p.parse_args()
win=os.name=='nt';work=a.work.resolve();work.mkdir(parents=True,exist_ok=False)
home=work/'home';home.mkdir();cache=work/'cache';cache.mkdir();runtime=work/'runtime';runtime.mkdir()
assert hashlib.sha256(a.archive.read_bytes()).hexdigest()==a.sha256
with zipfile.ZipFile(a.archive) as z:
    assert z.testzip() is None
    for m in z.infolist():
        rel=pathlib.PurePosixPath(m.filename)
        assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in m.filename
        dest=runtime/rel
        if m.is_dir():dest.mkdir(parents=True,exist_ok=True);continue
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(m))
        if not win:dest.chmod((m.external_attr>>16)&0o777 or 0o644)
launcher=runtime/('metals.exe' if win else 'metals')
jdk=pathlib.Path(os.environ['JAVA_HOME']).resolve()
repo=work/'repositories';repo.write_text('[repositories]\n  local\n  maven-central: https://repo.maven.apache.org/maven2\n')
env=dict(os.environ,HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),XDG_DATA_HOME=str(home/'.local/share'),
         XDG_STATE_HOME=str(home/'.local/state'),XDG_CACHE_HOME=str(cache/'xdg'),COURSIER_CACHE=str(cache/'coursier'),
         COURSIER_REPOSITORIES='https://repo.maven.apache.org/maven2',JAVA_HOME=str(jdk),JAVA_TOOL_OPTIONS=' '.join([
             f'-Duser.home={home}',f'-Dsbt.repository.config={repo}','-Dsbt.override.build.repos=true',
             f'-Dsbt.boot.directory={cache/"boot"}',f'-Dsbt.global.base={home/".sbt"}',
             f'-Dsbt.ivy.home={cache/"ivy"}','-XX:ActiveProcessorCount=4']))
if win:
    env.update(USERPROFILE=str(home),APPDATA=str(home/'AppData/Roaming'),LOCALAPPDATA=str(home/'AppData/Local'))
    for k in ('APPDATA','LOCALAPPDATA'):pathlib.Path(env[k]).mkdir(parents=True,exist_ok=True)
settings=['--jdk='+str(jdk),'--max-heap=1024','--setting:string:autoImportBuilds=initial','--setting:string:targetBuildTool=sbt',
          '--setting:boolean:defaultBspToBuildTool=false','--setting:array:bloopJvmProperties='+json.dumps(['-Xms128m','-Xmx768m','-XX:ActiveProcessorCount=4'])]
summary={'platform':sys.platform,'archive_sha256':a.sha256,'stages':{},'explicit_stop_policy':'synthetic isolated home only; every other created client exited'}
clients=[]
def record(k,v):
    summary['stages'][k]=v
    (work/'lifecycle.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(k,v,flush=True)
def daemons():
    """Filter to exact synthetic root + Bloop Java main; never report command lines."""
    prefix=str(work).casefold();result=[]
    if win:
        command="Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | Select-Object ProcessId,ParentProcessId,WorkingSetSize,CreationDate,CommandLine | ConvertTo-Json -Compress"
        raw=subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],encoding='utf-8',errors='replace',timeout=30).strip()
        rows=json.loads(raw) if raw else [];rows=rows if isinstance(rows,list) else [rows]
        for x in rows:
            cmd=x.get('CommandLine') or ''
            if prefix in cmd.casefold() and re.search(r'\bbloop\.(?:Bloop|BloopServer|Server|rifle)\b',cmd):
                result.append({'pid':int(x['ProcessId']),'ppid':int(x['ParentProcessId']),'rss_kib':int(x['WorkingSetSize'] or 0)//1024,'birth':str(x.get('CreationDate'))})
    else:
        for line in subprocess.check_output(['ps','-eo','pid,ppid,rss,comm,args'],text=True).splitlines()[1:]:
            parts=line.split(None,4)
            if len(parts)!=5:continue
            pid,ppid,rss,comm,cmd=parts
            if comm!='java' or prefix not in cmd.casefold() or not re.search(r'\bbloop\.(?:Bloop|BloopServer|Server|rifle)\b',cmd):continue
            try:birth=pathlib.Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[-1].split()[19]
            except (OSError,IndexError):continue
            result.append({'pid':int(pid),'ppid':int(ppid),'rss_kib':int(rss),'birth':birth})
    return sorted(result,key=lambda x:x['pid'])
def identity(rows):return [(r['pid'],r['birth']) for r in rows]
def one_daemon():
    end=time.monotonic()+25
    while time.monotonic()<end:
        rows=daemons()
        if len(rows)==1:return rows
        time.sleep(1)
    raise RuntimeError('Expected exactly one isolated Bloop daemon, found '+str(len(rows)))

def project(name):
    proj=work/name;proj.mkdir();(proj/'project').mkdir()
    (proj/'project/build.properties').write_text('sbt.version=1.12.0\n')
    (proj/'build.sbt').write_text(f'ThisBuild / scalaVersion := "2.12.20"\nname := "{name}"\n')
    opts=['-Xms128m','-Xmx768m','-XX:ActiveProcessorCount=4','-Dsbt.supershell=false',f'-Duser.home={home}',
          f'-Dsbt.repository.config={repo}','-Dsbt.override.build.repos=true',f'-Dsbt.boot.directory={cache/"boot"}',
          f'-Dsbt.global.base={home/".sbt"}',f'-Dsbt.ivy.home={cache/"ivy"}']
    (proj/'.jvmopts').write_text('\n'.join(opts)+'\n')
    source=proj/'src/main/scala/probe';source.mkdir(parents=True)
    (source/'Library.scala').write_text('package probe\nobject Library { def twice(n: Int): Int = n * 2 }\n')
    (source/'Demo.scala').write_text('package probe\nobject Demo { val answer = Library.twice(21) }\n')
    (proj/'.metals').mkdir();(proj/'.metals/bsp.trace.json').touch()
    return proj

class Client:
    def __init__(self,proj,label):
        self.proj=proj;self.label=label;self.messages=queue.Queue();self.lock=threading.Lock()
        self.log=proj/'.metals/metals.log';self.log_start=self.log.stat().st_size if self.log.exists() else 0
        self.trace=proj/'.metals/bsp.trace.json';self.trace_start=self.trace.stat().st_size
        self.err=work/(label+'.stderr.log');self.ferr=self.err.open('wb')
        self.p=subprocess.Popen([str(launcher)]+settings,cwd=proj,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.ferr)
        self.seq=0;self.version=1;self.config=False;self.diag_no=0
        self.demo=proj/'src/main/scala/probe/Demo.scala';self.lib=self.demo.with_name('Library.scala')
        self.original=self.demo.read_text();self.doc={'uri':self.demo.as_uri()}
        clients.append(self);threading.Thread(target=self.reader,daemon=True).start()
    def send(self,m):
        raw=json.dumps(m,separators=(',',':')).encode()
        with self.lock:
            self.p.stdin.write(f'Content-Length: {len(raw)}\r\n\r\n'.encode()+raw);self.p.stdin.flush()
    def notify(self,method,params):self.send({'jsonrpc':'2.0','method':method,'params':params})
    def reader(self):
        try:
            while True:
                headers={}
                while True:
                    line=self.p.stdout.readline()
                    if not line:return
                    if line in (b'\r\n',b'\n'):break
                    k,v=line.decode().strip().split(':',1);headers[k.lower()]=v.strip()
                msg=json.loads(self.p.stdout.read(int(headers['content-length'])))
                if 'method' not in msg or 'id' not in msg:self.messages.put(msg);continue
                method=msg['method']
                if method=='workspace/configuration':
                    self.config=True;result=[{} if row.get('section')=='metals' else None for row in msg['params']['items']]
                elif method=='workspace/workspaceFolders':result=[{'uri':self.proj.as_uri(),'name':self.proj.name}]
                elif method=='workspace/applyEdit':result={'applied':False}
                elif method=='window/showDocument':result={'success':False}
                elif method in ('client/registerCapability','client/unregisterCapability','window/workDoneProgress/create','workspace/semanticTokens/refresh','workspace/inlayHint/refresh','workspace/diagnostic/refresh'):result=None
                else:
                    self.send({'jsonrpc':'2.0','id':msg['id'],'error':{'code':-32601,'message':'unsupported'}});continue
                self.send({'jsonrpc':'2.0','id':msg['id'],'result':result})
        except (OSError,ValueError,EOFError) as exc:self.messages.put(exc)
    def wait_msg(self,pred,timeout):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if self.p.poll() is not None and self.messages.empty():raise RuntimeError(self.label+' launcher exited')
            try:msg=self.messages.get(timeout=min(1,max(.01,end-time.monotonic())))
            except queue.Empty:continue
            if isinstance(msg,Exception):raise msg
            if pred(msg):return msg
        raise TimeoutError(self.label+' response timed out')
    def call(self,method,params=None,timeout=90):
        self.seq+=1;id=self.seq
        m={'jsonrpc':'2.0','id':id,'method':method}
        if params is not None:m['params']=params
        self.send(m);rsp=self.wait_msg(lambda r:r.get('id')==id and 'method' not in r,timeout)
        if 'error' in rsp:raise RuntimeError(f'{self.label} {method}: {rsp["error"]}')
        return rsp.get('result')
    def delta(self,path,offset):
        if not path.exists():return ''
        data=path.read_bytes()
        return data[offset if len(data)>=offset else 0:].decode(errors='replace')
    def start(self):
        init=self.call('initialize',{'processId':os.getpid(),'rootUri':self.proj.as_uri(),'workspaceFolders':[{'uri':self.proj.as_uri(),'name':self.proj.name}],
            'capabilities':{'workspace':{'configuration':True,'workspaceFolders':True,'applyEdit':True,'workspaceEdit':{'documentChanges':True},
            'didChangeWatchedFiles':{'dynamicRegistration':True,'relativePatternSupport':True}},'window':{'workDoneProgress':True},
            'textDocument':{'hover':{'contentFormat':['markdown','plaintext']},'definition':{'linkSupport':True}}}})
        supported=init['capabilities']['executeCommandProvider']['commands']
        assert any(c.endswith('build-disconnect') for c in supported) and any(c.endswith('build-disconnect-and-shutdown') for c in supported)
        self.notify('initialized',{})
        for source in (self.demo,self.lib):self.notify('textDocument/didOpen',{'textDocument':{'uri':source.as_uri(),'languageId':'scala','version':1,'text':source.read_text()}})
        end=time.monotonic()+240
        while time.monotonic()<end:
            delta=self.delta(self.log,self.log_start);trace=self.delta(self.trace,self.trace_start)
            if ('Failed to connect with build server' in delta or 'Bloop install failed' in delta):raise RuntimeError(self.label+' failed build import')
            if self.config and 'connected to build server: bloop' in delta.lower() and 'indexed workspace' in delta and 'workspace/buildTargets' in trace:
                break
            if self.p.poll() is not None:raise RuntimeError(self.label+' launcher exited during import')
            time.sleep(.5)
        else:raise TimeoutError(self.label+' import not confirmed')
        record(self.label+"_import_evidence",{"workspaceConfig":True,"connectedBloop":True,"indexedWorkspace":True,"traceBuildTargets":True})
        # Real compiler/semantic verification, not just fallback PC.
        self.diagnostics()
        self.hover()
        return {'build_import':True,'trace_build_targets':True,'config':True,'hover_definition':True,'compile_diagnostic':True}
    def hover(self):
        pos={'line':1,'character':self.original.splitlines()[1].index('twice')+2}
        h=self.call('textDocument/hover',{'textDocument':self.doc,'position':pos})
        assert h and 'twice' in str(h) and 'Int' in str(h),(self.label,h)
        d=self.call('textDocument/definition',{'textDocument':self.doc,'position':pos})
        assert d and 'Library.scala' in str(d),(self.label,d)
    def diagnostics(self):
        trace_start=self.trace.stat().st_size
        log_start=self.log.stat().st_size if self.log.exists() else 0
        def same_uri(r):
            return urllib.parse.unquote(r.get('params',{}).get('uri','')).casefold()==urllib.parse.unquote(self.demo.as_uri()).casefold()
        bad=self.original.replace('val answer =','val answer: String =')
        self.demo.write_text(bad);self.version+=1
        self.notify('textDocument/didChange',{'textDocument':dict(self.doc,version=self.version),'contentChanges':[{'text':bad}]})
        self.notify('textDocument/didSave',{'textDocument':self.doc,'text':bad})
        try:
            self.wait_msg(lambda r:r.get('method')=='textDocument/publishDiagnostics' and same_uri(r)
                and any(d.get('severity')==1 and ('type mismatch' in d.get('message','').lower() or 'required' in d.get('message','').lower()) for d in r['params'].get('diagnostics',[])),120)
        finally:
            self.demo.write_text(self.original);self.version+=1
            self.notify('textDocument/didChange',{'textDocument':dict(self.doc,version=self.version),'contentChanges':[{'text':self.original}]})
            self.notify('textDocument/didSave',{'textDocument':self.doc,'text':self.original})
        self.wait_msg(lambda r:r.get('method')=='textDocument/publishDiagnostics' and same_uri(r)
            and not any(d.get('severity')==1 for d in r['params'].get('diagnostics',[])),120)
        self.diag_no+=1
        key=f'{self.label}_bsp_compile_{self.diag_no}'
        end=time.monotonic()+45
        while time.monotonic()<end:
            trace_delta=self.delta(self.trace,trace_start);log_delta=self.delta(self.log,log_start)
            evidence={'compileRequestCount':trace_delta.count('buildTarget/compile'),
                      'bspDiagnosticsCount':trace_delta.count('build/publishDiagnostics'),
                      'compileStatusCode':bool(re.search(r'"statusCode"\s*:\s*[123]',trace_delta)),
                      'compileTimingLog':bool(re.search(r'time: compiled [^\r\n]+ in ',log_delta))}
            # Names depend on actual workspace, not the test folder named
            # "workspace" used by the other single-project regression suite.
            if evidence['compileRequestCount'] and (evidence['compileTimingLog'] or evidence['compileStatusCode'] or evidence['bspDiagnosticsCount']):
                record(key,evidence);return
            time.sleep(.5)
        record(key,evidence)
        raise TimeoutError(self.label+' real BSP compilation not observed')
    def command(self,id):return self.call('workspace/executeCommand',{'command':'metals.'+id,'arguments':[]},90)
    def close(self):
        assert self.call('shutdown',timeout=60) is None
        self.notify('exit',{});self.p.stdin.close();assert self.p.wait(timeout=45)==0
        self.ferr.close()
    def cleanup(self):
        # Only private launcher handles created here. The isolated runner owns
        # any detached daemons; never signal discovered/shared Java PIDs.
        if self.p.poll() is None:self.p.kill();self.p.wait(timeout=15)
        if not self.ferr.closed:self.ferr.close()

try:
    pa=project('workspace-a');pb=project('workspace-b')
    a1=Client(pa,'a1');record('a1_initial',a1.start())
    original=one_daemon();record('a1_daemon',original)
    a1.close();time.sleep(3);record('a1_after_shutdown_3s',daemons());time.sleep(8);left=daemons();record('a1_after_shutdown_11s',left)
    # Reset only synthetic log evidence before reopening the *same* workspace;
    # preserve its actual Bloop configuration and Metals databases/caches.
    logfile=pa/'.metals/metals.log'
    if logfile.exists():logfile.rename(work/'a1.metals.log')
    (pa/'.metals/bsp.trace.json').write_bytes(b'')
    a2=Client(pa,'a2');record('same_workspace_reopen',a2.start())
    reopened=one_daemon();record('same_workspace_daemon',reopened)
    record('same_workspace_reuses_daemon',identity(original)==identity(reopened))
    if not win:assert identity(original)==identity(reopened),'Linux did not reuse shared daemon'
    b=Client(pb,'b');record('independent_workspace_b',b.start())
    shared=one_daemon();assert identity(shared)==identity(reopened)
    record('two_clients_one_daemon',shared)
    a2.command('build-disconnect');b.diagnostics();b.hover()
    after_disconnect=one_daemon();assert identity(after_disconnect)==identity(shared)
    record('disconnect_a_b_unaffected',after_disconnect)
    a2.close();time.sleep(3);record('shared_after_a_close_3s',daemons())
    time.sleep(8);record('shared_after_a_close_11s',daemons())
    try:
        b.diagnostics();b.hover()
        current=one_daemon();record('b_compile_after_a_close',{'pass':True,'same_daemon':identity(current)==identity(shared),'daemon':current})
    except Exception as exc:
        if not win:raise
        record('b_compile_after_a_close',{'pass':False,'error':type(exc).__name__})
        # This proves possible shared Windows lifecycle impact. Only try
        # normal reconnect of the remaining synthetic client, not a stop.
        b.command('build-connect');b.diagnostics();b.hover()
        record('b_reconnect_after_a_close',one_daemon())
    assert all(c.p.poll() is not None for c in clients if c is not b)
    record('explicit_stop_precondition',{'only_remaining_created_client':'b','daemon':one_daemon(),'isolated_home':True})
    # This exact global stop is tested ONLY on the isolated runner after all
    # other created clients have exited. Production ownership is not inferred.
    b.command('build-disconnect-and-shutdown')
    time.sleep(3);record('after_explicit_stop_3s',daemons());time.sleep(8);remaining=daemons();record('after_explicit_stop_11s',remaining)
    assert not remaining,'upstream stop did not exit isolated Bloop'
    b.close();record('b_shutdown','pass')
    summary['status']='pass'
except Exception as exc:
    summary['status']='failure';summary['error']=repr(exc)
    raise
finally:
    for c in clients:c.cleanup()
    (work/'lifecycle.json').write_text(json.dumps(summary,indent=2)+'\n')
