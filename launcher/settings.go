package main

import (
	"bytes"
	"encoding/json"
	"sync"
)

type configTracker struct {
	defaults map[string]any
	mu       sync.Mutex
	pending  map[string][]string
}

func (c *configTracker) request(body []byte) {
	if !bytes.Contains(body, []byte("workspace/configuration")) {
		return
	}
	var m struct {
		ID     json.RawMessage `json:"id"`
		Method string          `json:"method"`
		Params struct {
			Items []struct {
				Section string `json:"section"`
			} `json:"items"`
		} `json:"params"`
	}
	if json.Unmarshal(body, &m) != nil || m.Method != "workspace/configuration" || len(m.ID) == 0 {
		return
	}
	sections := make([]string, len(m.Params.Items))
	wanted := false
	for i, item := range m.Params.Items {
		sections[i] = item.Section
		wanted = wanted || item.Section == "metals" || item.Section == ""
	}
	if !wanted {
		return
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.pending == nil {
		c.pending = map[string][]string{}
	}
	if len(c.pending) < 4096 {
		c.pending[string(m.ID)] = sections
	}
}

// Explicit Winc per-server or project JSON takes precedence; recursively merge nested settings.
func merge(base, over map[string]any) map[string]any {
	out := map[string]any{}
	for k, v := range base {
		out[k] = v
	}
	for k, v := range over {
		if a, ok := out[k].(map[string]any); ok {
			if b, ok := v.(map[string]any); ok {
				out[k] = merge(a, b)
				continue
			}
		}
		out[k] = v
	}
	return out
}
func (c *configTracker) response(body []byte) []byte {
	c.mu.Lock()
	pending := len(c.pending) > 0
	c.mu.Unlock()
	if !pending {
		return body
	}
	var m map[string]json.RawMessage
	if json.Unmarshal(body, &m) != nil || len(m["method"]) != 0 {
		return body
	}
	id := string(m["id"])
	c.mu.Lock()
	sections, ok := c.pending[id]
	if ok {
		delete(c.pending, id)
	}
	c.mu.Unlock()
	if !ok || len(m["error"]) > 0 {
		return body
	}
	var result []any
	if json.Unmarshal(m["result"], &result) != nil || len(result) != len(sections) {
		return body
	}
	for i, section := range sections {
		obj, _ := result[i].(map[string]any)
		switch section {
		case "metals":
			result[i] = merge(c.defaults, obj)
		case "":
			result[i] = merge(map[string]any{"metals": c.defaults}, obj)
		}
	}
	raw, e := json.Marshal(result)
	if e != nil {
		return body
	}
	m["result"] = raw
	out, e := json.Marshal(m)
	if e != nil {
		return body
	}
	return out
}
