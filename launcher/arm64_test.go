package main

import (
	"encoding/json"
	"path/filepath"
	"strings"
	"testing"
)

func TestARMSettingsGuard(t *testing.T) {
	jdk := filepath.Join("test", "jdk")
	sbt := filepath.Join("test", "sbt.bat")
	base := map[string]any{"javaHome": jdk, "sbtScript": sbt, "targetBuildTool": "sbt", "defaultBspToBuildTool": true}
	if err := armSettings(base, jdk, sbt); err != nil {
		t.Fatal(err)
	}
	for _, over := range []map[string]any{{"defaultBspToBuildTool": false}, {"targetBuildTool": "mill"}, {"sbtScript": "other"}, {"javaHome": "other"}, {"default-bsp-to-build-tool": "false"}, {"target-build-tool": "mill"}, {"java-home": "other"}, {"sbt-script": "other"}} {
		if err := armSettings(merge(base, over), jdk, sbt); err == nil {
			t.Errorf("accepted conflict: %v", over)
		}
	}
	tracker := configTracker{defaults: base, guard: func(m map[string]any) error { return armSettings(m, jdk, sbt) }}
	tracker.request([]byte(`{"id":"q","method":"workspace/configuration","params":{"items":[{"section":"metals"}]}}`))
	result, err := tracker.responseChecked([]byte(`{"id":"q","result":[{"defaultBspToBuildTool":false}]}`))
	if err == nil || result != nil {
		t.Fatalf("accepted live conflicting config %s %v", result, err)
	}
	tracker.request([]byte(`{"id":"q","method":"workspace/configuration","params":{"items":[{"section":"metals"}]}}`))
	result, err = tracker.responseChecked([]byte(`{"id":"q","result":[{"autoImportBuilds":"off"}]}`))
	if err != nil || !strings.Contains(string(result), `"defaultBspToBuildTool":true`) || !strings.Contains(string(result), `"autoImportBuilds":"off"`) {
		t.Fatalf("valid config rejected %s %v", result, err)
	}
	tracker.request([]byte(`{"id":"q","method":"workspace/configuration","params":{"items":[{"section":"metals"}]}}`))
	if _, err = tracker.responseChecked([]byte(`{"id":"q","error":{"code":-32601}}`)); err == nil {
		t.Fatal("fallback to unconfigured Bloop permitted")
	}
}
func TestARMHostCapabilities(t *testing.T) {
	for _, supported := range []bool{false, true} {
		body, _ := json.Marshal(map[string]any{"method": "initialize", "params": map[string]any{"capabilities": map[string]any{"workspace": map[string]any{"configuration": supported}}}})
		if err := armHostCapabilities(body); (err == nil) != supported {
			t.Fatalf("support=%v err=%v", supported, err)
		}
	}
	if err := armHostCapabilities([]byte(`{"method":"shutdown"}`)); err != nil {
		t.Fatal(err)
	}
}
