-- Usage: lua lua_case.lua <module dir> <module name> [lang]  (text on stdin)
-- Prints one line per item: start, end, text, kind, label, suggestion
-- (tab separated; missing fields are empty), then: length<TAB>N
local dir, name, lang = arg[1], arg[2], arg[3] or "en"
package.path = dir .. "/?.lua;" .. package.path
local tool = require(name)
local text = io.read("*a") or ""
local r = tool.annotate(text, "unit", lang)
for _, it in ipairs(r.items) do
    io.write(it.start, "\t", it["end"], "\t", it.text, "\t", it.kind or "", "\t",
             it.label or "", "\t", it.suggestion or "", "\n")
end
io.write("length\t", r.unit.length, "\n")
