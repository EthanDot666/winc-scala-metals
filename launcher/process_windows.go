package main

import (
	"fmt"
	"os"
	"os/exec"
	"syscall"
	"unsafe"
)

const (
	createNoWindow                    = 0x08000000
	jobObjectExtendedLimitInformation = 9
	jobObjectLimitKillOnJobClose      = 0x2000
	processSetQuota                   = 0x0100
	processTerminate                  = 0x0001
)

type basicLimits struct {
	PerProcessUserTimeLimit, PerJobUserTimeLimit int64
	LimitFlags                                   uint32
	MinimumWorkingSetSize, MaximumWorkingSetSize uintptr
	ActiveProcessLimit                           uint32
	Affinity                                     uintptr
	PriorityClass, SchedulingClass               uint32
}
type ioCounters struct{ ReadOperationCount, WriteOperationCount, OtherOperationCount, ReadTransferCount, WriteTransferCount, OtherTransferCount uint64 }
type extendedLimits struct {
	BasicLimitInformation                                                        basicLimits
	IoInfo                                                                       ioCounters
	ProcessMemoryLimit, JobMemoryLimit, PeakProcessMemoryUsed, PeakJobMemoryUsed uintptr
}

func runChild(cmd *exec.Cmd, b *bridge) error {
	k := syscall.NewLazyDLL("kernel32.dll")
	createJob := k.NewProc("CreateJobObjectW")
	setJob := k.NewProc("SetInformationJobObject")
	assignJob := k.NewProc("AssignProcessToJobObject")
	job, _, err := createJob.Call(0, 0)
	if job == 0 {
		return fmt.Errorf("CreateJobObject: %w", err)
	}
	defer syscall.CloseHandle(syscall.Handle(job))
	lim := extendedLimits{}
	lim.BasicLimitInformation.LimitFlags = jobObjectLimitKillOnJobClose
	ok, _, err := setJob.Call(job, jobObjectExtendedLimitInformation, uintptr(unsafe.Pointer(&lim)), unsafe.Sizeof(lim))
	if ok == 0 {
		return fmt.Errorf("SetInformationJobObject: %w", err)
	}
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: createNoWindow}
	if err := cmd.Start(); err != nil {
		return err
	}
	h, err := syscall.OpenProcess(processSetQuota|processTerminate, false, uint32(cmd.Process.Pid))
	if err != nil {
		_ = cmd.Process.Kill()
		_ = cmd.Wait()
		return fmt.Errorf("OpenProcess: %w", err)
	}
	ok, _, err = assignJob.Call(job, uintptr(h))
	_ = syscall.CloseHandle(h)
	if ok == 0 {
		// Winc itself uses a job object. On systems that disallow nested jobs,
		// keep compatibility and warn on stderr, not the LSP channel.
		fmt.Fprintln(os.Stderr, "[metals launcher] nested process job unavailable; editor may still manage the process tree:", err)
	}
	return b.wait(cmd)
}
