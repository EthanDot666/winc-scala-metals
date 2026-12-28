package main

import (
	"debug/pe"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"unicode"
)

const arm64Help = "Windows ARM64 requires direct sbt BSP (native Bloop 2.1.2 has an x64-only dependency). In Winc Scala Metals settings select native ARM64 JDK 17+ (21 recommended), Target build tool = sbt, Prefer native BSP = enabled, and an absolute physical sbt.bat from an official sbt installation without spaces (e.g. C:/tools/sbt/bin/sbt.bat). Put that directory on PATH without competing sbt scripts. Use local named-pipe BSP; restart the language server. No settings were changed."

func arm64Windows() bool { return runtime.GOOS == "windows" && runtime.GOARCH == "arm64" }

func armError(reason string) error { return fmt.Errorf("%s\n%s", reason, arm64Help) }

// Read the PE machine field without launching a possibly incompatible JVM.
func nativeArmJDK(j JDK) error {
	for _, path := range []string{j.Java, filepath.Join(j.Home, "bin", "javac.exe")} {
		f, err := pe.Open(path)
		if err != nil {
			return armError("Cannot verify a native ARM64 JDK executable: " + filepath.Base(path))
		}
		machine := f.Machine
		f.Close()
		if machine != pe.IMAGE_FILE_MACHINE_ARM64 {
			return armError("Selected JDK is not native ARM64: " + filepath.Base(path))
		}
	}
	return nil
}

func armSbtPath(path string) (string, error) {
	p, err := validateSbt(path)
	if err != nil || p == "" {
		return "", armError("Select an existing absolute sbt.bat path")
	}
	real, err := filepath.EvalSymlinks(p)
	if err != nil {
		return "", armError("Cannot resolve physical sbt.bat path")
	}
	if strings.IndexFunc(real, unicode.IsSpace) >= 0 || strings.ContainsAny(real, "%#?") || !strings.EqualFold(filepath.Base(real), "sbt.bat") || strings.IndexFunc(p, unicode.IsSpace) >= 0 || strings.ContainsAny(p, "%#?") {
		return "", armError("sbt.bat path must resolve to a physical file without spaces or URI-escaped characters")
	}
	if strings.HasPrefix(real, "\\\\") {
		return "", armError("sbt.bat must be installed on a local Windows drive")
	}
	// The native bspConfig script resolves sbt from PATH as well. Inspect
	// absolute entries without executing anything or changing PATH.
	seen := false
	for _, dir := range filepath.SplitList(os.Getenv("PATH")) {
		dir = strings.Trim(dir, "\"")
		if !filepath.IsAbs(dir) {
			continue
		}
		for _, name := range []string{"sbt.bat", "sbt.cmd", "sbt.exe"} {
			candidate := filepath.Join(dir, name)
			if !executableFile(candidate) {
				continue
			}
			resolved, e := filepath.EvalSymlinks(candidate)
			if e != nil || !strings.EqualFold(resolved, real) {
				return "", armError("A competing sbt script is visible on PATH; use the selected sbt bin directory only")
			}
			seen = true
		}
	}
	if !seen {
		return "", armError("The selected sbt.bat is not visible on PATH")
	}
	return real, nil
}

// Metals gives kebab-case Java system properties precedence over the JSON
// (including camel-case aliases). Reject conflicting overrides on ARM64
// rather than silently rewriting user settings or revealing option values.
func armCheckOverrides(extra []string) error {
	opts := strings.ToLower(strings.Join(extra, " "))
	for _, k := range []string{"JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS"} {
		opts += " " + strings.ToLower(os.Getenv(k))
	}
	for _, k := range []string{"targetbuildtool", "target-build-tool", "defaultbsptobuildtool", "default-bsp-to-build-tool", "sbtscript", "sbt-script", "javahome", "java-home"} {
		if strings.Contains(opts, "-dmetals."+k+"=") {
			return armError("Remove the conflicting JVM system property metals." + k + "; use the plugin settings instead")
		}
	}
	return nil
}

func armSettings(settings map[string]any, jdkHome, sbt string) error {
	for _, key := range []string{"target-build-tool", "default-bsp-to-build-tool", "sbt-script", "java-home"} {
		if _, ok := settings[key]; ok {
			return armError("Remove duplicate/overriding JSON setting " + key + "; use the plugin settings instead")
		}
	}
	if settings["targetBuildTool"] != "sbt" || settings["defaultBspToBuildTool"] != true {
		return armError("Default Bloop is not supported on native Windows ARM64; explicitly enable direct sbt BSP")
	}
	if path, ok := settings["sbtScript"].(string); !ok || !strings.EqualFold(filepath.Clean(path), sbt) {
		return armError("Effective sbtScript conflicts with the verified local sbt.bat")
	}
	if path, ok := settings["javaHome"].(string); !ok || !strings.EqualFold(filepath.Clean(path), jdkHome) {
		return armError("Effective javaHome conflicts with the verified native project JDK")
	}
	return nil
}

func armPreflight(o *options, j, pj JDK) (func(map[string]any) error, error) {
	if !arm64Windows() {
		return nil, nil
	}
	if o.settings["targetBuildTool"] != "sbt" || o.settings["defaultBspToBuildTool"] != true {
		return nil, armError("Default Bloop is not supported on native Windows ARM64; explicitly enable direct sbt BSP")
	}
	if err := nativeArmJDK(j); err != nil {
		return nil, err
	}
	if err := nativeArmJDK(pj); err != nil {
		return nil, err
	}
	if err := armCheckOverrides(o.extra); err != nil {
		return nil, err
	}
	path, _ := o.settings["sbtScript"].(string)
	sbt, err := armSbtPath(path)
	if err != nil {
		return nil, err
	}
	o.settings["sbtScript"] = sbt
	guard := func(settings map[string]any) error { return armSettings(settings, pj.Home, sbt) }
	if err = guard(o.settings); err != nil {
		return nil, err
	}
	return guard, nil
}

// The current stable Winc client supports workspace/configuration. A client
// that does not advertise it would leave Metals on its own default Bloop
// settings, so stop instead of claiming the direct setup was applied.
func armHostCapabilities(body []byte) error {
	var m struct {
		Method string `json:"method"`
		Params struct {
			Capabilities struct {
				Workspace struct {
					Configuration bool `json:"configuration"`
				} `json:"workspace"`
			} `json:"capabilities"`
		} `json:"params"`
	}
	if json.Unmarshal(body, &m) == nil && m.Method == "initialize" && !m.Params.Capabilities.Workspace.Configuration {
		return armError("The LSP client must support workspace/configuration to apply direct sbt settings")
	}
	return nil
}
