package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"testing"
)

func TestShutdownCompatibility(t *testing.T) {
	var tr shutdownTracker
	tr.request([]byte(`{"jsonrpc":"2.0","id":1,"method":"shutdown"}`))
	non := []byte(`{"jsonrpc":"2.0","id":2,"result":{}}`)
	if !bytes.Equal(tr.response(non), non) {
		t.Fatal("unrelated response changed")
	}
	in := []byte(`{"jsonrpc":"2.0","id":1,"result":{}}`)
	fixed := tr.response(in)
	var m rpcEnvelope
	if json.Unmarshal(fixed, &m) != nil || string(m.Result) != "null" {
		t.Fatalf("did not normalize: %s", fixed)
	}
	if !bytes.Equal(tr.response(in), in) {
		t.Fatal("duplicate response normalized")
	}
	tr.request([]byte(`{"jsonrpc":"2.0","id":"abc","method":"shutdown"}`))
	failure := []byte(`{"jsonrpc":"2.0","id":"abc","error":{"code":-1,"message":"failure"}}`)
	if !bytes.Equal(tr.response(failure), failure) {
		t.Fatal("real error hidden")
	}
}
func TestFrameRelay(t *testing.T) {
	var tr shutdownTracker
	tr.request([]byte(`{"id":1,"method":"shutdown"}`))
	input := []byte(`{"jsonrpc":"2.0","id":1,"result":{}}`)
	var framed bytes.Buffer
	fmt.Fprintf(&framed, "Content-Length: %d\r\nContent-Type: application/vscode-jsonrpc; charset=utf-8\r\n\r\n", len(input))
	framed.Write(input)
	original := []byte(`{"jsonrpc":"2.0","id":3,"result":"你好"}`)
	fmt.Fprintf(&framed, "Content-Length: %d\r\n\r\n", len(original))
	framed.Write(original)
	var out bytes.Buffer
	if err := relay(&framed, &out, tr.response); err != nil {
		t.Fatal(err)
	}
	if !bytes.Contains(out.Bytes(), []byte("Content-Type: application/vscode-jsonrpc; charset=utf-8")) {
		t.Fatal("lost content-type")
	}
	if !bytes.Contains(out.Bytes(), []byte(`"result":null`)) || !bytes.Contains(out.Bytes(), original) {
		t.Fatal(out.String())
	}
}
