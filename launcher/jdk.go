package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"sort"
	"strconv"
	"strings"
)

type JDK struct {
	Home, Java string
	Version    int
	Text       string
}

func javaNames() (string, string) {
	if runtime.GOOS == "windows" {
		return "java.exe", "javac.exe"
	}
	return "java", "javac"
}
func existing(p string) bool { st, e := os.Stat(p); return e == nil && !st.IsDir() }
func jdkFrom(path string) (JDK, error) {
	path = strings.TrimSpace(path)
	if path == "" {
		return JDK{}, fmt.Errorf("empty JDK path")
	}
	abs, e := filepath.Abs(path)
	if e != nil {
		return JDK{}, e
	}
	if resolved, e := filepath.EvalSymlinks(abs); e == nil {
		abs = resolved
	}
	st, e := os.Stat(abs)
	if e != nil {
		return JDK{}, e
	}
	jn, cn := javaNames()
	if !st.IsDir() {
		if !strings.EqualFold(filepath.Base(abs), jn) {
			return JDK{}, fmt.Errorf("expected a JDK directory or %s", jn)
		}
		abs = filepath.Dir(filepath.Dir(abs))
	}
	j := JDK{Home: abs, Java: filepath.Join(abs, "bin", jn)}
	if !existing(j.Java) || !existing(filepath.Join(abs, "bin", cn)) {
		return JDK{}, fmt.Errorf("not a complete JDK: %s (java/javac missing)", abs)
	}
	rel, e := os.ReadFile(filepath.Join(abs, "release"))
	if e != nil {
		return JDK{}, fmt.Errorf("JDK release metadata missing: %s", abs)
	}
	for _, line := range strings.Split(string(rel), "\n") {
		if strings.HasPrefix(line, "JAVA_VERSION=") {
			j.Text = strings.Trim(strings.TrimSpace(strings.TrimPrefix(line, "JAVA_VERSION=")), "\"")
			break
		}
	}
	parts := strings.FieldsFunc(j.Text, func(r rune) bool { return r == '.' || r == '-' || r == '+' })
	if len(parts) > 0 {
		j.Version, _ = strconv.Atoi(parts[0])
	}
	if j.Version == 1 && len(parts) > 1 {
		j.Version, _ = strconv.Atoi(parts[1])
	}
	if j.Version < 17 {
		return JDK{}, fmt.Errorf("JDK 17 or newer required: %s", j.Text)
	}
	return j, nil
}
func detectJDKs() []JDK {
	seen := map[string]bool{}
	out := []JDK{}
	push := func(p string) {
		if j, e := jdkFrom(p); e == nil {
			key := j.Home
			if runtime.GOOS == "windows" {
				key = strings.ToLower(key)
			}
			if !seen[key] {
				seen[key] = true
				out = append(out, j)
			}
		}
	}
	push(os.Getenv("JAVA_HOME"))
	jn, _ := javaNames()
	if p, e := exec.LookPath(jn); e == nil {
		push(p)
	}
	home, _ := os.UserHomeDir()
	roots := []string{"/usr/lib/jvm/*", "/opt/jdk*", "/opt/java/*", filepath.Join(home, ".sdkman", "candidates", "java", "*"), filepath.Join(home, ".jdks", "*")}
	if runtime.GOOS == "windows" {
		roots = []string{filepath.Join(home, ".jdks", "*"), filepath.Join(home, "scoop", "apps", "*jdk*", "current"), filepath.Join(home, ".jabba", "jdk", "*"), filepath.Join(home, ".sdkman", "candidates", "java", "*")}
		for _, base := range []string{os.Getenv("ProgramFiles"), os.Getenv("ProgramW6432"), os.Getenv("LOCALAPPDATA")} {
			if base != "" {
				for _, vendor := range []string{"Java", "Eclipse Adoptium", "Microsoft", "Amazon Corretto", "BellSoft", "Zulu", "Azul", "JetBrains"} {
					roots = append(roots, filepath.Join(base, vendor, "*"))
				}
			}
		}
	}
	var candidates []JDK
	for _, pat := range roots {
		if paths, _ := filepath.Glob(pat); len(paths) > 0 {
			for _, p := range paths {
				if j, e := jdkFrom(p); e == nil {
					candidates = append(candidates, j)
				}
			}
		}
	}
	sort.SliceStable(candidates, func(i, k int) bool {
		if candidates[i].Version == candidates[k].Version {
			return candidates[i].Text > candidates[k].Text
		}
		return candidates[i].Version > candidates[k].Version
	})
	for _, j := range candidates {
		push(j.Home)
	}
	return out
}
func chooseJDK(explicit string) (JDK, error) {
	if strings.TrimSpace(explicit) != "" {
		return jdkFrom(explicit)
	}
	if js := detectJDKs(); len(js) > 0 {
		return js[0], nil
	}
	return JDK{}, fmt.Errorf("JDK 17+ not found. Install JDK 17/21/25 or set Scala Metals: JDK path in Winc settings")
}
