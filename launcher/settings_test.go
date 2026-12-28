package main

import (
	"encoding/json"
	"strings"
	"testing"
)

func TestConfigTracker(t *testing.T) {
	c := configTracker{defaults: map[string]any{"autoImportBuilds": "initial", "inlayHints": map[string]any{"inferredTypes": map[string]any{"enable": true}, "closingLabels": map[string]any{"enable": true}}}}
	c.request([]byte(`{"jsonrpc":"2.0","id":17,"method":"workspace/configuration","params":{"items":[{"section":"metals"},{"section":"other"}]}}`))
	b := c.response([]byte(`{"jsonrpc":"2.0","id":17,"result":[{"autoImportBuilds":"all","inlayHints":{"inferredTypes":{"enable":false}}},null]}`))
	var response map[string]any
	if e := json.Unmarshal(b, &response); e != nil {
		t.Fatal(e)
	}
	result := response["result"].([]any)
	m := result[0].(map[string]any)
	h := m["inlayHints"].(map[string]any)
	if m["autoImportBuilds"] != "all" || h["inferredTypes"].(map[string]any)["enable"] != false || h["closingLabels"].(map[string]any)["enable"] != true || result[1] != nil {
		t.Fatal(string(b))
	}
}
func TestOptions(t *testing.T) {
	o, e := parse([]string{"--jdk=/a b/jdk", "--max-heap=1536", `--jvm-options=["-XX:+UseG1GC"]`, "--setting:string:autoImportBuilds=all", "--setting:boolean:defaultBspToBuildTool=true", "--setting:boolean:inlayHints.inferredTypes.enable=true", `--setting:array:excludedPackages=["a","b"]`})
	if e != nil || o.max != 1536 || o.jdk != "/a b/jdk" || o.settings["defaultBspToBuildTool"] != true {
		t.Fatal(o, e)
	}
	if !strings.Contains(strings.Join(jvmArgs(o, "j"), " "), "-Xmx1536m") {
		t.Fatal("heap")
	}
	if _, e = parse([]string{`--jvm-options=["-Xmx5g"]`}); e == nil {
		t.Fatal("conflicting option accepted")
	}
}
