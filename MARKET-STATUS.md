# Winc Registry preparation — pending native architecture confirmation

**Not submitted, not listed in the marketplace.** `plugins/scala-metals/plugin.json`
currently pins the x64 and Linux ARM64 candidates. The actual pinned official validator
rejects this draft with `Missing prebuilt programs — windows-arm64`.
The four-target experimental manifest and cross-built binaries are generated in
`dist/registry` for actual standard-runner architecture tests, not a claim that
ARM64 is already supported. Only after native validation may the confirmed list
expand, and any official review/submission would be a separate decision.

The first-party Go launcher is built from this repository's source by GitHub
Actions; the original 161 third-party JARs are exact independent Maven releases
verified against DEPENDENCIES.json, not rebuilt from source here. Corresponding
upstream source and notices (159 source classifiers, JOL full source tag, and
original POM/notice evidence, including documented discrepancies) are provided
with the Release. Registry maintainers may review this dependency/source model.
The official Registry requires both x64 and ARM64 per declared OS and a complete
source/build record; a successful JSON schema check alone is not compliance.

An external native-resource inventory found Windows ARM64 JNA 5.19.0 and
windows-jni-utils 0.3.4 resources, but ipcsocket 1.8.0 only ships an x64 Windows
JNI DLL (its default named-pipe implementation can use JNA). File-tree-views
native resources are x64-only and LZ4 Windows native resources lack ARM64.
The tests exercise actual local IPC, LZ4 fallback, JNA, file-tree-view and real
Metals/Bloop project semantics instead of inferring support from Go builds.
A separately probed optional shaded Coursier Zstd stream produced an upstream
JNI linkage error even on known-working Linux x64; native CI records that
optional result without confusing it with actual Metals project operation.
No additional native JARs are fabricated or substituted.

## Native validation evidence

[First four-target CI](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52315171255):
actual package hashes match independently reproduced local builds. GitHub-hosted
Linux x64 and ARM64 both pass native JDK/Go/Winc, JNA/LZ4 JNI, Unix-domain local
roundtrip, market initialize/shutdown, Bloop BSP build import, all six semantic
assertions and concurrent independent sbt runMain42. Windows x64 also passes
market and combined layout LSP and full Bloop suite twice; the standalone
JNA named-pipe probe initially lacked the Windows client prefix and then
found the pipe absent before the async accept created it (error 2).
A bounded local retry is added to eliminate that launch race. On Windows
ARM64 the native Microsoft JDK21 + Go + Winc stable CLI + market LSP smoke and
sbt bloopInstall passed, but Bloop 2.1.2's separate JVM loaded an AMD64
csjniutils-0.3.3.dll, causing a definitive native load error before BSP could
connect. JNA/known-folder and JavaSafe LZ4 roundtrip in the Metals runtime
passed. This is an upstream dependency issue, not a Go cross-build failure.
The optional shaded Zstd linkage failure on all four platforms was recorded.

Linux Metals shutdown passed, but the independently started Bloop process
remained at the 11s observation (x64 563660 KiB, ARM64 552560 KiB RSS).
Windows x64 had no tracked descendants at 11s. These are isolated CI snapshots,
not a guarantee that a daemon always exits. No actual Winc GUI testing.

[Targeted Windows CI](https://github.com/EthanDot666/winc-scala-metals/actions/runs/52316718925): x64 repeated 6/6 with normal shutdown.
ARM64 direct alternative did not reach sbt because test Python copied the
case-insensitive Windows environment to a plain dict then looked up SystemRoot
instead of SYSTEMROOT. Both probes are fixed for a final targeted attempt.
