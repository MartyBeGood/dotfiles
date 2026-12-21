-- Load every command file in ~/.config/rex/commands, so other dotfiles can add commands.
-- Lua can't list a folder without io.popen, so find lists the files.
-- find fails when the folder doesn't exist, which means there are no commands.
local commands_dir = os.getenv("HOME") .. "/.config/rex/commands"
local found, err = rex.exec({ "/usr/bin/find", commands_dir, "-maxdepth", "1", "-name", "*.lua" })
if found == nil then
	error(err, 0)
end
if found.ok then
	for path in found.stdout:gmatch("[^\n]+") do
		dofile(path)
	end
end
