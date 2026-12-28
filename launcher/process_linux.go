package main

import (
	"os"
	"os/exec"
	"os/signal"
	"syscall"
)

func runChild(cmd *exec.Cmd, b *bridge) error {
	// Winc already manages the language server's process group. Keep it inherited.
	cmd.SysProcAttr = &syscall.SysProcAttr{Pdeathsig: syscall.SIGKILL}
	sig := make(chan os.Signal, 1)
	signal.Notify(sig, os.Interrupt, syscall.SIGTERM)
	defer signal.Stop(sig)
	if err := cmd.Start(); err != nil {
		return err
	}
	done := make(chan struct{})
	go func() {
		select {
		case s := <-sig:
			_ = cmd.Process.Signal(s)
		case <-done:
		}
	}()
	err := b.wait(cmd)
	close(done)
	return err
}
