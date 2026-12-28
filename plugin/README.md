# Scala Metals for Winc / Winc Scala Metals

Native Winc **0.4.0 stable** Scala language-server plugin. Includes the previously
built standalone Metals **1.6.9** launcher architecture and all 161 original
dependency JARs, and an adapted launcher accepting Winc plugin settings. JDK
is not included. No extra GUI/browser/Node process. Windows x64 and Linux x64.
Author: Ethan Dot.

## 安装和实际操作

1. 先停止 Winc 旧 Scala 语言服务器，关闭/移除旧手工命令。安装 ZIP，启用插件；
   这里声明了 Scala 服务器而不是重新定义 Scala 语法。原有 Scala 高亮/纯 sbt
   Run 插件可共存。请允许插件的进程权限：Winc 0.4.0 对动态设置路径启动的
   语言服务器必须使用该权限；它不需要文件写入权限。
2. 在 Winc 设置 → 语言服务（或插件 → Scala Metals）编辑本插件的设置。
   标准安装路径默认自动使用内置 launcher。**便携版、自定义 Winc 数据目录或
   重定向 AppData/XDG**：展开 “Metals 启动器”，选自动发现的
   Bundled Metals 1.6.9（来自当前插件目录，只需一次；也可 Browse 选实际
   ethan.scala-metals/runtime/metals.exe）。这是 Winc 0.4.0 的真实限制：
   languageServers 命令只能引用 setting:key，不能引用 plugin:dir；
   Winc 发现菜单和命令却支持插件目录。详见官方 v0.4.0 插件 schema/源码。
3. “Metals JDK 目录”留空/Auto：自动找 JAVA_HOME、PATH，再到常见安装目录
   （例如 Windows Program Files 的 Java/Adoptium/Microsoft/Corretto 等和
   ~/.jdks、Linux /usr/lib/jvm），需 JDK 17+，验证 java/javac/release 文件。
   展开菜单即自动列出候选；或 Browse 选择 JDK 根目录。错误的显式路径不会
   悄悄回退。推荐 17/21/25。工程 JDK 可另选，默认使用同一 JDK。
4. 搜索并运行 Scala Metals: Check bundled JDK and heap 验证设置（不启动语言
   服务器、不导入工程），检查输出 JDK 路径和 JVM heap。
5. 语言服务器设置中选择 Scala → metals。确认 Winc “自动启动语言服务器”、
   LSP 初始化超时（建议 90 秒）；打开含 build.sbt 的整个工程根目录，再启动
   Scala 服务器。旧的自定义 lsp.commands.scala 若还在会覆盖插件，需清除。
6. 重新打开/重启当前 Scala LSP 以应用更改。首次构建导入可能联网、产生
   .metals/.bloop 等辅助文件并启动 sbt/Bloop JVM；不建议与同工程 VS Code
   Metals 同时导入。包本身不另起 JVM，只有 Winc 启动 LSP 才运行 metals.exe
   并由其启动 JVM（Winc 自带进程生命周期管理）。保留独立进程/内存管理方式。

## 46 项设置与 VS Code Metals 的对应关系

设置均放在 Winc 自身的设置页面。参考官方 Metals VS Code
[package.json](https://github.com/scalameta/metals-vscode/blob/main/package.json)
（核查时其 serverVersion=1.6.9）以及 [Metals v1.6.9 UserConfiguration](https://github.com/scalameta/metals/blob/v1.6.9/metals/src/main/scala/scala/meta/internal/metals/UserConfiguration.scala)。
- **运行环境（3）**：launcher 路径、Metals JDK、工程 JDK（metalsJavaHome/javaHome）。
- **JVM/兼容性（4）**：Xms、Xmx、extra JVM flags（JSON string array，等价于
  serverProperties 中非 heap 选项）；disable-show-message-request（默认 true）。
- **构建**：autoImportBuilds（默认 initial；可选 off/all）、
  targetBuildTool（默认 sbt；auto自动）、defaultBspToBuildTool、
  bloopVersion、bloopJvmProperties、bloopSbtAlreadyInstalled、sbt/mill/maven/
  gradle/scala-cli 脚本和 customProjectRoot。需要纯 sbt BSP 时尝试开启
  defaultBspToBuildTool；由 Metals/工程决定实际使用的 build server。
- **Scala/编辑器**：fallbackScalaVersion、enableBestEffort、verboseCompilation、
  excludedPackages、symbolPrefixes、enableSemanticHighlighting、
  superMethodLensesEnabled，9 个独立内联提示选项。
- **格式化**：Scalafmt/Scalafix 路径、Scalafix 依赖和 lint、
  strip-margin、indent-on-paste、Java Eclipse format/profile。
- **其他**：worksheet 宽度/超时、defaultShell。

列表值填写 JSON 字符串数组，如 ["scala.collection.mutable","java.awt"]；
对象值为 JSON 对象。空表示不传（Metals 原默认值）。Winc 现有手工
lsp.servers.metals.settings / 工程里的显式 JSON 优先于插件设置；插件的
Go 薄桥在 Metals 请求 workspace/configuration 时按字段深度合并，
保留布尔/数字/数组/对象的实际类型。运行 JVM 的 heap/参数则由启动器
处理；不能保存到 LSP JSON 后期待即时生效。

插件**不会假装实现 VS Code 专有的 Test Explorer、Doctor、Metals UI、
虚拟 JAR 编辑器、VS Code 发布通知/更新器、Coursier 下载器、
VS Code 的客户端 trace UI 或 Server Version 更新功能**。这些是客户端
实现，不是标准 LSP 配置。部分服务器可发送的 hints/codeLens/formatter/
worksheet 需要 Winc 对应能力才显示。MCP Server 不自动开启。
附加 JVM 参数若冲突（-Xmx/-Xms、-jar、-cp 等）会拒绝启动，并在 Winc
语言服务日志给出原因。

## 验证与限制
- 官方 Winc 0.4.0 Linux CLI check/pack，Windows x64 和 Linux x64 编译。
- Go 单元测试（JVM 参数、类型化 JSON、配置合并和之前 shutdown 修复）。
- 使用真实独立 Temurin JDK 21、官方 Metals 1.6.9 JAR 运行 LSP，
  初始化获取 hover 能力、配置请求、正常 shutdown/exit。
- Linux 云端没有实际 Windows Winc 图形环境，未验证 Windows UI/
  大型 sbt 工程实际导入。Winc 设置较长时用设置搜索；当前版本仅保证
  实际测试情况，不将 VS Code 功能一概宣称可用。

## 构建
在项目根目录：

    python3 prepare_runtime.py
    # 或 python3 prepare_runtime.py --standalone /path/to/previous.zip
    python3 generate_manifest.py
    (cd launcher && go test ./... && CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o ../plugin/runtime/metals . && CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o ../plugin/runtime/metals.exe .)
    winc plugin check plugin
    winc plugin pack plugin -o winc-scala-metals-0.1.0.zip
    JAVA_HOME=/path/to/jdk python3 tests/lsp_smoke.py

License: our code MITNC-1.0 (MIT + NO CLAUDE); third-party dependencies' original
licenses remain intact. See [LICENSE](LICENSE) and [third-party notices](plugin/LICENSE-THIRD-PARTY.md).
