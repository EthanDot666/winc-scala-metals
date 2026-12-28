package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
)

const version = "Scala Metals for Winc 0.4.0 / Metals 1.6.9"

type options struct {
	jdk, projectJDK string
	min, max        int
	extra           []string
	disablePrompt   bool
	settings        map[string]any
}

func parse(args []string) (options, error) {
	o := options{min: 128, max: 1024, disablePrompt: true, settings: map[string]any{}}
	for _, a := range args {
		k, v, ok := strings.Cut(a, "=")
		if !ok {
			return o, fmt.Errorf("invalid launcher option %q", a)
		}
		switch k {
		case "--jdk":
			o.jdk = v
		case "--project-jdk":
			o.projectJDK = v
		case "--min-heap", "--max-heap":
			n, e := strconv.Atoi(v)
			if e != nil {
				return o, e
			}
			if k == "--min-heap" {
				o.min = n
			} else {
				o.max = n
			}
		case "--jvm-options":
			if strings.TrimSpace(v) != "" {
				if e := json.Unmarshal([]byte(v), &o.extra); e != nil {
					return o, fmt.Errorf("JVM options must be a JSON string array: %w", e)
				}
			}
		case "--disable-show-message-request":
			b, e := strconv.ParseBool(v)
			if e != nil {
				return o, e
			}
			o.disablePrompt = b
		default:
			if !strings.HasPrefix(k, "--setting:") {
				return o, fmt.Errorf("unknown option %q", k)
			}
			typ, name, ok := strings.Cut(strings.TrimPrefix(k, "--setting:"), ":")
			if !ok {
				return o, fmt.Errorf("invalid setting %q", k)
			}
			if v == "" || (name == "targetBuildTool" && v == "auto") {
				continue
			}
			var value any
			switch typ {
			case "string":
				value = v
			case "boolean":
				b, e := strconv.ParseBool(v)
				if e != nil {
					return o, e
				}
				value = b
			case "number":
				n, e := strconv.Atoi(v)
				if e != nil {
					return o, e
				}
				value = n
			case "array":
				var list []string
				if e := json.Unmarshal([]byte(v), &list); e != nil {
					return o, fmt.Errorf("setting %s requires JSON string array: %w", name, e)
				}
				if list == nil {
					return o, fmt.Errorf("setting %s requires array, not null", name)
				}
				value = list
			case "object":
				var obj map[string]any
				if e := json.Unmarshal([]byte(v), &obj); e != nil {
					return o, fmt.Errorf("setting %s requires JSON object: %w", name, e)
				}
				if obj == nil {
					return o, fmt.Errorf("setting %s requires object, not null", name)
				}
				value = obj
			default:
				return o, fmt.Errorf("unsupported setting type %s", typ)
			}
			insert(o.settings, strings.Split(name, "."), value)
		}
	}
	if o.min < 16 || o.max < 256 || o.min > o.max || o.max > 32768 {
		return o, fmt.Errorf("invalid heap: 16 <= min <= max, 256 <= max <= 32768 MiB")
	}
	for _, opt := range o.extra {
		for _, prefix := range []string{"-Xms", "-Xmx", "-jar", "-cp", "-classpath", "--class-path", "--module-path", "-m", "--module", "-Dmetals.disable-show-message-request"} {
			if strings.HasPrefix(opt, prefix) {
				return o, fmt.Errorf("conflicting JVM option %q", opt)
			}
		}
		if !strings.HasPrefix(opt, "-") || strings.ContainsAny(opt, "\r\n\x00") {
			return o, fmt.Errorf("invalid JVM option %q", opt)
		}
	}
	return o, nil
}
func insert(m map[string]any, path []string, v any) {
	if len(path) == 1 {
		m[path[0]] = v
		return
	}
	sub, ok := m[path[0]].(map[string]any)
	if !ok {
		sub = map[string]any{}
		m[path[0]] = sub
	}
	insert(sub, path[1:], v)
}
func jvmArgs(o options, jar string) []string {
	args := []string{fmt.Sprintf("-Xms%dm", o.min), fmt.Sprintf("-Xmx%dm", o.max), "-Dfile.encoding=UTF-8", fmt.Sprintf("-Dmetals.disable-show-message-request=%t", o.disablePrompt)}
	args = append(args, o.extra...)
	return append(args, "-jar", jar)
}
func run() error {
	executable, e := os.Executable()
	if e != nil {
		return e
	}
	dir := filepath.Dir(executable)
	args := os.Args[1:]
	if len(args) == 1 {
		switch args[0] {
		case "--version":
			fmt.Println(version)
			return nil
		case "--launcher-path":
			fmt.Println(executable + "\tBundled Metals 1.6.9")
			return nil
		case "--list-jdks", "--list-project-jdks":
			minimum := 17
			if args[0] == "--list-project-jdks" {
				minimum = 8
			}
			for _, j := range detectJDKsMin(minimum) {
				fmt.Printf("%s\tJDK %s — %s\n", j.Home, j.Text, j.Home)
			}
			return nil
		case "--list-sbt":
			for _, p := range detectSbt() {
				fmt.Printf("%s\t%s\n", p, p)
			}
			return nil
		case "--winc-main":
			return nil
		}
	}
	check := len(args) > 0 && args[0] == "--check"
	if check {
		args = args[1:]
	}
	o, e := parse(args)
	if e != nil {
		return e
	}
	j, e := chooseJDK(o.jdk)
	if e != nil {
		if arm64Windows() {
			return armError("Unable to select Metals JDK: " + e.Error())
		}
		return e
	}
	pj := j
	if o.projectJDK != "" {
		pj, e = jdkFromMin(o.projectJDK, 8)
		if e != nil {
			if arm64Windows() {
				return armError("Unable to select project JDK: " + e.Error())
			}
			return fmt.Errorf("project JDK: %w", e)
		}
		o.settings["javaHome"] = pj.Home
	} else {
		o.settings["javaHome"] = j.Home
	}
	if path, ok := o.settings["sbtScript"].(string); ok {
		validated, err := validateSbt(path)
		if err != nil {
			if arm64Windows() {
				return armError("Invalid sbt path: " + err.Error())
			}
			return err
		}
		o.settings["sbtScript"] = validated
	}
	guard, e := armPreflight(&o, j, pj)
	if e != nil {
		return e
	}
	jar := filepath.Join(dir, "metals-server.jar")
	if !existing(jar) {
		return fmt.Errorf("bundled Metals JAR missing: %s", jar)
	}
	if check {
		fmt.Fprintln(os.Stderr, version)
		fmt.Fprintf(os.Stderr, "Metals JDK: %s (%s)\nProject JDK: %s\nHeap: %d–%d MiB\n", j.Home, j.Text, o.settings["javaHome"], o.min, o.max)
		if p, ok := o.settings["sbtScript"]; ok {
			fmt.Fprintln(os.Stderr, "sbt executable:", p)
		} else {
			fmt.Fprintln(os.Stderr, "sbt executable: Metals default (select a detected local script in plugin settings if needed)")
		}
		if guard != nil {
			fmt.Fprintln(os.Stderr, "Windows ARM64 direct sbt BSP preflight passed; verify local workspace BSP metadata.")
		}
		fmt.Fprintf(os.Stderr, "Build tool: %v; native BSP preferred: %v\n", o.settings["targetBuildTool"], o.settings["defaultBspToBuildTool"])
		cmd := exec.Command(j.Java, "-version")
		cmd.Stdout = os.Stderr
		cmd.Stderr = os.Stderr
		return cmd.Run()
	}
	cmd := exec.Command(j.Java, jvmArgs(o, jar)...)
	cmd.Stderr = os.Stderr
	// Ensure build tools launched by Metals inherit the selected JDK.
	for _, entry := range os.Environ() {
		if !strings.EqualFold(strings.SplitN(entry, "=", 2)[0], "JAVA_HOME") {
			cmd.Env = append(cmd.Env, entry)
		}
	}
	cmd.Env = append(cmd.Env, "JAVA_HOME="+j.Home)
	b, e := newBridge(cmd)
	if e != nil {
		return e
	}
	b.settings.defaults = o.settings
	b.settings.guard = guard
	return runChild(cmd, b)
}
func main() {
	if e := run(); e != nil {
		fmt.Fprintln(os.Stderr, "[metals launcher]", e)
		var exit *exec.ExitError
		if errors.As(e, &exit) && exit.ExitCode() > 0 {
			os.Exit(exit.ExitCode())
		}
		os.Exit(1)
	}
}
