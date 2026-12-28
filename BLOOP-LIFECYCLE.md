# Bloop process lifecycle and safe memory management

This note applies to Scala Metals for Winc **v0.4.0**, Metals **1.6.9**,
Bloop Rifle **2.1.2**, and Winc **0.4.0 stable**. It is not a new release
or an automatic shutdown feature.

## What actually owns Bloop?

Metals computes the Bloop working directory using the user's ScalaCli
local-data directory, then connects to its `bloop/daemon` domain-socket
address. This location is **not** derived from a workspace root. Separate
Metals processes can use the same daemon (as can other compatible clients of
that address). Their BSP connections are distinct, but the daemon JVM is
not necessarily theirs alone.

- [Metals BloopServers.scala, v1.6.9](https://github.com/scalameta/metals/blob/v1.6.9/metals/src/main/scala/scala/meta/internal/metals/BloopServers.scala):
  `createBloopWorkingDir`, `bloopConfig`, `shutdownServer`.
- [Metals ConnectionProvider.scala, v1.6.9](https://github.com/scalameta/metals/blob/v1.6.9/metals/src/main/scala/scala/meta/internal/metals/ConnectionProvider.scala):
  disconnect with `shutdownBuildServer = false` ends a BSP session;
  `true` invokes the build-server stop operation.
- [Metals ServerCommands.scala, v1.6.9](https://github.com/scalameta/metals/blob/v1.6.9/metals/src/main/scala/scala/meta/internal/metals/ServerCommands.scala):
  `build-disconnect` is connection-scoped; `build-disconnect-and-shutdown`
  explicitly stops the server process. The exact original Bloop Rifle 2.1.2
  source in the released source/notice supplement shows its `exit` method
  dispatches `ng-stop` at the configured daemon address. This is a daemon-wide
  action, not a per-client disconnect.
- [Official Metals VS Code documentation, v1.6.9](https://github.com/scalameta/metals/blob/v1.6.9/docs/editors/vscode.md):
  `metals.shutdownBloopOnEditorClose` is a VS Code client-managed last-window
  option. It is not a general Metals server setting, and VS Code's own window
  counting is not authoritative about Winc/other clients.

Bloop Rifle 2.1.2 public API exposes availability/version checks, BSP
connections, start and exit. It does not expose an atomic "stop if no other
clients" operation. A PID, parent PID, socket pathname, or list of *our*
launchers does not establish exclusive ownership. Even an apparent current
absence of other connections can race with a new client.

## Safe Winc behavior

- Use Winc's **Stop Language Server** for the current editor when you want to
  release Metals itself. Linux may keep a Bloop daemon for later reuse; this
  is not necessarily a leak or a failed LSP shutdown.
- Identify processes locally rather than killing all Java:
  use `jcmd -l` (your selected JDK's command) to distinguish Metals, Bloop,
  and user sbt JVMs. On Linux inspect a selected numeric PID with
  `ps -p PID -o pid,ppid,rss,etime,comm`. On Windows inspect a selected PID in
  Task Manager or `Get-Process -Id PID | Select-Object Id,ProcessName,WorkingSet64`.
  RSS/working set is not an exclusive physical-memory charge. The commands
  are read-only; process listings may contain local paths, do not post them
  unredacted.
- Do not issue a global Bloop stop while other workspaces/clients might be
  using its daemon. The official Metals explicit stop command is suitable
  only after you know no other consumers are using that daemon. This plugin
  does **not** automatically call it, expose a misleading per-project global
  stop button, or terminate arbitrary Java processes. Do not configure TCP
  or use a broad Java/Bloop kill command as a workaround.
- Windows Winc stable itself assigns LSP children to a kill-on-close job
  object ([Winc transport.rs, 0.4.0](https://github.com/DEEIX-AI/Winc/blob/v0.4.0/crates/winc-lsp/src/transport.rs)).
  The standalone launcher has process containment too. Removing only its
  inner job object cannot guarantee the outer editor preserves shared
  descendants. Direct local sbt BSP is a tested alternative when distinct
  project build-server identity matters, though it has its own process/memory
  tradeoffs and requires a physical no-space sbt script on Windows.

## Actual released-binary lifecycle tests

CI uses a unique private synthetic home, data directory and two synthetic
Scala 2.12/sbt projects. An explicit daemon-wide stop is attempted only after
all other clients created by the test have exited. No unverified/shared
daemon or unrelated Java process is terminated.

The first run [52325832943](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52325832943)
could not prove the compile-timing marker: the old single-workspace test
hard-coded the name `workspace`, while this fixture uses `workspace-a`.
Both initial diagnostics worked, but that is not a complete lifecycle
result. The corrected run is
[52326786351](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52326786351).

### Windows x64 (native, released v0.4.0)

- A's first Metals session started one Bloop JVM (500752 KiB working set).
  Normal LSP shutdown left no tracked daemon at 3 or 11 seconds. Reopening
  the same project started a new daemon (not the earlier process).
- Two separate Metals clients with distinct project roots shared one daemon
  (same PID and creation identity, 383676 KiB at that sample).
- A's `build-disconnect` left B compiling, reporting and clearing deliberate
  type errors, hovering and resolving a cross-file definition. The daemon
  identity remained the same.
- A's normal launcher shutdown caused the original daemon to exit. B
  automatically reconnected to a **new** daemon; at 3 seconds there were
  briefly two matching Bloop-related JVMs, at 11 seconds one. B again passed
  real BSP compile trace, diagnostics, hover and definition, without a manual
  reconnect. This observed automatic recovery is not a guarantee for every
  project; closing the daemon-originating process can interrupt shared
  clients even though this sample recovered.
- After only B remained, the documented `build-disconnect-and-shutdown`
  stopped the isolated daemon; none at 3 or 11 seconds. B itself then
  shut down normally.

The Windows test deliberately did not invoke the global stop while A and B
were both active. There is no evidence that such a stop would preserve B;
the upstream address semantics indicate why it should not be attempted.

### Linux x64

The corrected run confirmed that A1's normal LSP shutdown preserved its
same Bloop daemon (PID/birth identity unchanged, PPID became 1):
533120 KiB at the active sample, 528916 KiB at 3s, 528892 KiB at 11s.
Reopening the identical workspace (A2) reused that daemon at 574488 KiB
and real BSP compile trace, diagnostics, hover and definition all passed.

For independent project B, the actual log shows sbt bloopInstall generated
B's .bloop configuration, found a running Bloop, connected to Bloop
2.1.2, indexed workspace, and compiled both Scala sources. However its
particular startup path emitted no literal Imported build message.
The test incorrectly required that log text in addition to other real
connection/index evidence, and timed out before the concurrent-client
shutdown/explicit stop stages. Do not claim these latter Linux stages
passed from that run. Earlier v0.4.0 single-workspace runs also recorded
a live daemon at 11s (572836 KiB RSS on x64 and 558544 KiB on ARM64).

The final, Linux-only [52328950713](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52328950713)
removed the optional text requirement. A1 again passed real BSP compile,
diagnostics, hover/definition; the same daemon remained at 3/11s
(508928/508868 KiB, same PID/birth, PPID became 1). A2 genuinely connected
to Bloop, indexed and obtained build targets, but this time the subsequent
semantic/diagnostic response timed out. The log records a presentation-
compiler retry. Since the previous run's same-workspace A2 succeeded,
this is a non-uniform re-open result, not proof that the daemon is broken
or that a user project necessarily encounters the issue. B was not reached
in this final run. No further iterative CI was started.

**Boundary:** Windows x64 complete concurrent/lifecycle experiment passed.
Linux normal shutdown and same-daemon reuse are independently evidenced,
and a distinct B project connected/indexed/compiled in one native run.
The Linux "B continues after A closes" and explicit-stop stages were not
completed, so they remain unverified. We cannot prove exclusive ownership
or absence of other clients in production and will not add an automatic
stop button. If a user reports a repeatable Linux re-open failure, diagnose
that concrete project as maintenance rather than repeatedly extending
synthetic tests.

No production executable has been changed by this investigation.
