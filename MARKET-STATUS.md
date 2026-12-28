# Winc Registry preparation — pending native architecture confirmation

**Not submitted, not listed in the marketplace.** `plugins/scala-metals/plugin.json`
currently pins only the x64 candidates. The actual pinned official validator
rejects this draft with `Missing prebuilt programs — linux-arm64, windows-arm64`.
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
