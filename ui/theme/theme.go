// Package theme holds the app's visual tokens: theme construction, interface
// scale and the fixed terminal palette. It is the single place views take
// colors and font sizes from.
package theme

import "github.com/egoist/mygo/ui"

// Theme modes, matching the values stored in user preferences.
const (
	ModeSystem = "system"
	ModeLight  = "light"
	ModeDark   = "dark"
)

// Terminal palette: intentionally fixed rather than following the window
// theme, so command output reads as a terminal in both light and dark UIs.
var (
	TerminalBg     = ui.RGB(24, 24, 27)
	TerminalBorder = ui.RGB(63, 63, 70)
	TerminalFg     = ui.RGB(228, 228, 231)
	TerminalMuted  = ui.RGB(161, 161, 170)
)

// Base themes are created once; each frame copies one and applies the
// desktop's preferences, so an explicit theme keeps accent, contrast and text
// scale like the system-following default does.
var (
	lightThemeBase = ui.LightTheme()
	darkThemeBase  = ui.DarkTheme()
	passTheme      ui.Theme
)

// Apply applies the user's theme mode and interface scale (percent, 100 =
// normal). The root view rebuilds every frame, which is where SetTheme takes
// effect for the whole tree.
func Apply(c *ui.Context, mode string, percent int) {
	scale := float32(percent) / 100
	if scale <= 0 {
		scale = 1
	}
	SetScale(scale)

	prefs := c.Preferences()
	var t ui.Theme
	switch mode {
	case ModeLight:
		t = *lightThemeBase
		t.FontSize = 13
		followPreferences(&t, prefs)
	case ModeDark:
		t = *darkThemeBase
		t.FontSize = 13
		followPreferences(&t, prefs)
	default:
		// 跟随系统：默认主题已应用外观与系统文字缩放，这里统一基准字号。
		t = *c.Theme()
		textScale := prefs.TextScale
		if textScale <= 0 {
			textScale = 1
		}
		t.FontSize = 13 * textScale
	}
	if scale != 1 {
		t.FontSize *= scale
		t.Spacing *= scale
		t.Radius *= scale
	}
	passTheme = t
	c.SetTheme(&passTheme)
}

// followPreferences mirrors MyGo's unexported Theme.follow (v0.4.8), which the
// default theme applies but an overriding theme does not.
func followPreferences(t *ui.Theme, p ui.Preferences) {
	if a := p.Accent; a.A > 0 {
		a.A = 255
		black := ui.Color{A: 255}
		white := ui.Color{R: 255, G: 255, B: 255, A: 255}
		t.Accent = a
		if t.Dark {
			t.AccentHover = a.Mix(white, 0.2)
			t.AccentPressed = a.Mix(black, 0.15)
			t.Selection = a.Alpha(0.4)
			t.Focus = a.Mix(white, 0.2).Alpha(0.6)
		} else {
			t.AccentHover = a.Mix(black, 0.12)
			t.AccentPressed = a.Mix(black, 0.25)
			t.Selection = a.Alpha(0.25)
			t.Focus = a.Alpha(0.55)
		}
		l := uint8(0.2126*float32(a.R) + 0.7152*float32(a.G) + 0.0722*float32(a.B) + 0.5)
		t.AccentText = white
		if l > 165 {
			t.AccentText = ui.Color{R: 24, G: 24, B: 27, A: 255}
		}
	}
	if p.HighContrast {
		t.Border = t.Border.Mix(t.Text, 0.45)
		t.TextMuted = t.TextMuted.Mix(t.Text, 0.4)
		t.Focus.A = 255
		t.Scrollbar = t.Scrollbar.Alpha(1.6)
	}
	if s := p.TextScale; s > 0 && s != 1 {
		t.FontSize *= s
	}
}
