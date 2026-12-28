from pathlib import Path
import json
p=Path("plugin")
settings=[];args=[];en={};zh={}
def s(key,title,desc,kind,default=None,lang_title=None,lang_desc=None,**kw):
    en[key+".title"]=title;en[key+".description"]=desc
    zh[key+".title"]=lang_title or title;zh[key+".description"]=lang_desc or desc
    x=dict(key=key,title="%"+key+".title%",description="%"+key+".description%",type=kind,page="languageServers")
    if default is not None:x["default"]=default
    x.update(kw);settings.append(x)
def a(key,typ,name=None):
    args.append("--setting:"+typ+":"+(name or key)+"=${setting:"+key+"}")
cmd={"windows":"${plugin:dir}/runtime/metals.exe","linux":"${plugin:dir}/runtime/metals"}
disc=lambda mode:dict(command=cmd,args=[mode],shell=False)
s("launcherPath","Runtime • Bundled launcher","Auto uses standard Winc install directory. Portable/nonstandard Winc: open the menu and select Bundled Metals 1.6.9, detected from this plugin.", "choice","",lang_title="运行环境 · Metals 启动器",lang_desc="默认标准 Winc 插件目录。若使用便携版或自定义数据目录，展开此选项并选择自动发现的 Bundled Metals 1.6.9（只需一次）。",discover=dict(browse="file",command=disc("--launcher-path"),auto={"windows":"~/AppData/Roaming/winc/plugins/ethan.scala-metals/runtime/metals.exe","linux":"~/.config/winc/plugins/ethan.scala-metals/runtime/metals"}))
s("jdkPath","Runtime • Metals JDK","Auto: JAVA_HOME, PATH, then common installed JDK 17+. Choose a detected directory or Browse.", "choice","",lang_title="运行环境 · Metals JDK 目录",lang_desc="自动按 JAVA_HOME、PATH、常见 JDK 安装目录选择 17 及以上版本。可选已发现项目，或浏览手动选目录。",discover=dict(browse="folder",command=disc("--list-jdks")))
s("projectJdkPath","Runtime • Project JDK","Optional separate JDK 8+ for indexing/build tooling. Empty uses Metals JDK.","choice","",lang_title="运行环境 · 工程 JDK",lang_desc="可选：索引工程/构建工具使用不同 JDK 8 及以上版本；留空继承 Metals JDK。",discover=dict(browse="folder",command=disc("--list-project-jdks")))
s("minHeapMiB","JVM • Initial heap (MiB)","Metals JVM -Xms; independent of sbt/Bloop.", "number",128,lang_title="JVM · 初始堆大小（MiB）",lang_desc="Metals JVM 的 -Xms，不限制 sbt/Bloop。",min=16,max=32768,integer=True)
s("maxHeapMiB","JVM • Maximum heap (MiB)","Metals JVM -Xmx. Not the total memory limit of Java, sbt and Bloop.", "number",1024,lang_title="JVM · 最大堆大小（MiB）",lang_desc="Metals JVM 的 -Xmx，不是 Java 原生内存、sbt 和 Bloop 的总内存上限。",min=256,max=32768,integer=True)
s("extraJvmOptions","JVM • Extra serverProperties","JSON array of individual flags, e.g. [\"-XX:+UseG1GC\"]; heap has separate fields.","string","[]",lang_title="JVM · 额外启动参数（serverProperties）",lang_desc="JSON 字符串数组，例如 [\"-XX:+UseG1GC\"]。不写 -Xms/-Xmx，使用专用堆设置。",multiline=True)
s("disableShowMessageRequest","Winc compatibility • Skip server prompts","Use -Dmetals.disable-show-message-request=true. Winc 0.4.0 does not implement all interactive Metals prompts.","boolean",True,lang_title="兼容性 · 禁用 Metals 弹窗请求",lang_desc="为 Winc 0.4.0 设置 -Dmetals.disable-show-message-request=true；避免未实现的交互请求阻塞。")
for key,flag in [("jdkPath","jdk"),("projectJdkPath","project-jdk"),("minHeapMiB","min-heap"),("maxHeapMiB","max-heap"),("extraJvmOptions","jvm-options"),("disableShowMessageRequest","disable-show-message-request")]:
    args.append("--"+flag+"=${setting:"+key+"}")
def server(key,typ,default,title,desc,zt,zd,**kw):
    wtype={"string":"string","file":"file","folder":"folder","choice":"choice","boolean":"boolean","number":"number","array":"string","object":"string"}[typ]
    if typ in ("array","object"):kw["multiline"]=True
    s(key,title,desc,wtype,default,lang_title=zt,lang_desc=zd,**kw)
    a(key,typ if typ in ("array","object","boolean","number") else "string")
server("autoImportBuilds","choice","initial","Build • Automatic import","initial imports on first open; all also reimports after definition changes (can launch builds).","构建 · 自动导入","initial 仅首次；all 在构建定义变化后也导入（可能启动构建进程）。",options=["off","initial","all"])
server("targetBuildTool","choice","sbt","Build • Target build tool","Auto (empty) lets Metals detect; sbt selection matches the SpinalHDL workflow.","构建 · 首选构建工具","默认 sbt（适合 SpinalHDL）；auto 表示自动识别。",options=["auto","sbt","mill","scala-cli","gradle","mvn","bazel","deder"])
server("defaultBspToBuildTool","boolean",False,"Build • Prefer native build-tool BSP","true prefers the chosen build tool's BSP server rather than Bloop when applicable. Native Windows ARM64: required with sbt, local BSP and no-space sbt.bat.","构建 · 优先原生 BSP","可用时优先所选构建工具的原生 BSP（例如 sbt），不默认走 Bloop。Windows ARM64 必须启用，选择 sbt、本地 BSP 和无空格 sbt.bat。")
server("bloopSbtAlreadyInstalled","boolean",False,"Build • sbt-bloop already installed","Only enable if the project already provides sbt-bloop.","构建 · 已安装 sbt-bloop","仅在工程本身已配置 sbt-bloop 时开启。")
server("bloopVersion","string","","Build • Bloop version","Empty uses Metals default (2.1.2 in VS Code schema).","构建 · Bloop 版本","留空使用 Metals 默认版本。")
server("bloopJvmProperties","array","","Build • Bloop JVM properties","Optional JSON string array; distinct from Metals JVM options. Empty uses defaults.","构建 · Bloop JVM 参数","JSON 字符串数组，独立于 Metals JVM；留空使用 Metals 默认值。")
s("sbtScript","Build • sbt executable","Choose a detected local sbt executable or browse. Empty preserves Metals defaults.","choice","",lang_title="构建 · sbt 可执行文件",lang_desc="选择检测到的本机 sbt 程序或浏览文件；留空保持 Metals 默认行为。",discover=dict(browse="file",command=disc("--list-sbt")))
a("sbtScript","string")
for key,title,zt in [("millScript","Mill","Mill"),("mavenScript","Maven","Maven"),("gradleScript","Gradle","Gradle"),("scalaCliLauncher","Scala CLI","Scala CLI")]:
    server(key,"file","","Build • "+title+" executable","Optional full path; leave blank for Metals defaults.","构建 · "+zt+" 可执行文件","可选完整路径，留空使用 Metals 默认行为。")
server("customProjectRoot","string","","Build • Custom project root","Relative to Winc workspace; empty uses normal project detection.","构建 · 自定义工程根目录","相对 Winc 工程根目录路径；留空自动识别。")
server("fallbackScalaVersion","string","automatic","Scala • Fallback Scala version","For sources without a build target; actual sbt Scala version still comes from build.","Scala · 回退 Scala 版本","无构建目标时使用；sbt 工程版本以构建目标为准。")
server("enableBestEffort","boolean",False,"Scala • Best effort","Enable experimental presentation compiler best-effort on supported Scala versions.","Scala · Best effort","在支持的 Scala 版本尝试实验性容错编译能力。")
server("verboseCompilation","boolean",False,"Scala • Verbose compilation","Show verbose compilation output.","Scala · 详细编译日志","输出详细编译日志。")
server("excludedPackages","array","","Scala • Excluded packages","JSON string array; blank leaves Metals defaults.","Scala · 排除补全包","JSON 字符串数组；留空使用默认排除名单。")
server("symbolPrefixes","object","","Scala • Symbol prefixes","Optional JSON object mapping symbols to prefixes; preserve default when empty.","Scala · 符号前缀","可选 JSON 对象；留空保留默认前缀。")
server("enableSemanticHighlighting","boolean",True,"Editor • Semantic highlighting","Server option; Winc semantic tokens must also be enabled.","编辑器 · 语义高亮","服务器开关，Winc 的语义高亮也需开启。")
server("superMethodLensesEnabled","boolean",False,"Editor • Super method lenses","Produce server code lenses if Winc supports this capability.","编辑器 · 父类方法 CodeLens","仅在宿主支持相应 CodeLens 能力时显示。")
for k,et,zt in [("inferredTypes","Inferred types","推断类型"),("implicitArguments","Implicit arguments","隐式参数"),("implicitConversions","Implicit conversions","隐式转换"),("typeParameters","Type parameters","类型参数"),("hintsInPatternMatch","Pattern-match hints","模式匹配提示"),("byNameParameters","By-name parameters","传名参数"),("namedParameters","Named parameters","参数名"),("hintsXRayMode","X-ray hints","X-Ray 提示"),("closingLabels","Closing labels","末尾标签")]:
    server("inlayHints."+k+".enable","boolean",False,"Inlay hints • "+et,"Whether Metals emits this inlay-hint type; host must support standard LSP inlay hints.","内联提示 · "+zt,"控制 Metals 生成此种提示；Winc 必须支持 LSP Inlay Hint。")
server("scalafmtConfigPath","file","","Format • Scalafmt config","Optional .scalafmt.conf path.","格式化 · Scalafmt 配置","可选 .scalafmt.conf 路径。")
server("scalafixConfigPath","file","","Format • Scalafix config","Optional Scalafix configuration.","格式化 · Scalafix 配置","可选 Scalafix 配置文件。")
server("scalafixRulesDependencies","array","","Format • Scalafix dependencies","JSON string array of dependency coordinates.","格式化 · Scalafix 规则依赖","JSON 字符串数组，填依赖坐标。")
server("scalafixLintEnabled","boolean",False,"Format • Scalafix lint","Enable Scalafix lint; may download rules.","格式化 · Scalafix lint","启用 Scalafix lint，可能下载规则。")
server("enableStripMarginOnTypeFormatting","boolean",True,"Format • Strip margin","Metals provides strip-margin on-type format if host requests it.","格式化 · 字符串 stripMargin","宿主请求输入时格式化才会生效。")
server("enableIndentOnPaste","boolean",False,"Format • Indent on paste","Server option; actual effect depends on host integration.","格式化 · 粘贴时缩进","效果取决于 Winc 对该能力的支持。")
server("javaFormat.eclipseConfigPath","file","","Format • Eclipse Java formatting config","Optional Eclipse XML formatting file; Java server support not registered here.","格式化 · Eclipse Java 格式配置","可选 Eclipse Java XML 格式文件；该插件仅注册 Scala。")
server("javaFormat.eclipseProfile","string","","Format • Eclipse Java profile","Optional profile name.","格式化 · Eclipse Java 配置名称","可选 profile 名称。")
server("worksheetScreenWidth","number",120,"Worksheet • Screen width","Server worksheet rendering width; no VS Code worksheet UI included.","Worksheet · 输出宽度","服务器 worksheet 输出宽度；不包含 VS Code 专用显示界面。",min=20,max=400,integer=True)
server("worksheetCancelTimeout","number",4,"Worksheet • Cancellation timeout","Seconds; applies only if host supports worksheet commands.","Worksheet · 取消超时","秒；需要宿主支持 worksheet 命令。",min=1,max=120,integer=True)
server("defaultShell","string","","Advanced • Default shell","Optional shell path for Metals operations.","高级 · 默认 shell","可选 Metals shell 路径。")
# Keep optional startup network feature off; not expose MCP as it is not requested and not needed for LSP.
en["plugin.name"]="Scala Metals";zh["plugin.name"]="Scala Metals"
en["plugin.description"]="Scala language server with bundled Metals 1.6.9 and native launcher; JDK not included. Windows ARM64 requires manual direct sbt BSP setup (not Bloop)."
zh["plugin.description"]="内置 Metals 1.6.9 独立启动器和依赖的 Scala 语言服务器插件（不含 JDK）。Windows ARM64 需要手动设置 direct sbt BSP（不支持 Bloop）。"
en["check.title"]="Scala Metals: Check JDK, heap and ARM64 prerequisites";zh["check.title"]="Scala Metals：验证 JDK、JVM 与 ARM64 启动条件"
mainfiles=["LICENSE-GO.txt","LICENSE-GO-PATENTS.txt","LICENSE-THIRD-PARTY.md","LICENSE-THIRD-PARTY-NOTICES.zip","LICENSE-THIRD-PARTY-SOURCES.json"]+[str(f.relative_to(p)).replace("\\","/") for f in sorted((p/"runtime").rglob("*")) if f.is_file() and f.name not in ("metals","metals.exe")]
manifest={"$schema":"https://winc.si/schema/plugin.schema.json","manifestVersion":1,"type":"code","id":"ethan.scala-metals","name":"%plugin.name%","description":"%plugin.description%","version":"0.4.0","winc":">=0.4.0,<0.5.0","license":"LicenseRef-MITNC-1.0","categories":["languages","tools"],"platforms":["windows","linux"],"permissions":["process"],"main":{"command":{"windows":"\"${plugin:dir}/runtime/metals.exe\" --winc-main","linux":"\"${plugin:dir}/runtime/metals\" --winc-main"},"files":mainfiles},"contributes":{"settings":settings,"languageServers":[{"language":"scala","command":"${setting:launcherPath}","args":args,"auto":True,"settingsSection":"metals","settings":{"metals":{}},"versionArgs":["--version"],"rootMarkers":[{"files":["build.sbt","build.sc","build.mill","build.mill.scala","pom.xml","build.gradle","build.gradle.kts","project.scala","MODULE.bazel","WORKSPACE"],"pick":"outermost"},{"files":[".bsp",".metals"],"pick":"outermost"}]}],"commands":[{"id":"check-jdk","title":"%check.title%","command":cmd,"args":["--check"]+args,"shell":False,"in":"terminal","save":"none"}]}}
(p/"plugin.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
for lang,strings in [("en-US",en),("zh-CN",zh)]:
    (p/"locales"/(lang+".json")).write_text(json.dumps(strings,indent=2,ensure_ascii=False)+"\n")
print("settings:",len(settings),"files:",len(mainfiles))
