# Third-party components
The MITNC-1.0 license applies only to our launcher, manifest, tests and documentation.
It does not modify the licenses of Metals, an independently developed Apache-2.0
Scala language server, or any bundled third-party JARs/runtime code. All 161
JARs are byte-for-byte unchanged Maven release artifacts from the dependency
lock for Metals 1.6.9. No JDK is distributed. The compiled Go binaries also
contain Go standard library code; see LICENSE-GO.txt.

- Metals source (tag v1.6.9): https://github.com/scalameta/metals/tree/v1.6.9
- SHA-256, exact Maven coordinates, declared POM license metadata and binary URL:
  runtime/DEPENDENCIES.json.
- The corresponding Maven POM and source classifier URLs are listed by artifact
  in LICENSE-THIRD-PARTY-SOURCES.json. Some artifacts do not publish a sources
  classifier; use the corresponding source repository specified by the POM.
- Original embedded notice files extracted without modifying the JARs are
  under runtime/licenses; additional embedded legal material, including Eclipse
  about.html and about_files, is in LICENSE-THIRD-PARTY-NOTICES.zip. The JARs
  retain their own original notices. Apache-2.0 text is under runtime/licenses.
- Eclipse source links: https://github.com/eclipse-jdt/eclipse.jdt.core,
  https://github.com/eclipse-platform, https://github.com/eclipse-lsp4j/lsp4j.
- JNA (dual licenses, Apache-2.0 or LGPL-2.1-or-later):
  https://github.com/java-native-access/jna . Jakarta API licenses retained as published.
- If an original POM does not declare its license, the inventory preserves that
  fact rather than assigning a new license.
