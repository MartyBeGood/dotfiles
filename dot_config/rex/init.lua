-- Rex config, migrated from zellij (~/.config/zellij/config.kdl).
-- Herdr, Ghostty and iTerm2 contributed no key bindings.
--
-- zellij ran with default_mode "locked": Rex with no mode active plays zellij's
-- locked mode, and zellij's normal mode is the Rex mode "leader" (ctrl+a).
-- SwitchToMode "locked" therefore means "return to no mode" (then_normal).

rex.action{
  name  = "then_normal",
  title = "Run an action and return to normal mode",
  args  = { action = "string", args = "object?" },
  run   = function(ctx, args)
    rex.client.queue(args.action, args.args or {})
    rex.client.queue("client.mode.exit_all")
  end,
}

for _, mode in ipairs({ "leader", "pane", "tab", "resize", "move", "scroll", "session" }) do
  rex.mode(mode, { exclusive = true })
end

-- locked (no mode) ----------------------------------------------------------
rex.bind("ctrl+a", "client.mode.enter", { name = "leader" })                 -- :23
-- shared_among "normal" "locked" (:154-157); MoveFocusOrTab does not switch tabs in Rex
rex.bind("alt+left", "pane.focus", { direction = "left" })
rex.bind("alt+down", "pane.focus", { direction = "down" })
rex.bind("alt+up", "pane.focus", { direction = "up" })
rex.bind("alt+right", "pane.focus", { direction = "right" })

-- leader (zellij normal) ----------------------------------------------------
rex.bind("leader/alt+left", "pane.focus", { direction = "left" })           -- :154
rex.bind("leader/alt+down", "pane.focus", { direction = "down" })           -- :155
rex.bind("leader/alt+up", "pane.focus", { direction = "up" })               -- :156
rex.bind("leader/alt+right", "pane.focus", { direction = "right" })         -- :157
rex.bind("leader/h", "then_normal", { action = "pane.focus", args = { direction = "left" } })   -- :7
rex.bind("leader/j", "then_normal", { action = "pane.focus", args = { direction = "down" } })   -- :8
rex.bind("leader/k", "then_normal", { action = "pane.focus", args = { direction = "up" } })     -- :9
rex.bind("leader/l", "then_normal", { action = "pane.focus", args = { direction = "right" } })  -- :10
rex.bind("leader/n", "then_normal", { action = "client.tab.next" })         -- :11
rex.bind("leader/p", "then_normal", { action = "client.tab.previous" })     -- :12
rex.bind("leader/w", "client.mode.enter", { name = "pane" })                -- :19
rex.bind("leader/x", "then_normal", { action = "pane.split", args = { direction = "down" } })   -- :20
rex.bind("leader/v", "then_normal", { action = "pane.split", args = { direction = "right" } })  -- :185
rex.bind("leader/c", "then_normal", { action = "client.tab.new" })          -- :188

-- pane ----------------------------------------------------------------------
rex.bind("pane/left", "pane.focus", { direction = "left" })                 -- :26
rex.bind("pane/down", "pane.focus", { direction = "down" })                 -- :27
rex.bind("pane/up", "pane.focus", { direction = "up" })                     -- :28
rex.bind("pane/right", "pane.focus", { direction = "right" })               -- :29
rex.bind("pane/d", "then_normal", { action = "pane.split", args = { direction = "down" } })     -- :30
rex.bind("pane/f", "then_normal", { action = "pane.zoom" })                 -- :32
rex.bind("pane/h", "pane.focus", { direction = "left" })                    -- :33
rex.bind("pane/j", "pane.focus", { direction = "down" })                    -- :34
rex.bind("pane/k", "pane.focus", { direction = "up" })                      -- :35
rex.bind("pane/l", "pane.focus", { direction = "right" })                   -- :36
rex.bind("pane/n", "then_normal", { action = "pane.split", args = { direction = "auto" } })     -- :37
rex.bind("pane/p", "client.mode.enter", { name = "leader" })                -- :38
rex.bind("pane/r", "then_normal", { action = "pane.rename" })               -- :39
rex.bind("pane/x", "then_normal", { action = "pane.close" })                -- :41
rex.bind("pane/tab", "pane.focus_next")                                     -- :43
rex.bind("pane/v", "then_normal", { action = "pane.split", args = { direction = "right" } })    -- :185

-- tab -----------------------------------------------------------------------
rex.bind("tab/left", "client.tab.previous")                                 -- :46
rex.bind("tab/shift+left", "client.tab.move", { direction = "backward" })   -- :47
rex.bind("tab/down", "client.tab.next")                                     -- :48
rex.bind("tab/up", "client.tab.previous")                                   -- :49
rex.bind("tab/right", "client.tab.next")                                    -- :50
rex.bind("tab/shift+right", "client.tab.move", { direction = "forward" })   -- :51
for i = 1, 9 do                                                             -- :52-60
  rex.bind("tab/" .. i, "then_normal", { action = "client.tab.goto", args = { index = i } })
end
rex.bind("tab/b", "then_normal", { action = "pane.move_to_new_tab" })       -- :63
rex.bind("tab/h", "client.tab.previous")                                    -- :64
rex.bind("tab/shift+h", "client.tab.move", { direction = "backward" })      -- :65
rex.bind("tab/j", "client.tab.next")                                        -- :66
rex.bind("tab/k", "client.tab.previous")                                    -- :67
rex.bind("tab/l", "client.tab.next")                                        -- :68
rex.bind("tab/shift+l", "client.tab.move", { direction = "forward" })       -- :69
rex.bind("tab/r", "then_normal", { action = "client.tab.rename" })          -- :70
rex.bind("tab/t", "client.mode.enter", { name = "leader" })                 -- :72
rex.bind("tab/x", "then_normal", { action = "client.tab.close" })           -- :73
rex.bind("tab/c", "then_normal", { action = "client.tab.new" })             -- :188

-- resize --------------------------------------------------------------------
rex.bind("resize/left", "pane.resize", { direction = "left" })              -- :77
rex.bind("resize/down", "pane.resize", { direction = "down" })              -- :78
rex.bind("resize/up", "pane.resize", { direction = "up" })                  -- :79
rex.bind("resize/right", "pane.resize", { direction = "right" })            -- :80
rex.bind("resize/h", "pane.resize", { direction = "left" })                 -- :88
rex.bind("resize/j", "pane.resize", { direction = "down" })                 -- :89
rex.bind("resize/k", "pane.resize", { direction = "up" })                   -- :90
rex.bind("resize/l", "pane.resize", { direction = "right" })                -- :91
rex.bind("resize/r", "client.mode.enter", { name = "leader" })              -- :92
rex.bind("resize/s", "client.mode.enter", { name = "pane" })                -- :194

-- move ----------------------------------------------------------------------
rex.bind("move/left", "pane.move", { direction = "left" })                  -- :95
rex.bind("move/down", "pane.move", { direction = "down" })                  -- :96
rex.bind("move/up", "pane.move", { direction = "up" })                      -- :97
rex.bind("move/right", "pane.move", { direction = "right" })                -- :98
rex.bind("move/h", "pane.move", { direction = "left" })                     -- :99
rex.bind("move/j", "pane.move", { direction = "down" })                     -- :100
rex.bind("move/k", "pane.move", { direction = "up" })                       -- :101
rex.bind("move/l", "pane.move", { direction = "right" })                    -- :102
rex.bind("move/m", "client.mode.enter", { name = "leader" })                -- :103

-- scroll --------------------------------------------------------------------
rex.bind("scroll/alt+left", "then_normal", { action = "pane.focus", args = { direction = "left" } })   -- :109
rex.bind("scroll/alt+down", "then_normal", { action = "pane.focus", args = { direction = "down" } })   -- :110
rex.bind("scroll/alt+up", "then_normal", { action = "pane.focus", args = { direction = "up" } })       -- :111
rex.bind("scroll/alt+right", "then_normal", { action = "pane.focus", args = { direction = "right" } }) -- :112
rex.bind("scroll/alt+h", "then_normal", { action = "pane.focus", args = { direction = "left" } })      -- :115
rex.bind("scroll/alt+j", "then_normal", { action = "pane.focus", args = { direction = "down" } })      -- :116
rex.bind("scroll/alt+k", "then_normal", { action = "pane.focus", args = { direction = "up" } })        -- :117
rex.bind("scroll/alt+l", "then_normal", { action = "pane.focus", args = { direction = "right" } })     -- :118
rex.bind("scroll/s", "client.mode.enter", { name = "leader" })              -- :119

-- session -------------------------------------------------------------------
rex.bind("session/o", "client.mode.enter", { name = "leader" })             -- :136

-- shared_except / shared_among blocks (:165-197) ------------------------------
local function bind_in(modes, key, action, args)
  for _, mode in ipairs(modes) do
    rex.bind(mode .. "/" .. key, action, args)
  end
end
local all = { "leader", "pane", "tab", "resize", "move", "scroll", "session" }
bind_in(all, "ctrl+a", "client.mode.exit_all")                                                  -- :166
bind_in(all, "enter", "client.mode.exit_all")                                                   -- :170
bind_in(all, "esc", "client.mode.exit_all")                                                     -- :173
bind_in({ "leader", "pane", "tab", "resize", "scroll", "session" }, "m", "client.mode.enter", { name = "move" })    -- :176
bind_in({ "leader", "pane", "tab", "resize", "move", "scroll" }, "o", "client.mode.enter", { name = "session" })    -- :179
bind_in({ "leader", "pane", "resize", "move", "scroll", "session" }, "t", "client.mode.enter", { name = "tab" })    -- :182
bind_in({ "leader", "move", "scroll", "session" }, "r", "client.mode.enter", { name = "resize" })                   -- :191
bind_in({ "pane", "session", "move" }, "s", "client.mode.enter", { name = "scroll" })                               -- :197

-- Load every command file in ~/.config/rex/commands, so other dotfiles can add commands.
-- Lua can't list a folder without io.popen, so find lists the files.
-- find fails when the folder doesn't exist, which means there are no commands.
local commands_dir = os.getenv("HOME") .. "/.config/rex/commands"
local found, err = rex.exec({ "/usr/bin/find", commands_dir, "-maxdepth", "1", "-name", "*.lua" })
if found == nil then error(err, 0) end
if found.ok then
  for path in found.stdout:gmatch("[^\n]+") do
    dofile(path)
  end
end
