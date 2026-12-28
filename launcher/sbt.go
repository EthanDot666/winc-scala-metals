package main

import (
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strings"
)

func validateSbt(p string) (string, error) {
	p = strings.TrimSpace(p)
	if p == "" {
		return "", nil
	}
	if !filepath.IsAbs(p) {
		return "", fmt.Errorf("sbt executable path must be absolute")
	}
	p = filepath.Clean(p)
	if runtime.GOOS == "windows" {
		switch strings.ToLower(filepath.Ext(p)) {
		case ".exe", ".bat", ".cmd":
		default:
			return "", fmt.Errorf("expected sbt .exe, .bat or .cmd")
		}
	}
	if !executableFile(p) {
		return "", fmt.Errorf("sbt executable not found or not executable: %s", p)
	}
	return p, nil
}

func detectSbt() []string {
	paths := []string{}
	names := []string{"sbt"}
	if runtime.GOOS == "windows" {
		names = []string{"sbt.bat", "sbt.cmd", "sbt.exe"}
	}
	for _, p := range filepath.SplitList(os.Getenv("PATH")) {
		if filepath.IsAbs(p) {
			paths = append(paths, p)
		}
	}
	home, _ := os.UserHomeDir()
	if runtime.GOOS == "windows" {
		for _, p := range []string{os.Getenv("ProgramFiles"), os.Getenv("ProgramFiles(x86)"), os.Getenv("ProgramW6432")} {
			if filepath.IsAbs(p) {
				paths = append(paths, filepath.Join(p, "sbt", "bin"))
			}
		}
		if filepath.IsAbs(home) {
			paths = append(paths, filepath.Join(home, "scoop", "apps", "sbt", "current", "bin"), filepath.Join(home, "scoop", "shims"))
		}
	} else {
		paths = append(paths, "/usr/local/bin", "/usr/bin", "/opt/sbt/bin")
		if filepath.IsAbs(home) {
			paths = append(paths, filepath.Join(home, ".sdkman", "candidates", "sbt", "current", "bin"), filepath.Join(home, ".local", "share", "coursier", "bin"))
		}
	}
	seen := map[string]bool{}
	out := []string{}
	for _, dir := range paths {
		for _, name := range names {
			p, e := validateSbt(filepath.Join(dir, name))
			if e != nil || p == "" {
				continue
			}
			key := p
			if runtime.GOOS == "windows" {
				key = strings.ToLower(key)
			}
			if !seen[key] {
				seen[key] = true
				out = append(out, p)
			}
		}
	}
	return out
}
