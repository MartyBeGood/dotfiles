-- Usage: rex do -s SESSION rex-turn.lua block=BLOCK [message=TEXT] [timeout=SECONDS]
-- Types MESSAGE into the agent in BLOCK, if given, and returns the OSC 7501 status record that ends its turn: done, blocked, or error. Returns state timeout if the turn is still running after TIMEOUT.
local terminal = "com.superlogical.terminal"
local block = rex.args.block
local ended = { done = true, blocked = true, error = true }

local function call(method, args)
  args.block_id = block
  local result, err = rex.block.call(terminal, method, args)
  if result == nil then error(err, 0) end
  return result
end

-- Records come back sorted by id, not by time, and the agent reports on the root record (no id), which each report replaces.
local current
for _, record in ipairs(call("program_status", {}).records) do
  if record.id == nil then current = record end
end
if rex.args.message then
  -- Typing into a running turn or a permission dialog could answer the dialog, so only send after a finished turn.
  if not (current and current.state == "done") then
    error("not sending: agent state is " .. tostring(current and current.state), 0)
  end
  call("write", { data = rex.args.message })
  call("write", { data = "\r" })
else
  -- Waiting on a turn that is already running, which may have ended already.
  if current and ended[current.state] then return current end
end

local ev = rex.wait("terminal.program_status_changed", function(ev, ctx)
  return ctx.block_id == block and ev.record.id == nil and ended[ev.record.state]
end, tonumber(rex.args.timeout or 3600))
if ev == nil then return { state = "timeout" } end
return ev.record
