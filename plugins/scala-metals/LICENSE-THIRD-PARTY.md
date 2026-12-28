# Third-party components
The MITNC-1.0 license applies only to our launcher, manifest, tests and documentation.
It does not modify the licenses of Metals, an independently developed Apache-2.0
Scala language server, or any bundled third-party JARs/runtime code. All 161
JARs are byte-for-byte unchanged Maven release artifacts from the dependency
lock for Metals 1.6.9. No JDK is distributed. The compiled Go binaries also
contain Go standard library code; see LICENSE-GO.txt and LICENSE-GO-PATENTS.txt.

- Metals source (tag v1.6.9): https://github.com/scalameta/metals/tree/v1.6.9
- SHA-256, exact Maven coordinates, declared POM license metadata and binary URL:
  runtime/DEPENDENCIES.json (combined installer), or .winc-bin/DEPENDENCIES.json
  in the downloaded Registry runtime; a copy is in the Registry source directory.
- The corresponding Maven POM and source classifier URLs are listed by artifact
  in LICENSE-THIRD-PARTY-SOURCES.json. Some artifacts do not publish a sources
  classifier; use the corresponding source repository specified by the POM.
- Original embedded notice files extracted without modifying the JARs are
  under runtime/licenses (combined installer) or .winc-bin/licenses (Registry); additional embedded legal material, including Eclipse
  about.html and about_files, is in LICENSE-THIRD-PARTY-NOTICES.zip. The JARs
  retain their own original notices. Apache-2.0 text is in the runtime licenses directory.
- Eclipse source links: https://github.com/eclipse-jdt/eclipse.jdt.core,
  https://github.com/eclipse-platform, https://github.com/eclipse-lsp4j/lsp4j.
- JNA (dual licenses, Apache-2.0 or LGPL-2.1-or-later):
  https://github.com/java-native-access/jna . Jakarta API licenses retained as published.
- If an original POM does not declare its license, the inventory preserves that
  fact rather than assigning a new license.
- Exact corresponding source and additional notices for all 161 dependencies:
  https://github.com/EthanDot666/winc-scala-metals/releases/download/v0.1.0/third-party-sources-notices-0.1.0.zip
  SHA256 14ea287f9fc821629b39defbf50bcac6e7c51f2bd530aae7481147f8390c6722.
  This same source/notice supplement accompanies v0.3.0 because every original
  runtime JAR hash is unchanged. See its FINAL-LICENSE-EVIDENCE.md for license
  discrepancies, exact source material and original third-party conditions.
  Our native launcher is built from the source in this repository; the upstream
  Metals JARs are independently published exact Maven binaries, not recompiled
  here.
