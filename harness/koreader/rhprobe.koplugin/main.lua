--[[
reader-harness probe plugin for KOReader.

Runs the Lua port of probe-numbers on each chapter of a reflowable book
(EPUB through crengine) and saves every match as a KOReader highlight.

Self-test mode (used by harness/koreader/run.sh) is switched on with
environment variables:
  RH_SELFTEST=1   run once the book is open, write results, then quit
  RH_OUT=<dir>    where result.json and page.png go
  RH_ROOT=<dir>   repo root, to find probe/lua (default /rh)
Without RH_SELFTEST the plugin adds "Mark numbers (reader harness)" to
the main menu for hands-on use in dev mode.
]]

local Event = require("ui/event")
local UIManager = require("ui/uimanager")
local WidgetContainer = require("ui/widget/container/widgetcontainer")
local Screen = require("device").screen
local logger = require("logger")
local json = require("json")
local _ = require("gettext")

-- Find probe_numbers.lua: first in this plugin's own folder (a copy made
-- when packaging for a device), then in the harness repo (RH_ROOT).
local PLUGIN_DIR = (debug.getinfo(1, "S").source:match("^@(.*/)[^/]*$")) or "./"
local RH_ROOT = os.getenv("RH_ROOT") or "/rh"
package.path = PLUGIN_DIR .. "?.lua;" .. RH_ROOT .. "/probe/lua/?.lua;" .. package.path
local has_probe, probe = pcall(require, "probe_numbers")
if not has_probe then
    logger.err("rhprobe: probe_numbers.lua not found next to the plugin or under RH_ROOT")
    probe = nil
end

local RHProbe = WidgetContainer:extend{
    name = "rhprobe",
    is_doc_only = true,
}

function RHProbe:init()
    if not probe then return end -- nothing to offer without the tool
    self.ui.menu:registerToMainMenu(self)
end

function RHProbe:addToMainMenu(menu_items)
    menu_items.rhprobe = {
        text = _("Mark numbers (reader harness)"),
        sorting_hint = "tools",
        callback = function() self:markAll() end,
    }
end

-- Path of the text node an xpointer points into, without the offset.
local function node_of(xp)
    return (xp or ""):gsub("%.%d+$", "")
end

-- Walk visible characters from xp_start up to (not including) xp_stop.
-- Returns the unit text (UTF-8) and, for each code point, the xpointer
-- where it starts. A newline is added when the walk moves to a new node
-- that is a different block, so words in separate paragraphs stay apart.
function RHProbe:walkUnit(xp_start, xp_stop)
    local doc = self.ui.document
    local parts, xps = {}, {}
    local xp = xp_start
    local guard = 0
    while xp and guard < 200000 do
        guard = guard + 1
        if xp_stop and doc:compareXPointers(xp, xp_stop) <= 0 then break end
        local nxt = doc:getNextVisibleChar(xp)
        local seg
        if nxt and not (xp_stop and doc:compareXPointers(nxt, xp_stop) < 0) then
            seg = doc:getTextFromXPointers(xp, nxt) or ""
        else
            seg = doc:getTextFromXPointer(xp) or ""
            seg = seg:sub(1, 4) -- one character at most; trimmed below
            seg = seg:match("^[%z\1-\127\194-\244][\128-\191]*") or ""
        end
        if nxt and node_of(nxt) ~= node_of(xp) and not seg:find("[%s]$") then
            -- crossing into another text node: keep paragraphs apart
            local p_cur = node_of(xp):gsub("/text%(%)$", "")
            local p_nxt = node_of(nxt):gsub("/text%(%)$", "")
            if p_cur ~= p_nxt then seg = seg .. "\n" end
        end
        -- record one xpointer per code point of this segment
        for _ in seg:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
            xps[#xps + 1] = xp
        end
        parts[#parts + 1] = seg
        if not nxt or nxt == xp then break end
        xp = nxt
    end
    xps[#xps + 1] = xp -- end position
    return table.concat(parts), xps
end

-- Units are the TOC entries in order; each runs to the next entry.
function RHProbe:units()
    local toc = self.ui.document:getToc() or {}
    local list = {}
    for i, entry in ipairs(toc) do
        if entry.xpointer then
            list[#list + 1] = { title = entry.title, xp = entry.xpointer,
                                stop = toc[i + 1] and toc[i + 1].xpointer or nil }
        end
    end
    return list
end

function RHProbe:markUnit(unit)
    local doc = self.ui.document
    local text, xps = self:walkUnit(unit.xp, unit.stop)
    local result = probe.annotate(text, unit.title)
    local record = { unit = unit.title, length = result.unit.length, tool = result.tool,
                     items = {}, applied = {}, errors = {} }
    for _, it in ipairs(result.items) do
        record.items[#record.items + 1] = { start = it.start, ["end"] = it["end"], kind = it.kind, text = it.text }
        local pos0, pos1 = xps[it.start + 1], xps[it["end"] + 1]
        if not (pos0 and pos1) then
            record.errors[#record.errors + 1] = "no xpointer for item " .. it.text
        else
            local drawn = doc:getTextFromXPointers(pos0, pos1) or ""
            drawn = drawn:gsub("%s+$", "")
            if drawn ~= it.text then
                record.errors[#record.errors + 1] = string.format('offset mismatch: wanted "%s", range covers "%s"', it.text, drawn)
            end
            local item = {
                page = pos0, pos0 = pos0, pos1 = pos1, text = it.text,
                drawer = "lighten", color = "yellow", chapter = unit.title,
                note = "reader-harness:" .. it.kind,
            }
            local index = self.ui.annotation:addItem(item)
            self.ui:handleEvent(Event:new("AnnotationsModified", { item, nb_highlights_added = 1, index_modified = index }))
            record.applied[#record.applied + 1] = { kind = it.kind, text = drawn }
        end
    end
    return record
end

function RHProbe:markAll()
    local out = { reader = "koreader", units = {}, errors = {}, done = false }
    if not self.ui.rolling then
        out.errors[#out.errors + 1] = "only reflowable (crengine) documents are handled in this version"
        return out
    end
    for _, unit in ipairs(self:units()) do
        local ok, rec = pcall(self.markUnit, self, unit)
        if ok then out.units[rec.unit] = rec
        else out.errors[#out.errors + 1] = tostring(rec) end
    end
    UIManager:setDirty(self.view.dialog, "full")
    out.done = true
    return out
end

local function write_file(path, data)
    local f, err = io.open(path, "w")
    if not f then logger.err("rhprobe: cannot write", path, err) return end
    f:write(data)
    f:close()
end

function RHProbe:onReaderReady()
    if os.getenv("RH_SELFTEST") ~= "1" or not probe then return end
    local outdir = os.getenv("RH_OUT") or "/out/koreader"
    UIManager:scheduleIn(1, function()
        local ok, out = pcall(self.markAll, self)
        if not ok then out = { reader = "koreader", units = {}, errors = { tostring(out) }, done = false } end
        -- show the first chapter for the screenshot
        local first = self:units()[1]
        if first then self.ui:handleEvent(Event:new("GotoXPointer", first.xp, first.xp)) end
        UIManager:scheduleIn(1, function()
            -- close first-run messages and toasts so screenshots are stable
            for i = #UIManager._window_stack, 1, -1 do
                local w = UIManager._window_stack[i].widget
                if w ~= self.ui and w ~= self.ui.dialog then UIManager:close(w) end
            end
            UIManager:forceRePaint()
            Screen:shot(outdir .. "/page.png")
            write_file(outdir .. "/result.json", json.encode(out))
            logger.info("rhprobe: self-test finished")
            UIManager:quit(0)
        end)
    end)
end

return RHProbe
