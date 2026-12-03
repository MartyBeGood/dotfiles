-- Neutral grey, four syntax colors: green strings, red comments, purple globals, blue functions.
-- Neovim re-sources this file when 'background' changes, so toggling switches variants.
local hues = require("mini.hues")

local is_dark = vim.o.background == "dark"
local p = hues.make_palette({
  background = is_dark and "#242424" or "#f5f5f5",
  foreground = is_dark and "#d4d4d4" or "#202020",
  saturation = is_dark and "medium" or "high",
})
hues.apply_palette(p)

local function hi(group, spec) vim.api.nvim_set_hl(0, group, spec) end

-- The four colors
hi("Comment", { fg = p.red, italic = true })
hi("String", { fg = p.green })
hi("Constant", { fg = p.purple })
hi("Type", { fg = p.purple })
hi("@module", { fg = p.purple })
hi("@constructor", { link = "Type" })
hi("@variable.builtin", { link = "Constant" })
hi("Function", { fg = p.blue })
hi("@function.builtin", { link = "Function" })

-- Everything else stays plain text
hi("Identifier", { fg = p.fg })
hi("Special", { fg = p.fg })
hi("PreProc", { fg = p.fg })
hi("Delimiter", { fg = p.fg_mid })
hi("@variable.parameter", { fg = p.fg })
hi("@punctuation.special", { fg = p.fg })
for _, group in ipairs({ "@keyword.import", "@keyword.return", "@keyword.debug", "@keyword.directive" }) do
  hi(group, { link = "Keyword" })
end

-- Editor UI colors from Mofiqul/vscode.nvim (lua/vscode/colors.lua and theme.lua)
-- stylua: ignore
local ui = is_dark and {
  cursorline = "#222222",
  line_nr = "#5a5a5a",
  line_nr_cur = "#bbbbbb",
  selection = "#264f78",
  search = "#613315",
  search_cur = "#515c6a",
  match_paren = "#51504f",
  popup = "#202020",
  popup_sel = "#04395e",
  popup_fg = "#bbbbbb",
  scrollbar = "#343b41",
  reference = "#343b41",
  status = "#373737",
  status_nc = "#252526",
  tab = "#2d2d2d",
  tab_fill = "#252526",
  tab_sel = "#1f1f1f",
  split = "#444444",
  fold = "#202d39",
  nontext = "#5a5a5a",
  suggestion = "#6a6a6a",
  diff_add = "#4b5632",
  diff_change = "#4b1818",
  diff_delete = "#6f1313",
  error = "#f44747",
  warn = "#dcdcaa",
  info = "#569cd6",
  ok = "#4ec9b0",
  git_add = "#6a9955",
  git_change = "#dcdcaa",
  indent = "#404040",
  indent_scope = "#707070",
} or {
  cursorline = "#e5e5e5",
  line_nr = "#098658",
  line_nr_cur = "#000000",
  selection = "#add6ff",
  search = "#f8c9ab",
  search_cur = "#a8ac94",
  match_paren = "#b2dfdb",
  popup = "#f8f8f8",
  popup_sel = "#e8e8e8",
  popup_fg = "#000000",
  scrollbar = "#767676",
  reference = "#d7eafe",
  status = "#e5e5e5",
  status_nc = "#c4c4c4",
  tab = "#cecece",
  tab_fill = "#e8e8e8",
  tab_sel = "#ffffff",
  split = "#dddddd",
  fold = "#e6f3ff",
  nontext = "#cecece",
  suggestion = "#868686",
  diff_add = "#ebf1dd",
  diff_change = "#ffcccc",
  diff_delete = "#ffa3a3",
  error = "#ff0000",
  warn = "#795e26",
  info = "#0000ff",
  ok = "#16825d",
  git_add = "#008000",
  git_change = "#795e26",
  indent = "#d2d2d2",
  indent_scope = "#929292",
}

hi("CursorLine", { bg = ui.cursorline })
hi("CursorColumn", { bg = ui.cursorline })
hi("ColorColumn", { bg = ui.cursorline })
hi("LineNr", { fg = ui.line_nr })
hi("CursorLineNr", { fg = ui.line_nr_cur })
hi("Visual", { bg = ui.selection })
hi("Search", { bg = ui.search })
hi("IncSearch", { bg = ui.search_cur })
hi("CurSearch", { link = "IncSearch" })
hi("MatchParen", { bg = ui.match_paren })
hi("Pmenu", { fg = ui.popup_fg, bg = ui.popup })
hi("PmenuSel", { fg = ui.popup_fg, bg = ui.popup_sel })
hi("PmenuSbar", { bg = ui.scrollbar })
hi("PmenuThumb", { bg = ui.popup_fg })
hi("NormalFloat", { fg = p.fg, bg = ui.popup })
hi("FloatBorder", { fg = ui.split, bg = ui.popup })
hi("StatusLine", { fg = p.fg, bg = ui.status })
hi("StatusLineNC", { fg = p.fg, bg = ui.status_nc })
hi("TabLine", { fg = p.fg, bg = ui.tab })
hi("TabLineFill", { fg = p.fg, bg = ui.tab_fill })
hi("TabLineSel", { fg = p.fg, bg = ui.tab_sel })
hi("WinSeparator", { fg = ui.split })
hi("Folded", { bg = ui.fold })
hi("NonText", { fg = ui.nontext })
hi("Whitespace", { fg = ui.nontext })
hi("DiffAdd", { bg = ui.diff_add })
hi("DiffChange", { bg = ui.diff_change })
hi("DiffDelete", { bg = ui.diff_delete })
hi("DiffText", { bg = ui.diff_delete })
hi("DiagnosticError", { fg = ui.error })
hi("DiagnosticWarn", { fg = ui.warn })
hi("DiagnosticInfo", { fg = ui.info })
hi("DiagnosticHint", { fg = ui.info })
hi("DiagnosticOk", { fg = ui.ok })
hi("DiagnosticUnderlineError", { undercurl = true, sp = ui.error })
hi("DiagnosticUnderlineWarn", { undercurl = true, sp = ui.warn })
hi("DiagnosticUnderlineInfo", { undercurl = true, sp = ui.info })
hi("DiagnosticUnderlineHint", { undercurl = true, sp = ui.info })
hi("LspReferenceText", { bg = ui.reference })
hi("LspReferenceRead", { bg = ui.reference })
hi("LspReferenceWrite", { bg = ui.reference })
hi("LspInlayHint", { fg = ui.suggestion })
hi("GitSignsAdd", { fg = ui.git_add })
hi("GitSignsChange", { fg = ui.git_change })
hi("GitSignsDelete", { fg = ui.error })
hi("SnacksIndent", { fg = ui.indent, nocombine = true })
hi("SnacksIndentScope", { fg = ui.indent_scope, nocombine = true })

vim.g.colors_name = "plaster"
