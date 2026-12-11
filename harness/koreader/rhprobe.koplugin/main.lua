--[[
reader-harness plugin for KOReader.

Runs a reader-harness tool (default: number-readback) on each chapter of a
reflowable book (EPUB through crengine) and saves every match as a KOReader
highlight. When the tool gives a read-back label, it becomes the
highlight's note, so tapping the number shows it.

Self-test mode (used by harness/koreader/run.sh) is switched on with
environment variables:
  RH_SELFTEST=1   run once the book is open, write results, then quit
  RH_OUT=<dir>    where result.json and page.png go
  RH_ROOT=<dir>   repo root, to find the tool through tools/tools.json (default /rh)
  RH_TOOL=<id>    tool to run (default number-readback)
Without RH_SELFTEST the plugin adds "Mark numbers (reader harness)" to
the main menu for hands-on use in dev mode.
]]

local Event = require("ui/event")
local Geom = require("ui/geometry")
local UIManager = require("ui/uimanager")
local WidgetContainer = require("ui/widget/container/widgetcontainer")
local Screen = require("device").screen
local logger = require("logger")
local json = require("json")
local _ = require("gettext")

-- Find the tool. In the harness, tools/tools.json says where its Lua port
-- is. On a device, the tool's .lua file sits in this plugin's own folder,
-- named after the tool id with "-" changed to "_".
local PLUGIN_DIR = (debug.getinfo(1, "S").source:match("^@(.*/)[^/]*$")) or "./"
local RH_ROOT = os.getenv("RH_ROOT") or "/rh"
local TOOL_ID = os.getenv("RH_TOOL") or "number-readback"

local function load_tool(id)
    local f = io.open(RH_ROOT .. "/tools/tools.json", "r")
    if f then
        local ok, registry = pcall(json.decode, f:read("*a"))
        f:close()
        local spec = ok and registry.tools and registry.tools[id]
        if spec and spec.lua then
            package.path = RH_ROOT .. "/" .. spec.lua[1] .. "/?.lua;" .. package.path
            return pcall(require, spec.lua[2])
        end
    end
    package.path = PLUGIN_DIR .. "?.lua;" .. package.path
    return pcall(require, (id:gsub("-", "_")))
end

local has_tool, probe = load_tool(TOOL_ID)
if not has_tool then
    logger.err("rhprobe: tool", TOOL_ID, "not found:", probe)
    probe = nil
end

-- What a stored note says, back as label and suggestion.
local SUGGESTION_PREFIX = "In groups: "
local function note_for(it)
    if not it.label then return nil end
    if it.suggestion then return it.label .. "\n" .. SUGGESTION_PREFIX .. it.suggestion end
    return it.label
end
local function parse_note(note)
    if not note then return nil, nil end
    local label, rest = note:match("^([^\n]*)\n?(.*)$")
    local suggestion = rest and rest:match("^" .. SUGGESTION_PREFIX .. "(.*)$")
    return label, suggestion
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
        text = _("Read back numbers (reader harness)"),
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

-- The book's language from its metadata (EPUB dc:language, PDF info), or English.
function RHProbe:bookLang()
    local props = self.ui.doc_props or {}
    local lang = props.language
    if (not lang or lang == "") and self.ui.document.getProps then
        local ok, p = pcall(self.ui.document.getProps, self.ui.document)
        if ok and p then lang = p.language end
    end
    if not lang or lang == "" then lang = "en" end
    return lang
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
    local result = probe.annotate(text, unit.title, self:bookLang())
    local record = { unit = unit.title, lang = result.lang, length = result.unit.length, tool = result.tool,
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
                note = note_for(it),
            }
            local index = self.ui.annotation:addItem(item)
            self.ui:handleEvent(Event:new("AnnotationsModified", { item, nb_highlights_added = 1, index_modified = index }))
            -- record what KOReader stored, not what we meant to store
            local stored = self.ui.annotation.annotations[index] or {}
            local shown = { kind = it.kind, text = drawn }
            shown.label, shown.suggestion = parse_note(stored.note)
            record.applied[#record.applied + 1] = shown
            if shown.label and not self.first_labelled then
                self.first_labelled = { pos0 = pos0, pos1 = pos1, label = it.label, suggestion = it.suggestion }
            end
        end
    end
    return record
end

-- ------------------------------------------------------------ PDF (paging)
-- A page's text is built from its words; each word keeps its box, so a match
-- can be turned back into page boxes. A match inside a word gets the part of
-- the word box that covers its characters.
local function utf8_len(s)
    local n = 0
    for _ in s:gmatch("[%z\1-\127\194-\244][\128-\191]*") do n = n + 1 end
    return n
end

function RHProbe:pageUnit(pageno)
    local lines = self.ui.document:getPageTextBoxes(pageno) or {}
    local parts, words, pos = {}, {}, 0
    for li, line in ipairs(lines) do
        if li > 1 then parts[#parts + 1] = "\n"; pos = pos + 1 end
        for wi, w in ipairs(line) do
            if wi > 1 then parts[#parts + 1] = " "; pos = pos + 1 end
            local word = w.word or ""
            local n = utf8_len(word)
            words[#words + 1] = { start = pos, ["end"] = pos + n, box = w, word = word }
            parts[#parts + 1] = word
            pos = pos + n
        end
    end
    return table.concat(parts), words
end

function RHProbe:markPage(pageno)
    local text, words = self:pageUnit(pageno)
    local unit_id = "p" .. pageno
    local result = probe.annotate(text, unit_id, self:bookLang())
    local record = { unit = unit_id, lang = result.lang, length = result.unit.length, tool = result.tool,
                     items = {}, applied = {}, errors = {} }
    for _, it in ipairs(result.items) do
        record.items[#record.items + 1] = { start = it.start, ["end"] = it["end"], kind = it.kind, text = it.text }
        local pboxes, drawn = {}, {}
        for _, w in ipairs(words) do
            local a, b = math.max(it.start, w.start), math.min(it["end"], w["end"])
            if a < b then
                local n = w["end"] - w.start
                local bx = w.box
                local x0 = bx.x0 + (bx.x1 - bx.x0) * (a - w.start) / n
                local x1 = bx.x0 + (bx.x1 - bx.x0) * (b - w.start) / n
                pboxes[#pboxes + 1] = { x = x0, y = bx.y0, w = x1 - x0, h = bx.y1 - bx.y0 }
                -- the characters of this word that the box covers
                local chars, k = {}, 0
                for ch in w.word:gmatch("[%z\1-\127\194-\244][\128-\191]*") do
                    if k >= a - w.start and k < b - w.start then chars[#chars + 1] = ch end
                    k = k + 1
                end
                drawn[#drawn + 1] = table.concat(chars)
            end
        end
        local drawn_text = table.concat(drawn, " ")
        if drawn_text ~= it.text then
            record.errors[#record.errors + 1] = string.format('offset mismatch: wanted "%s", boxes cover "%s"', it.text, drawn_text)
        end
        if #pboxes > 0 then
            local first, last = pboxes[1], pboxes[#pboxes]
            local item = {
                page = pageno,
                pos0 = { page = pageno, x = first.x, y = first.y + first.h / 2 },
                pos1 = { page = pageno, x = last.x + last.w, y = last.y + last.h / 2 },
                pboxes = pboxes, text = it.text,
                drawer = "lighten", color = "yellow", note = note_for(it),
            }
            local index = self.ui.annotation:addItem(item)
            self.ui:handleEvent(Event:new("AnnotationsModified", { item, nb_highlights_added = 1, index_modified = index }))
            local stored = self.ui.annotation.annotations[index] or {}
            local shown = { kind = it.kind, text = stored.text or "" }
            shown.label, shown.suggestion = parse_note(stored.note)
            record.applied[#record.applied + 1] = shown
            if shown.label and not self.first_labelled then
                self.first_labelled = { page = pageno, box = first, label = it.label, suggestion = it.suggestion }
            end
        else
            record.errors[#record.errors + 1] = "no word box for item " .. it.text
        end
    end
    return record
end

function RHProbe:markAll()
    local out = { reader = "koreader", tool = TOOL_ID, units = {}, errors = {}, done = false }
    self.first_labelled = nil
    if not self.ui.rolling then
        for pageno = 1, self.ui.document:getPageCount() do
            local ok, rec = pcall(self.markPage, self, pageno)
            if ok then out.units[rec.unit] = rec
            else out.errors[#out.errors + 1] = tostring(rec) end
        end
        UIManager:setDirty(self.view.dialog, "full")
        out.done = true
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
        if self.ui.rolling then
            local first = self:units()[1]
            if first then self.ui:handleEvent(Event:new("GotoXPointer", first.xp, first.xp)) end
        else
            -- one page per screen: in continuous scroll a tap can land on
            -- the same page coordinates of two pages at once
            self.ui:handleEvent(Event:new("SetScrollMode", false))
            self.ui:handleEvent(Event:new("GotoPage", 1))
        end
        UIManager:scheduleIn(1, function()
            -- close first-run messages and toasts so screenshots are stable
            for i = #UIManager._window_stack, 1, -1 do
                local w = UIManager._window_stack[i].widget
                if w ~= self.ui and w ~= self.ui.dialog then UIManager:close(w) end
            end
            UIManager:forceRePaint()
            Screen:shot(outdir .. "/page.png")
            local mark = self.first_labelled
            if not mark then
                self:finishSelfTest(outdir, out)
                return
            end
            -- tap the number the way a reader would
            local b
            if self.ui.rolling then
                local boxes = self.ui.document:getScreenBoxesFromPositions(mark.pos0, mark.pos1, true) or {}
                b = boxes[1]
            else
                b = self.view:pageToScreenTransform(mark.page, Geom:new(mark.box))
            end
            if not b then
                out.errors[#out.errors + 1] = "no screen box for the first labelled number"
                self:finishSelfTest(outdir, out)
                return
            end
            local tap = { ges = "tap", pos = Geom:new{ x = b.x + math.floor(b.w / 2), y = b.y + math.floor(b.h / 2), w = 0, h = 0 } }
            self.ui.highlight:onTap(nil, tap)
            UIManager:scheduleIn(1, function()
                local shown
                for i = #UIManager._window_stack, 1, -1 do
                    local w = UIManager._window_stack[i].widget
                    if w.text and w.title then shown = w.text break end
                end
                UIManager:forceRePaint()
                Screen:shot(outdir .. "/card.png")
                out.card = { expected = { label = mark.label, suggestion = mark.suggestion },
                             shown = shown, visible = shown ~= nil, background = "native" }
                self:finishSelfTest(outdir, out)
            end)
        end)
    end)
end

function RHProbe:finishSelfTest(outdir, out)
    write_file(outdir .. "/result.json", json.encode(out))
    logger.info("rhprobe: self-test finished")
    UIManager:quit(0)
end

return RHProbe
