package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"sync"
)

const maxMessageSize = 256 * 1024 * 1024
const maxHeaderSize = 16 * 1024

// Only normalize the known Metals 1.6.9 shutdown incompatibility.
// Other requests, notifications and responses are passed through unchanged.
type shutdownTracker struct {
	mu  sync.Mutex
	ids map[string]struct{}
}

type rpcEnvelope struct {
	ID     json.RawMessage `json:"id"`
	Method string          `json:"method"`
	Result json.RawMessage `json:"result"`
}

func (s *shutdownTracker) request(body []byte) {
	if !bytes.Contains(body, []byte("shutdown")) {
		return
	}
	var m rpcEnvelope
	if json.Unmarshal(body, &m) != nil || m.Method != "shutdown" || len(m.ID) == 0 || string(m.ID) == "null" {
		return
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.ids == nil {
		s.ids = make(map[string]struct{})
	}
	s.ids[string(m.ID)] = struct{}{}
}
func (s *shutdownTracker) response(body []byte) []byte {
	s.mu.Lock()
	pending := len(s.ids) > 0
	s.mu.Unlock()
	if !pending {
		return body
	}
	var m rpcEnvelope
	if json.Unmarshal(body, &m) != nil || m.Method != "" || len(m.ID) == 0 {
		return body
	}
	s.mu.Lock()
	id := string(m.ID)
	_, ok := s.ids[id]
	if ok {
		delete(s.ids, id)
	}
	s.mu.Unlock()
	if !ok {
		return body
	}
	// Empty object is the only result normalized; errors and non-empty results
	// must remain visible. A null result is already valid.
	var obj map[string]json.RawMessage
	if len(m.Result) == 0 || json.Unmarshal(m.Result, &obj) != nil || obj == nil || len(obj) != 0 {
		return body
	}
	var raw map[string]json.RawMessage
	if json.Unmarshal(body, &raw) != nil {
		return body
	}
	raw["result"] = json.RawMessage("null")
	fixed, err := json.Marshal(raw)
	if err != nil {
		return body
	}
	return fixed
}

func readFrame(r *bufio.Reader) ([]byte, []byte, error) {
	var header bytes.Buffer
	length := -1
	for {
		line, err := r.ReadSlice('\n')
		if err != nil {
			if errors.Is(err, io.EOF) && header.Len() == 0 && len(line) == 0 {
				return nil, nil, io.EOF
			}
			return nil, nil, fmt.Errorf("incomplete LSP header: %w", err)
		}
		if header.Len()+len(line) > maxHeaderSize {
			return nil, nil, errors.New("LSP header too large")
		}
		header.Write(line)
		if bytes.Equal(line, []byte("\r\n")) || bytes.Equal(line, []byte("\n")) {
			break
		}
		name, value, ok := strings.Cut(strings.TrimSpace(string(line)), ":")
		if !ok {
			return nil, nil, errors.New("malformed LSP header")
		}
		if strings.EqualFold(strings.TrimSpace(name), "Content-Length") {
			if length != -1 {
				return nil, nil, errors.New("duplicate Content-Length")
			}
			n, err := strconv.Atoi(strings.TrimSpace(value))
			if err != nil || n < 0 || n > maxMessageSize {
				return nil, nil, errors.New("invalid LSP content length")
			}
			length = n
		}
	}
	if length < 0 {
		return nil, nil, errors.New("missing Content-Length")
	}
	body := make([]byte, length)
	if _, err := io.ReadFull(r, body); err != nil {
		return nil, nil, fmt.Errorf("incomplete LSP message: %w", err)
	}
	return header.Bytes(), body, nil
}

func relay(r io.Reader, w io.Writer, transform func([]byte) []byte) error {
	return relayChecked(r, w, func(body []byte) ([]byte, error) { return transform(body), nil })
}

func relayChecked(r io.Reader, w io.Writer, transform func([]byte) ([]byte, error)) error {
	br := bufio.NewReaderSize(r, maxHeaderSize)
	for {
		header, body, err := readFrame(br)
		if err == io.EOF {
			return nil
		}
		if err != nil {
			return err
		}
		fixed, err := transform(body)
		if err != nil {
			return err
		}
		if !bytes.Equal(fixed, body) {
			// Retain every header except Content-Length, which must be recomputed.
			var updated bytes.Buffer
			for _, line := range bytes.SplitAfter(header, []byte("\n")) {
				if len(line) == 0 {
					continue
				}
				name, _, ok := strings.Cut(strings.TrimSpace(string(line)), ":")
				if ok && strings.EqualFold(strings.TrimSpace(name), "Content-Length") {
					fmt.Fprintf(&updated, "Content-Length: %d\r\n", len(fixed))
				} else {
					updated.Write(line)
				}
			}
			header = updated.Bytes()
		}
		if _, err = io.Copy(w, bytes.NewReader(header)); err != nil {
			return err
		}
		if _, err = io.Copy(w, bytes.NewReader(fixed)); err != nil {
			return err
		}
	}
}

type bridge struct {
	input    io.WriteCloser
	output   io.ReadCloser
	tracker  shutdownTracker
	settings configTracker
}

func newBridge(cmd *exec.Cmd) (*bridge, error) {
	in, err := cmd.StdinPipe()
	if err != nil {
		return nil, err
	}
	out, err := cmd.StdoutPipe()
	if err != nil {
		_ = in.Close()
		return nil, err
	}
	return &bridge{input: in, output: out}, nil
}

func (b *bridge) wait(cmd *exec.Cmd) error {
	guardErrors := make(chan error, 1)
	go func() {
		defer b.input.Close()
		if err := relayChecked(os.Stdin, b.input, func(body []byte) ([]byte, error) {
			b.tracker.request(body)
			var out []byte
			var err error
			if b.settings.guard != nil {
				err = armHostCapabilities(body)
			}
			if err == nil {
				out, err = b.settings.responseChecked(body)
			}
			if err != nil {
				guardErrors <- err
				_ = cmd.Process.Kill()
			}
			return out, err
		}); err != nil && !errors.Is(err, os.ErrClosed) {
			fmt.Fprintln(os.Stderr, "[metals launcher] LSP input:", err)
		}
	}()
	err := relay(b.output, os.Stdout, func(body []byte) []byte { b.settings.request(body); return b.tracker.response(body) })
	if err != nil {
		_ = cmd.Process.Kill()
		_ = cmd.Wait()
		select {
		case guardErr := <-guardErrors:
			return guardErr
		default:
			return fmt.Errorf("LSP output: %w", err)
		}
	}
	waitErr := cmd.Wait()
	select {
	case guardErr := <-guardErrors:
		return guardErr
	default:
		return waitErr
	}
}
