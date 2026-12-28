package main

import (
	"fmt"
	"os"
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
func existing(p string) bool           { st, e := os.Stat(p); return e == nil && !st.IsDir() }
func jdkFrom(path string) (JDK, error) { return jdkFromMin(path, 17) }
func jdkFromMin(path string, required int) (JDK, error) {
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
		if strings.EqualFold(filepath.Base(abs), "jre") {
			abs = filepath.Dir(abs)
		}
	}
	j := JDK{Home: abs, Java: filepath.Join(abs, "bin", jn)}
	if !executableFile(j.Java) || !executableFile(filepath.Join(abs, "bin", cn)) {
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
	if j.Version < required {
		return JDK{}, fmt.Errorf("JDK %d or newer required: %s", required, j.Text)
	}
	return j, nil
}
func executableFile(path string) bool {
	st, e := os.Stat(path)
	return e == nil && st.Mode().IsRegular() && (runtime.GOOS == "windows" || st.Mode().Perm()&0111 != 0)
}
func newer(a, b string) bool {
	nums := func(s string) []int {
		var values []int
		for _, v := range strings.FieldsFunc(s, func(r rune) bool { return r < '0' || r > '9' }) {
			n, _ := strconv.Atoi(v)
			values = append(values, n)
		}
		if len(values) > 1 && values[0] == 1 {
			values = values[1:]
		}
		return values
	}
	x, y := nums(a), nums(b)
	for i := 0; i < len(x) || i < len(y); i++ {
		av, bv := 0, 0
		if i < len(x) {
			av = x[i]
		}
		if i < len(y) {
			bv = y[i]
		}
		if av != bv {
			return av > bv
		}
	}
	return false
}
func detectJDKs() []JDK { return detectJDKsMin(17) }
func detectJDKsMin(required int) []JDK {
	seen := map[string]bool{}
	out := []JDK{}
	push := func(p string) {
		if j, e := jdkFromMin(p, required); e == nil {
			if arm64Windows() && nativeArmJDK(j) != nil {
				return
			}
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
	if p := strings.TrimSpace(os.Getenv("JAVA_HOME")); filepath.IsAbs(p) {
		push(p)
	}
	jn, _ := javaNames()
	for _, p := range filepath.SplitList(os.Getenv("PATH")) {
		if filepath.IsAbs(p) {
			push(filepath.Join(p, jn))
		}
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
				if j, e := jdkFromMin(p, required); e == nil {
					candidates = append(candidates, j)
				}
			}
		}
	}
	sort.SliceStable(candidates, func(i, k int) bool {
		if candidates[i].Version == candidates[k].Version {
			return newer(candidates[i].Text, candidates[k].Text)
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
	if arm64Windows() {
		return JDK{}, armError("No native ARM64 JDK 17+ found")
	}
	return JDK{}, fmt.Errorf("JDK 17+ not found. Install JDK 17/21/25 or set Scala Metals: JDK path in Winc settings")
}
