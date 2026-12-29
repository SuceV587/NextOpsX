// Package components holds view pieces shared by feature panels: status text,
// icon buttons, terminal output and the query result grid.
package components

import (
	"github.com/egoist/mygo/ui"

	"nextopsx/ui/theme"
)

// ErrorText renders a wrapped error line.
func ErrorText(c *ui.Context, msg string, t *ui.Theme) {
	ui.Text(c, msg).FontSize(theme.FontSize(13)).TextColor(t.Danger).Wrap()
}

// Hint renders a muted one-line hint.
func Hint(c *ui.Context, text string, t *ui.Theme) {
	ui.Text(c, text).FontSize(theme.FontSize(13)).TextColor(t.TextMuted)
}
