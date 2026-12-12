// Tools the web harnesses can run, by id (see tools/tools.json).
import * as probeNumbers from '../probe/ts/probe-numbers.mjs'
import * as numberReadback from '../leaves/number-readback/js/number-readback.mjs'

export const TOOLS = {
  'probe-numbers': probeNumbers,
  'number-readback': numberReadback,
}

export function toolFromUrl(defaultId = 'number-readback') {
  const id = new URLSearchParams(location.search).get('tool') || defaultId
  if (!TOOLS[id]) throw new Error(`unknown tool ${id}; known: ${Object.keys(TOOLS).join(', ')}`)
  return { id, tool: TOOLS[id] }
}
