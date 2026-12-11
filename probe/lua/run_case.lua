-- Reads one text unit from stdin, prints one line per item:
-- start<TAB>end<TAB>text, then a final line: length<TAB>N
-- Used by tools/conformance.py.
package.path = arg[0]:match("(.*/)") .. "?.lua;" .. package.path
local probe = require("probe_numbers")
local text = io.read("*a") or ""
local r = probe.annotate(text, "unit")
for _, it in ipairs(r.items) do
    io.write(it.start, "\t", it["end"], "\t", it.text, "\n")
end
io.write("length\t", r.unit.length, "\n")
