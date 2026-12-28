package main

import (
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
)

func mockJDK(t *testing.T, home, version string) {
	t.Helper()
	if e := os.MkdirAll(filepath.Join(home, "bin"), 0755); e != nil {
		t.Fatal(e)
	}
	j, c := javaNames()
	var fixture []byte
	// Metadata-only discovery fixture, never executed. On native ARM64 use
	// the Go test executable PE as an architecture-valid header.
	if arm64Windows() {
		exe, e := os.Executable()
		if e != nil {
			t.Fatal(e)
		}
		fixture, e = os.ReadFile(exe)
		if e != nil {
			t.Fatal(e)
		}
	}
	for _, n := range []string{j, c} {
		if e := os.WriteFile(filepath.Join(home, "bin", n), fixture, 0755); e != nil {
			t.Fatal(e)
		}
	}
	if e := os.WriteFile(filepath.Join(home, "release"), []byte("JAVA_VERSION=\""+version+"\"\n"), 0644); e != nil {
		t.Fatal(e)
	}
}

// EvalSymlinks canonicalizes Windows case/short paths; assert file identity.
func samePath(a, b string) bool {
	x, e := os.Stat(a)
	y, f := os.Stat(b)
	return e == nil && f == nil && os.SameFile(x, y)
}
func TestDiscoverJDK(t *testing.T) {
	root := t.TempDir()
	a := filepath.Join(root, "JDK 8")
	b := filepath.Join(root, "JDK 21")
	c := filepath.Join(root, "JDK 25")
	mockJDK(t, a, "1.8.0_412")
	mockJDK(t, b, "21.0.13.1")
	mockJDK(t, c, "25.0.1")
	t.Setenv("JAVA_HOME", b)
	t.Setenv("PATH", strings.Join([]string{filepath.Join(a, "bin"), filepath.Join(c, "bin"), filepath.Join(b, "bin"), "."}, string(os.PathListSeparator)))
	if j, e := chooseJDK(""); e != nil || !samePath(j.Home, b) {
		t.Fatalf("server JAVA_HOME priority: %+v %v", j, e)
	}
	if _, e := chooseJDK(a); e == nil {
		t.Fatal("server accepted JDK8")
	}
	if _, e := jdkFromMin(a, 8); e != nil {
		t.Fatal(e)
	}
	if _, e := chooseJDK(filepath.Join(root, "bad")); e == nil {
		t.Fatal("explicit failed path must not fallback")
	}
	all := detectJDKsMin(8)
	if len(all) < 3 || !samePath(all[0].Home, b) || !samePath(all[1].Home, a) || !samePath(all[2].Home, c) {
		t.Fatalf("PATH precedence: %+v", all)
	}
	all = detectJDKs()
	if len(all) < 2 || !samePath(all[0].Home, b) || !samePath(all[1].Home, c) {
		t.Fatalf("PATH fallback: %+v", all)
	}
}
func TestVersionOrder(t *testing.T) {
	if !newer("21.0.13.1", "21.0.9") || newer("21.0.2", "21.0.12") || !newer("1.8.0_412", "1.8.0_99") {
		t.Fatal("numeric version ordering failed")
	}
}
func TestSbtDiscovery(t *testing.T) {
	root := filepath.Join(t.TempDir(), "sbt install")
	if e := os.MkdirAll(root, 0755); e != nil {
		t.Fatal(e)
	}
	name := "sbt"
	if runtime.GOOS == "windows" {
		name = "sbt.bat"
	}
	p := filepath.Join(root, name)
	if e := os.WriteFile(p, nil, 0755); e != nil {
		t.Fatal(e)
	}
	t.Setenv("PATH", root+string(os.PathListSeparator)+".")
	found := detectSbt()
	if len(found) == 0 || !samePath(found[0], p) {
		t.Fatalf("sbt discover: %+v", found)
	}
	if _, e := validateSbt("sbt"); e == nil {
		t.Fatal("relative script should reject")
	}
	if _, e := validateSbt(filepath.Join(root, "missing")); e == nil {
		t.Fatal("missing script should reject")
	}
}
