# Scala Metals for Winc / Winc Scala Metals

Native Winc **0.4.0 stable** Scala language-server plugin. Includes the previously
built standalone Metals **1.6.9** launcher architecture and all 161 original
dependency JARs, and an adapted launcher accepting Winc plugin settings. JDK
is not included. No extra GUI/browser/Node process. Windows x64 and Linux x64
combined installer; separate Linux ARM64 runtime is now validated.
Author: Ethan Dot.

The v0.3.0 packaging work retains the offline Winc 0.4.0 x64 combined
installer while preparing architecture-specific Registry downloads. Registry
submission is not performed; architecture support is established only by
actual CI verification, not just cross-compilation. See the Registry preparation
notes below before choosing a package.

## v0.4.0 — Windows ARM64 preflight and configuration guidance

Windows ARM64's **native Bloop 2.1.2 cannot run** with its current x64-only
dependency. The native launcher now stops before launching Metals if the
settings do not explicitly select direct sbt BSP. It checks actual PE machine
architecture of java.exe/javac.exe without running a wrong-architecture JDK,
validates an absolute physical local no-space `sbt.bat` and checks for competing
sbt scripts on PATH. Default JDK discovery filters non-native JDKs on ARM64.
The actionable error is on stderr (Winc language-server log); settings are
never overwritten. Conflicting effective `workspace/configuration` or Java
system-property overrides are rejected rather than silently falling back.
The client must advertise workspace/configuration. x64/Linux launch behavior
is unchanged; ordinary JDK discovery and LSP features remain independent.

**Current v0.4.0 downloads:** x64 Windows/Linux install
`winc-scala-metals-0.4.0.zip` directly. ARM64 users manually install the
combined plugin with automatic LSP startup disabled, extract their separate
`winc-scala-metals-0.4.0-linux-arm64.zip` or
`winc-scala-metals-0.4.0-windows-arm64.zip` runtime in a separate folder,
then choose that actual absolute native executable using launcherPath
and a native JDK. For Windows ARM64 specifically, select targetBuildTool=sbt,
defaultBspToBuildTool=true, and sbtScript pointing to an official physical
local no-space sbt.bat already on PATH. Keep local named-pipe BSP; not Bloop.
The language-server log provides guidance if preflight is not satisfied.
The Winc plugin title/description and setting description explicitly state
the ARM64 limitation before configuration. Do not confuse x64 combined
binaries with the separate native runtime.

**Scope:** preflight validates user-selected local files/configuration;
it cannot guarantee arbitrary existing `.bsp` metadata or custom build.sbt
behavior. Use a fresh/synthetic project first and check the actual connected
server is sbt/local. Never configure TCP as a workaround. When using a
separately unpacked ARM64 runtime with the combined installer, call its
actual native executable with `--check` and the same settings (the combined
command itself is x64). For example (PowerShell, replace actual paths):

    & C:/tools/metals-arm64/metals.exe --check --jdk=C:/tools/jdk-arm64 --setting:string:targetBuildTool=sbt --setting:boolean:defaultBspToBuildTool=true --setting:string:sbtScript=C:/tools/sbt/bin/sbt.bat

[Native CI 52321802261](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52321802261):
all four native jobs passed, including Windows ARM64 eight invalid-launch
cases, real effective host override rejection, direct named-pipe import,
6/6 semantic checks, independent sbt runMain42, and shutdown. x64 and
Linux ARM64 Bloop integration also passed. The official pinned Registry
validator now checks all four actual confirmed asset pins; Windows ARM64
is conditional, with required setup, not default-Bloop compatible.
Validation is not actual marketplace review or listing. No Registry PR or
Winc GUI test was performed. See MARKET-STATUS.md for exact acceptance.

## v0.3.0 release package selection (historical)

- Windows / Linux x64: use the combined offline installer
  `winc-scala-metals-0.3.0.zip`. Native Winc 0.4.0 CLI pack/check and real
  packaged LSP/Bloop integration passed on both platforms.
- Linux ARM64: native JDK21/Go/Winc, real Bloop integration and all six semantic
  assertions passed. This separate architecture runtime is **not** a complete
  plugin ZIP; to install locally before any marketplace listing, stop/disable
  automatic LSP startup, install the combined plugin ZIP, unzip the Linux ARM64
  runtime into a separate folder, and set launcherPath to its absolute
  `metals` executable and jdkPath/projectJdkPath to native ARM64 JDK21.
- Windows ARM64: **direct sbt BSP only, conditional experimental download**.
  Its native default Bloop startup is broken by Bloop 2.1.2's x64-only transitive
  csjniutils DLL. Do not begin automatic language-server startup before setting
  it up. Stop/disable auto-start, install the combined plugin ZIP, and unzip
  `winc-scala-metals-0.3.0-windows-arm64-direct-only.zip` into a separate folder.
  In plugin settings choose its absolute `launcherPath` (metals.exe), native
  Microsoft JDK21 ARM64 for `jdkPath` and `projectJdkPath`, a physical official
  sbt installation in a path without spaces (e.g. `C:/tools/sbt/bin/sbt.bat`),
  and configure `sbtScript` to that absolute batch file. Put that sbt bin
  directory on PATH without competing sbt scripts. Set `targetBuildTool=sbt`
  and turn `defaultBspToBuildTool` on; use a synthetic or fresh project first,
  verify the chosen BSP server is sbt, then start LSP. Existing workspace BSP
  metadata can affect server choice; follow the direct BSP notes below.
  No insecure TCP workaround or modified upstream DLL is bundled.
  Native local pipe, real project import, all six semantics, concurrent
  runMain42 and shutdown (no tracked descendants at 11s) passed in
  [Windows native CI](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52317894514).
  Winc GUI interaction and arbitrary user projects are not tested.
- Separate x64 runtime ZIPs are preserved for Registry layout or advanced
  manual configuration. The formal market manifest pins three supported
  default-mode architectures; Windows ARM64 remains a direct-only attachment,
  not a default-compatible market target. The official validator requires both
  architectures per OS, so Registry registration remains blocked and unsubmitted.
  Winc stable does not provide a per-architecture default selection in the
  current manifest. The optional shaded Coursier Zstd probe was unavailable on
  all four architectures; normal project semantics succeeded in the modes above.

## 安装和实际操作

1. 先停止 Winc 旧 Scala 语言服务器，关闭/移除旧手工命令。安装 ZIP，启用插件；
   这里声明了 Scala 服务器而不是重新定义 Scala 语法。原有 Scala 高亮/纯 sbt
   Run 插件可共存。请允许插件的进程权限：Winc 0.4.0 对动态设置路径启动的
   语言服务器必须使用该权限；它不需要文件写入权限。
2. 在 Winc 设置 → 语言服务（或插件 → Scala Metals）编辑本插件的设置。
   标准安装路径默认自动使用内置 launcher。**便携版、自定义 Winc 数据目录或
   重定向 AppData/XDG**：展开 “Metals 启动器”，选自动发现的
   Bundled Metals 1.6.9（来自当前插件目录，只需一次；也可 Browse 选实际
   ethan.scala-metals/runtime/metals.exe（合并版），或 ethan.scala-metals/.winc-bin/metals.exe（Registry 布局））。这是 Winc 0.4.0 的真实限制：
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
- 官方 GitHub Actions 原生 x64 Windows/Linux 和 Linux ARM64 均完成真实
  Metals 1.6.9 + Bloop 2.1.2 + sbt 1.12.0 / Scala 2.12 / SpinalHDL
  工程导入和 6/6 LSP 语义断言、单独 sbt runMain=42。
  [四架构初次 CI 实证](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52315171255)。
  Windows x64 关闭 11s 后无跟踪进程，Linux 两架构的 Bloop 后台 JVM 仍可见，
  不等同于停止 Metals 后全部 JVM 清理。
- Windows ARM64 原生 JDK21 和 Winc CLI、Metals LSP 初始化成功；默认
  Bloop 的独立传递依赖 csjniutils 0.3.3 加载 x64 DLL 时失败，不能承诺默认
  模式可用；direct sbt BSP 已原生通过 6/6，需手动设置才能使用，详见上面的条件安装。
  不自行替换原始第三方 DLL。详细状态见 MARKET-STATUS.md。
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
    winc plugin pack plugin -o winc-scala-metals-0.3.0.zip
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
但 sbt 从 PATH 找回同一个含空格的脚本，生成相同参数，仍然 error 2；
所以留空本身不能修复原生 BSP。第五轮在真实 Windows 上使用**物理无空格
sbt 安装路径、无冲突的 PATH、选择该 sbt.bat 和本地 IPC**，成功验证
原生 sbt BSP 与全部六项语义功能。旧工程的 `.bsp/sbt.json` 可能保留之前的
脚本参数，应先备份并按项目情况重新生成，不要随意删除自己的构建数据。
不建议启用 TCP 作为替代。参见 [Windows CI](tests/README.md#round-4-official-windows-ci)。

## 第五轮：真实 Windows 完整语义验证与内存对比

同一套合成工程：Scala 2.12.20、sbt 1.12.0、SpinalHDL 1.12.0、Temurin 21，
Metals 1024 MiB 最大堆；默认 Bloop 测试的独立 JVM 参数为 768 MiB 最大堆，
sbt 项目 .jvmopts 也是 768 MiB。两次均使用新工作目录及同版组件，独立标准
Windows runner。**不是 Winc 图形界面实测**，而是 Windows 原生 launcher 的真实
LSP/BSP 交互。

- [默认 Bloop v2.1.2：6/6 通过](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52304890335)。
- [原生 sbt BSP 1.12.0：6/6 通过](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52305650289)。
  原生模式采用物理无空格 sbt 路径及隔离 PATH；运行日志确认 `local:sbt-server-…`，
  没有启用 TCP BSP。两模式均取得 hover 方法签名、跨文件定义、SpinalHDL
  `Component.scala` 源码定义、5 个补全候选、2 条类型内联提示及真实 Int/String
  类型错误诊断。两个定义请求均无 fallback 日志（不强行归因 PC 或 SemanticDB）。
- 两者均实际运行独立 `sbt runMain smoke.Main` 输出 42，正常关闭 LSP 后
  3 秒及 11 秒快照均未发现被跟踪的 launcher 或 Java 后代。并非保证停止用户
  机器上所有 Java。

Windows 进程 WorkingSetSize 采样之和（GiB，非独占物理内存，非长时间稳态）：

| 阶段 | Bloop | 原生 sbt BSP |
|---|---:|---:|
| 导入/索引峰值 | 1.043 | 1.564 |
| 至首次编译完成的峰值 | 1.105 | 1.646 |
| 首次编译完成后静置15秒 | **1.086** | **1.604** |
| 语义请求后 | 1.221 | 1.752 |
| 并发独立 sbt runMain 采样峰值 | 1.731 | 1.983 |

此次短时间实测，Bloop 停在两个主要 JVM（Metals 624 MiB、Bloop 468 MiB），
原生 sbt 停在三个（Metals 640 MiB、relay 195 MiB、真正的 sbt 774 MiB）。
两模式 launcher 均约 6.4 MiB。原生 BSP 此时合计高约 0.52 GiB / 48%，
不可据单次采样保证所有工程；但以低内存为主的推荐配置仍应是默认 Bloop。
不要把“纯 sbt BSP”误认为只有一个 JVM。

**实际安装建议：**
1. 初次使用保持 `targetBuildTool=sbt`、`defaultBspToBuildTool=false`（默认 Bloop）、
   `autoImportBuilds=initial`。Metals JDK 选择真实 JDK 17+（测试使用 21），
   Bloop heap 可独立设置；本次测试使用 768 MiB，而非限制整个 Java 进程。
2. 等 `.metals/metals.log` 出现实际服务器已连接、Imported build、indexed workspace、
   `time: compiled workspace in ...` 后再判断 hover、completion 等是否正常。
   初次编译 Scala compiler bridge 时，索引完成并不意味着语义编译完成。
3. 若仍需要原生 sbt BSP，确保实际 sbt 安装路径无空格（例如
   `D:\Tools\sbt\bin\sbt.bat`）；在终端用 `where.exe sbt.bat` 核对 PATH
   无冲突，在插件中选择该真实脚本，启用 `defaultBspToBuildTool`，备份旧
   BSP 配置后按工程情况重新生成。确认日志 `sbt server started at local:`，
   不要为了绕开错误开启 TCP BSP。JDK 路径可含空格（两次实际均通过）。
4. Metals 1.6.9 由于 Doctor HTTP wrapper 缺少 refreshSemanticTokens 转发，可能
   记录 UnsupportedOperationException；两次完整验证仍全部通过，故没有改桥或禁用
   文本语义能力。Doctor 自身可能在 loopback 上运行与 BSP 无关的 HTTP UI，仍是
   Metals JVM 的一部分。Winc Windows GUI 没有在此 CI 中操作，真实按键/显示需实机验证。

[完整测试证据、失败和复测记录](tests/README.md)。本轮未修改插件运行代码，
继续使用 v0.2.0 安装包即可。

## 第六轮：低内存堆配置实测（Windows，Bloop）

使用相同的合成 Scala 2.12.20/sbt 1.12.0/SpinalHDL 1.12.0 工程，独立
Windows runner、Temurin 21、Bloop 2.1.2。实际用 `jcmd PID VM.flags` 核实
两个 JVM 的 `InitialHeapSize`、`MaxHeapSize`、G1GC 与 4 CPU 配置；不是只看
传入设置。两次的语义功能 6/6、独立 `runMain` 输出 42、正常退出及停止后
3/11 秒跟踪进程均为空，无 OOM。

| 实测项目 | Metals 1024 / Bloop 768 MiB | Metals 768 / Bloop 512 MiB |
|---|---:|---:|
| 导入/索引耗时 | 53.08 s | 55.81 s |
| 至首次编译完成 | 66.66 s | 70.66 s |
| 导入/索引工作集采样峰值 | 954.17 MiB | 878.35 MiB |
| 至首次编译的采样峰值 | 1079.59 MiB | 1180.16 MiB |
| 首次编译后静置15秒 | 1142.39 MiB | 1125.25 MiB |
| 语义请求后 | 1271.97 MiB | 1270.86 MiB |
| 并发独立 sbt runMain 采样峰值 | 1732.44 MiB | 1759.21 MiB |

**结论：** 两个最大堆合计降低 512 MiB，实际编译后工作集仅约少 17 MiB
（1.5%），首次编译及并发操作样本的峰值反而更高。小工程可以使用该低档
作为堆上限试验，但不能把它当成节省 512 MiB RAM 的方法；不建议继续盲目
压缩。测试是短时间、不同同规格 runner 各一次，不是长期空闲或大型工程保证。
生产默认配置不变，也无需重新安装插件。

### 如何设置（现有 v0.2.0 已支持，无需新版本）

- Winc → Scala Metals 原生设置：`JVM · 初始堆大小（MiB）` = `128`；
  `JVM · 最大堆大小（MiB）` = `768`（或保持默认 `1024`）。
- `构建 · Bloop JVM 参数`：精确复现低档验证可输入 JSON 字符串数组：

  ```json
  ["-Xms128m", "-Xmx512m", "-XX:ActiveProcessorCount=4"]
  ```

  基线用 `-Xmx768m`，其他一致。ActiveProcessorCount=4 是本次受控测试的
  CPU 配置，真实多核工作站不一定需要这个限制。不要把这些参数放进 Metals
  的额外 JVM 参数，也不会自动限制独立执行的 `sbt` JVM。
- **重要：非空 bloopJvmProperties 替换整个 Bloop 默认选项列表，而不是追加。**
  Bloop Rifle 2.1.2 的未经覆盖默认选项含 `-Xss4m`、`-XX:MaxInlineLevel=20`、
  `-XX:+UseZGC`、`-XX:ZUncommitDelay=30`、`-XX:ZCollectionInterval=5`、
  `-XX:+IgnoreUnrecognizedVMOptions`、`-Dbloop.ignore-sig-int=true`，无明确
  `-Xmx`；`BLOOP_JAVA_OPTS` / `bloop.java-opts` 也可影响默认项。此前测试
  的自定义列表未保留这些选项，因此实际采用 G1GC。这里不能推断 ZGC 的
  长空闲回收效果；未改变原默认选项。
- 保存后使用 Winc Restart Language Server，并检查旧 Bloop daemon 已退出。
  若多个编辑器共用服务器，Metals 可能复用已经运行的 Bloop，旧的 heap 不能
  热改。不要直接杀死所有 Java 进程。通过实际选中的 JDK 的 `jcmd.exe -l`
  查明 PID，再对对应进程运行 `jcmd.exe 1234 VM.flags`（将 `1234` 换成实际 PID），
  核对 `InitialHeapSize`/`MaxHeapSize`；若仍是旧值，先正常停止相关语言服务。
  注意 `MaxHeapSize` 单位 bytes，它不等于进程总 Working Set。

真实结果：[1024/768 baseline](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52306986449)、
[768/512 lower](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52307709693)。
上游依据：[Metals 1.6.9 UserConfiguration](https://github.com/scalameta/metals/blob/v1.6.9/metals/src/main/scala/scala/meta/internal/metals/UserConfiguration.scala#L804-L811)、
[BloopServers 实际 Java options 替换](https://github.com/scalameta/metals/blob/v1.6.9/metals/src/main/scala/scala/meta/internal/metals/BloopServers.scala#L368-L377)、
[Bloop Rifle 2.1.2 原始源码](https://repo.maven.apache.org/maven2/ch/epfl/scala/bloop-rifle_2.13/2.1.2/bloop-rifle_2.13-2.1.2-sources.jar)（`bloop/rifle/BloopRifleConfig.scala`）。

## 第七轮：同堆上限，G1 与 Bloop 官方 ZGC 空闲回收对照

此前压低 heap 未带来显著工作集收益，这次保持 Metals 1024 MiB / Bloop
768 MiB 上限、初始128 MiB、4 CPU、Temurin21 和同一工程；Metals 始终是 G1，
只对照 Bloop 上一轮的自定义 G1 参数与完整官方 Bloop Rifle 2.1.2 ZGC 默认
选项补充相同堆/CPU参数。两次均真实 `jcmd VM.flags -all` 验证实际 GC/堆。

初始全部6项语义通过，恢复故意引入的类型错误后，确认实际编译完成和诊断
清空，再自然空闲 0/30/60/120 秒；期间没有调用 System.gc、GC.run 等强制
GC。120秒后再做全部6项语义，两个配置均通过（包括实际类型错误诊断）；
重激活请求全部完成耗时 0.56/0.98s，独立 sbt runMain 都输出42、exit0，
正常停止后3秒、11秒跟踪进程均为空。短时间单次样本，不能保证任意工程或
长时间稳定占用。没有实测 Winc Windows GUI。

| 自然空闲 | G1 总工作集 | ZGC 总工作集 | G1 私有分配/提交量 | ZGC 私有分配/提交量 |
|---|---:|---:|---:|---:|
| 0 s | 1252.77 MiB | 1833.50 MiB | 1301.85 MiB | 1205.37 MiB |
| 30 s | 1207.30 MiB | 1332.82 MiB | 1264.25 MiB | 1176.77 MiB |
| 60 s | 1206.58 MiB | 1324.68 MiB | 1263.88 MiB | 1159.91 MiB |
| 120 s | 995.43 MiB | 1208.28 MiB | 1264.50 MiB | 1168.37 MiB |

这里“工作集”是 `Win32_Process.WorkingSetSize` 进程树求和，含共享/映射
页，不代表独占物理 RAM；“私有分配/提交量”是同一进程树的
`Win32_Process.PrivatePageCount / 1024`，不是驻留内存，也不是 Windows
任务管理器默认“内存”列（活动私有工作集）的实测值。参见微软
[Win32_Process](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-process)
与 [PROCESS_MEMORY_COUNTERS_EX2](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex2)
的不同计数器定义。

120秒时，ZGC 进程树私有分配比 G1 少约 **96 MiB**，Bloop 本体少约
107 MiB，但报告的总工作集反而高约 213 MiB。ZGC 这次自己从初始值下降
约625 MiB，G1下降约257 MiB；两种工作集下降都可能受 OS 页面驻留变化和
映射影响，不能把这些差值都称为“物理内存被 GC 释放”。并发 runMain 采样峰
G1/ZGC 为 1567.38/1676.27 MiB。**没有证据支持强制切换 GC 作为通用低内存
优化**，生产默认配置不变，也未增加新的设置或发布相同安装包。

若仅希望自己在小工程中复现 ZGC profile，现有 v0.2.0 的 `构建 · Bloop JVM
参数` 已可填写这份完整替换列表（Metals 堆上限仍为1024）：

```json
[
  "-Xss4m",
  "-XX:MaxInlineLevel=20",
  "-XX:+UseZGC",
  "-XX:ZUncommitDelay=30",
  "-XX:ZCollectionInterval=5",
  "-XX:+IgnoreUnrecognizedVMOptions",
  "-Dbloop.ignore-sig-int=true",
  "-Xms128m",
  "-Xmx768m",
  "-XX:ActiveProcessorCount=4"
]
```

这是实测 profile，不是新的默认值。实际 JDK21 Bloop 启动后有
`UseZGC=true`、`ZUncommit=true`、`ZUncommitDelay=30`、`ZCollectionInterval=5`。
同样的参数在独立 Windows Temurin17.0.21.1 `java -version`、打印实际 JVM
flags 的启动探针也成功（exit0，128/768 MiB 堆与所有 ZGC/uncommit 参数生效）；
**没有**用 JDK17 跑完整 Scala 工程。设置后必须确保是新启动的 Bloop daemon，
避免把复用的旧 Java 进程误认为新设置已生效。

真实 CI：[G1 自然空闲对照](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52309325069)、
[官方选项 ZGC 对照 + 独立 JDK17 探针](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52310518228)。

## Registry preparation / 市场准备（尚未提交）

本插件保留 `ethan.scala-metals` ID 与全部46项设置，不切换 Winc nightly。
标准 Winc 0.4.0 合并 ZIP 的 launcher 位于 `runtime/`；Registry 会下载
`main.binaries` 指定的按架构 ZIP，并解压至 `.winc-bin/`。在便携版、
自定义数据目录、或在两个安装形式之间切换时，若之前手动选过 launcher
路径，必须重置/从本插件的发现菜单再选一次实际 Bundled Metals launcher，
避免保留旧 `runtime/` 或 `.winc-bin/` 路径。Winc stable 的语言服务 command
仍只支持 `${setting:launcherPath}`，不是 `${plugin:dir}`，发现菜单使用的是
受支持的插件目录变量。

本插件使用现有本机 JDK、可选本机 sbt，由 Metals/Bloop 或 sbt 进行工程
索引/语言服务。它读取当前明确打开的 Scala 工程源、构建定义和依赖，可能
在工程创建 `.metals`/`.bloop`/`.bsp`/`target` 辅助数据及用户构建工具缓存，
构建导入会从 Maven/项目配置的依赖仓库下载依赖。Metals 也可能启动本机
loopback Doctor HTTP UI。launcher 的 LSP stdio 薄桥不上传用户文件或遥测，
不添加独立云服务、AI或浏览器运行时，不自动获得用户账号或凭据；构建工具
执行工程中的构建脚本并遵循用户现有构建配置。安装 Registry 版本时 Winc
从公开 GitHub Release 下载经过 size/SHA-256 固定的约130MiB 架构 runtime。
插件仅请求 Winc 进程权限（启动 launcher、JDK 和工程构建工具必需）。
MITNC-1.0 仅适用于自有代码；独立发布的第三方原始依赖保持原许可，
对应源码和 notice 补充附件在同一项目 GitHub Release 提供。
