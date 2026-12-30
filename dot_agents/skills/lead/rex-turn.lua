-- Usage: rex do -s SESSION rex-turn.lua block=BLOCK [message=TEXT] [timeout=SECONDS] [app=codex]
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

-- The agent reports on the root record (no id), which each report replaces.
local function root_status()
  for _, record in ipairs(call("program_status", {}).records) do
    if record.id == nil then return record end
  end
end

local function finished(previous)
  if rex.args.app == "codex" and not call("process", {}).child then
    return { state = "error", reason = "worker exited" }
  end

  local record = root_status()
  if record and ended[record.state] and
    (not rex.args.app or record.app == rex.args.app) and
    (not previous or record.updated_at ~= previous.updated_at) then
    return record
  end
end

local previous
if rex.args.message then
  -- Typing into a running turn or a permission dialog could answer the dialog.
  previous = finished()
  if not (previous and previous.state == "done") then
    error("not sending: worker has not finished its turn", 0)
  end

  local message = rex.args.message
  if rex.args.app == "codex" then
    -- Codex's paste detection can swallow Enter after a burst of plain text.
    call("write", { data = "\27[200~" .. message .. "\27[201~\r" })
  else
    call("write", { data = message })
    call("write", { data = "\r" })
  end
end

local current = finished(previous)
if current then return current end

local function wait_for_end(timeout)
  local ev = rex.wait("terminal.program_status_changed", function(ev, ctx)
    local record = ev.record
    return ctx.block_id == block and record and record.id == nil and ended[record.state] and
      (not rex.args.app or record.app == rex.args.app) and
      (not previous or record.updated_at ~= previous.updated_at)
  end, timeout)
  return ev and ev.record or finished(previous)
end

local timeout = tonumber(rex.args.timeout or 3600)
if rex.args.app ~= "codex" then
  return wait_for_end(timeout) or { state = "timeout" }
end

-- Check for process exit and startup stalls between status waits.
local status
while timeout > 0 do
  local interval = math.min(timeout, 15)
  local result = wait_for_end(interval)
  if result then return result end
  status = root_status()
  if not (status and status.state == "working") then break end
  timeout = timeout - interval
end
return { state = "timeout", current = status and status.state }
