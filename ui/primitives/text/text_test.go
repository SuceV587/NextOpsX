package text

import (
	"strings"
	"testing"
)

func TestTruncateCommand(t *testing.T) {
	long := strings.Repeat("x", 200)
	got := Truncate(long, 72)
	if n := len([]rune(got)); n != 72 {
		t.Fatalf("length = %d, want 72: %q", n, got)
	}
	if !strings.HasSuffix(got, "…") {
		t.Fatalf("missing ellipsis: %q", got)
	}
	if short := Truncate("ls -la", 72); short != "ls -la" {
		t.Fatalf("short command changed: %q", short)
	}
}

func TestLiveOutputTail(t *testing.T) {
	s := "old\n" + strings.Repeat("x", 200)
	got := LiveTail(s, 100)
	if !strings.HasPrefix(got, "…\n") {
		t.Fatalf("missing tail marker: %q", got)
	}
	if !strings.HasSuffix(got, "x") {
		t.Fatalf("did not keep the newest output: %q", got)
	}
	if short := LiveTail("short", 100); short != "short" {
		t.Fatalf("short output changed: %q", short)
	}
}
