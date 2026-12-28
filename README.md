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
3. “Metals JDK 目录”留空/Auto：自动找 JAVA_HOME、PATH 中每个绝对目录，再到常见安装目录（按实际版本数字排序）
   （例如 Windows Program Files 的 Java/Adoptium/Microsoft/Corretto 等和
   ~/.jdks、Linux /usr/lib/jvm），需 JDK 17+，验证 java/javac/release 文件。
   展开菜单即自动列出候选；或 Browse 选择 JDK 根目录。错误的显式路径不会
   悄悄回退。推荐 17/21/25。工程 JDK 8+ 可另选，默认使用同一 JDK；这不代表具体的 sbt/Scala 版本一定支持 JDK 8。
4. 搜索并运行 Scala Metals: Check bundled JDK and heap 验证设置（不启动语言
   服务器、不导入工程），检查输出 Metals JDK、工程 JDK、JVM heap、构建工具/BSP 首选项和所选 sbt 路径。
5. 语言服务器设置中选择 Scala → metals。确认 Winc “自动启动语言服务器”、
   LSP 初始化超时（建议 90 秒）；打开含 build.sbt 的整个工程根目录，再启动
   Scala 服务器。旧的自定义 lsp.commands.scala 若还在会覆盖插件，需清除。
6. 设置保存后使用 Winc “Restart Language Server” （重启语言服务器）应用更改。Winc v0.4.0 源码 stop_lsp(key, true) 重新读取启动配置并等待原进程握手退出；因此不能依赖启动参数的实时热更新。首次构建导入可能联网、产生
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
    winc plugin pack plugin -o winc-scala-metals-0.2.0.zip
    JAVA_HOME=/path/to/jdk python3 tests/lsp_smoke.py

License: our code MITNC-1.0 (MIT + NO CLAUDE); third-party dependencies' original
licenses remain intact. See [LICENSE](LICENSE) and [third-party notices](plugin/LICENSE-THIRD-PARTY.md).

## 第二轮真实 sbt/语言服务测试（同一 v0.1.0 二进制）

- 合成工程 Scala 2.12.20 / sbt 1.12.0 / SpinalHDL 1.12.0：真实
  sbt bloopInstall 成功导出 build/main/test 配置；实际 runMain 编译三文件并输出 42。
  defaultBspToBuildTool=true 真实选中 sbt BSP、生成 .bsp/sbt.json 并启动 BSP relay
  和构建 JVM，但云环境禁止 Unix domain sockets；默认 Bloop 的 daemon 也因此
  无法建立连接。不能将导出成功视为 BSP 连接/索引成功。
- 独立无 build target 的 presentation compiler 中，配置请求后日志确认从
  默认 Scala 3.3.8 切换到设置的 2.12.20；真实 hover、同文件跳转、补全、
  推断类型内联提示、正常关闭通过。完整工程的跨文件/SpinalHDL 依赖跳转和类型
  诊断仍待实机验证；独立文件的语法诊断也未实证。没有构建目标的文件 Metals
  可能尝试自动下载 Scala CLI；这并不意味着插件依赖 Scala CLI 启动。
- 使用 Bloop 的实际导入阶段，采样峰值 launcher 约 4.1 MiB + Metals JVM
  约 400 MiB + 临时 sbt JVM 约 631 MiB（合计 1035 MiB）。独立的 sbt runMain
  峰值约 632 MiB。默认 Bloop 和 direct BSP 的稳定空闲内存无法比较，
  不将这些 Linux RSS 数字冒充 Windows 内存。
- **为何有多个 Java？** Bloop 路径中常见 Metals JVM、Bloop JVM、临时 sbt 工程
  导入/手工运行 JVM。direct sbt BSP 路径也可能有 Metals、sbt BSP relay（实测
  配置 -Xms100m -Xmx100m）、真正负责构建的 sbt server 三个 JVM。如果 sbt
  不在 PATH，实际 sbt BSP 日志警告其直接 launcher 方式可能忽略 .jvmopts、
  .sbtopts、SBT_OPTS。Metals heap 不能限制另两个 JVM；不能仅凭三个 java.exe
  就判断哪种模式。Windows 用 jcmd -l 或 Get-CimInstance Win32_Process 核对
  PID/ParentProcessId/CommandLine，优先 Winc Stop LSP，不误杀其他项目 JVM。
- disable-show-message-request 默认开启是兼容 Winc 0.4.0 未完整实现的请求。
  它让 Metals 使用自己的默认回答；autoImportBuilds=off 停止默认 Bloop 导入，
  但不是“所有构建工具/服务器禁止自动启动”的全局硬开关。例如 native BSP
  生成请求的 Metals 默认答复可能是 yes；要避免启动服务器，可关闭 Winc 的
  自动启动并仅手动启动 LSP。
- 本轮不增加新二进制版本（运行代码未变）。[测试证据和复现说明](tests/README.md)；
  下一步在支持 named pipe 的 Windows 或有本机 Unix domain socket 的 Linux
  环境，用同一工程 fresh worktrees 完成真实 BSP 对比。

## Third-party distribution material / 第三方分发材料

The packaged Metals runtime includes 161 original pinned Maven JARs. The
[v0.1.0 corresponding source and notices supplement](https://github.com/EthanDot666/winc-scala-metals/releases/download/v0.1.0/third-party-sources-notices-0.1.0.zip)
contains the exact available source classifiers (159/161), original POMs,
embedded notices and supplementary license evidence, the full JOL 0.17
upstream source tag including build files, upstream H2 license/disclaimer,
and explicit license metadata discrepancies. The two missing source classifiers
are empty/aggregate artifacts with no class files. See the supplementary
`FINAL-LICENSE-EVIDENCE.md` for details. The MITNC license applies only to
original plugin/launcher code and documentation; it does not restrict upstream
components. `collect_third_party.py`, `complete_notices.py` and
`finalize_notices.py` reproduce the collection stages (public upstream materials;
Git historical tags/remote source content must still be verified). The source
supplement ships alongside the original binary ZIP; it is not a replacement
for the installation ZIP.

## v0.2.0 — 第三轮工具链发现与诊断

- 工程 JDK 与 Metals JDK 的发现菜单分离：前者扫描 JDK 8+，后者 17+；自动识别按 JAVA_HOME、PATH 每个绝对目录、常见安装目录的顺序。候选版本按数字比较，避免 21.0.9 排在 21.0.13 之前。
- 新的 sbt 路径发现菜单扫描本机 PATH 及常用安装目录，只验证文件而不执行任意候选。可浏览手动指定绝对路径；未设置仍保持 Metals 原默认行为，不引入 Scala CLI 或额外 Java。选中无效路径会报明确错误，不悄悄回退。
- Check bundled JDK and heap 展示 Metals JDK/工程 JDK/heap/sbt/BSP 首选配置，不打印额外 JVM 参数，避免诊断暴露其中可能存在的凭据。真正的构建服务器选择仍由 Metals 和工程的 BSP 文件决定。
- 自定义便携版 Winc 路径仍需从本插件发现菜单选一次 Bundled Metals 1.6.9；不会冒用 Winc nightly API。Windows UI 和真实 BSP 稳定索引仍有前述验证限制。

### Windows native sbt BSP 的已知兼容问题（真实 Windows runner）

Metals 1.6.9 + sbt 1.12.0 若明确选择含空格的 sbt.bat 路径，并启用
`defaultBspToBuildTool`，实际测试发现 `bspConfig` 虽然成功，BSP relay
却尝试执行 Metals 加上 `file://` 的脚本路径，出现 Windows CreateProcess
error 2 和 `no build target`。这不是 JDK 发现失败。第二次独立 Windows 测试将 `sbt executable` 留空，`bspConfig` 仍成功，
但 sbt 从 PATH 找回同一个含空格的脚本，生成相同参数，仍然 error 2。
因此留空本身并不是已验证修复方案。现阶段建议保留默认 Bloop 首选（关闭
`defaultBspToBuildTool`）；若希望继续使用原生 sbt BSP，可以在新建测试工程
尝试指定没有空格的 sbt 安装路径并确认 PATH 无冲突，再生成 BSP 配置。
这一尝试尚未通过 Windows 实测。旧工程的 `.bsp/sbt.json` 可能保留之前参数，
应先备份并按项目情况处理，不要随意删除自己的构建数据。
不建议启用 TCP 作为替代。参见 [Windows CI](tests/README.md#round-4-official-windows-ci)。
