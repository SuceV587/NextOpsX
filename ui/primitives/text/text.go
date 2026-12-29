// Package text holds small display-string helpers shared by views.
package text

import "strings"

// LiveTail keeps the newest output within limit bytes, dropping a partial
// first line and marking the cut with an ellipsis.
func LiveTail(s string, limit int) string {
	if len(s) <= limit {
		return s
	}
	s = s[len(s)-limit:]
	if i := strings.IndexByte(s, '\n'); i >= 0 {
		s = s[i+1:]
	}
	return "…\n" + s
}

// Truncate keeps a header within max runes, ending with an ellipsis.
func Truncate(s string, max int) string {
	r := []rune(s)
	if len(r) <= max {
		return s
	}
	return string(r[:max-1]) + "…"
}
