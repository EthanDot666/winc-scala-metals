#!/usr/bin/env python3
"""Independent real sbt compile/runMain of the synthetic SpinalHDL source; does
not establish a successful BSP connection. Takes source from the earlier test,
copies only source/build files into a new temp project, and uses isolated
cache/home. Cloud proxy use is opt-in and uses its actual configured proxy."""
import argparse,json,os,pathlib,shutil,subprocess,time,urllib.parse,zipfile
p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);p.add_argument("--work",type=pathlib.Path,required=True);p.add_argument("--cache",type=pathlib.Path,required=True);p.add_argument("--use-env-proxy",action="store_true");a=p.parse_args()
base=pathlib.Path(__file__).resolve().parent.parent
jdk=pathlib.Path(os.environ["JAVA_HOME"]).resolve();work=a.work.resolve();work.mkdir(parents=True,exist_ok=False);cache=a.cache.resolve()
home=work/"home";home.mkdir()
project=work/"workspace";project.mkdir();(project/"project").mkdir()
shutil.copy(a.source/"build.sbt",project/"build.sbt");shutil.copy(a.source/"project/build.properties",project/"project/build.properties");shutil.copytree(a.source/"src",project/"src")
repo=work/"repositories";repo.write_text("[repositories]\n  local\n  maven-central: https://repo.maven.apache.org/maven2\n")
jar=work/"sbt-launch.jar"
with zipfile.ZipFile(base/"plugin/runtime/lib/org/scalameta/metals_2.13/1.6.9/metals_2.13-1.6.9.jar") as z:jar.write_bytes(z.read("sbt-launch.jar"))
env=dict(os.environ);env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/".config"),XDG_DATA_HOME=str(home/".local/share"),XDG_STATE_HOME=str(home/".local/state"),XDG_CACHE_HOME=str(cache/"xdg-cache"),COURSIER_CACHE=str(cache/"coursier"),COURSIER_REPOSITORIES="https://repo.maven.apache.org/maven2",JAVA_HOME=str(jdk))
opts=["-Xms128m","-Xmx768m","-XX:ActiveProcessorCount=4","-Dsbt.supershell=false",f"-Duser.home={home}",f"-Dsbt.repository.config={repo}","-Dsbt.override.build.repos=true",f"-Dsbt.boot.directory={cache/'sbt-boot'}",f"-Dsbt.global.base={home/'.sbt'}",f"-Dsbt.ivy.home={cache/'ivy'}","-Dsbt.server.forcestart=true","-Dsbt.server.autostart=false"]
if a.use_env_proxy:
    proxy=urllib.parse.urlparse(env.get("HTTPS_PROXY") or env.get("https_proxy") or "")
    if proxy.scheme not in ("http","https") or not proxy.hostname or not proxy.port or proxy.username or proxy.password:raise ValueError("expected configured HTTP proxy without embedded credentials")
    opts.extend([f"-Dhttps.proxyHost={proxy.hostname}",f"-Dhttps.proxyPort={proxy.port}",f"-Dhttp.proxyHost={proxy.hostname}",f"-Dhttp.proxyPort={proxy.port}"])
    cert=env.get("CODEX_PROXY_CERT")
    if cert and pathlib.Path(cert).is_file():
        store=work/"test-truststore";shutil.copyfile(jdk/"lib/security/cacerts",store)
        subprocess.run([str(jdk/"bin/keytool"),"-importcert","-noprompt","-alias","configured-test-ca","-file",cert,"-keystore",str(store),"-storepass","changeit"],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        opts.extend([f"-Djavax.net.ssl.trustStore={store}","-Djavax.net.ssl.trustStorePassword=changeit"])
start=time.monotonic();peak=0
with (work/"compile.log").open("wb") as log:
    j=subprocess.Popen([str(jdk/"bin/java"),*opts,"-jar",str(jar),"runMain smoke.Main"],cwd=project,env=env,stdout=log,stderr=subprocess.STDOUT)
    deadline=time.monotonic()+180
    while j.poll() is None and time.monotonic()<deadline:
        try:peak=max(peak,int(subprocess.check_output(["ps","-p",str(j.pid),"-o","rss="],text=True).strip()))
        except (ValueError,subprocess.SubprocessError):pass
        time.sleep(.5)
    if j.poll() is None:j.terminate();j.wait(timeout=15)
contents=(work/"compile.log").read_text(errors="replace")
assert j.returncode==0,contents[-3000:]
assert any(line.strip()=="42" for line in contents.splitlines()),contents[-1000:]
summary={"sbt_version":"1.12.0","scala_version":"2.12.20","spinalhdl_version":"1.12.0","command":"runMain smoke.Main","returncode":j.returncode,"output":"42","sampled_java_rss_peak_kib":peak,"duration_s":round(time.monotonic()-start,2)}
(work/"summary.json").write_text(json.dumps(summary,indent=2)+"\n");print(summary,flush=True)
