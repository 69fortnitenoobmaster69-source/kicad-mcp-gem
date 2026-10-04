# GEM fork of mixelpixx/KiCAD-MCP-Server

A fork carrying **23 extra tools** that upstream does not have. They were written
for the GEM hardware project (wearable LED eye panels, controller, battery board)
and are what that project's verification method depends on.

**Upstream:** <https://github.com/mixelpixx/KiCAD-MCP-Server>
**Forked at:** `d35dd01342c2ee6adbcd4522c60e0a8ac339f35f` (2026-08-09)
**Diff:** 13 files, +2032 / −142

---

## The added tools

**See** — `get_board_3d_view` (3D render, catches collisions and fit) ·
`highlight_net` (net geometry + bbox, feed the bbox to a region render) ·
`get_board_2d_view` gains a `region:[x1,y1,x2,y2]` mm crop

**Measure / routing pre-flight** — `check_route_path` (would this trace collide?) ·
`can_place_via` (clear of copper *and* holes?) · `get_free_space` ·
**`get_unconnected_items`** · `get_trace_length` · `match_lengths`

> **`get_unconnected_items` is the true completeness oracle.**
> `get_ratsnest` ignores existing traces and is **not** a completeness check.

**Route / connect** — `chain_components` (LED-strip DOUT→DIN in one call) ·
`add_test_points` · `export_dsn(includeWiring:false)` for a clean re-route

**Validate** — `run_dfm` (JLCPCB fab limits) · `audit_decoupling` (IC power pins
with no nearby cap)

**Electrical** — `calc_trace_width` (IPC-2221) · `calc_impedance`
(microstrip/stripline/diff) · `set_stackup`

> Always use these. Do not estimate trace width or impedance by hand.
> **Note:** IPC-2221 is for traces. A via is conduction-limited — the trace curve
> overstates a via's temperature rise by roughly 600×.

**Place / clean up** — `suggest_placement` (force-directed) ·
`place_component_array` (grid or circular) · `autoplace_silkscreen` ·
`delete_zone` · `remove_layer`

**Parts / cost** — `estimate_cost` (PCB + assembly + parts; needs LCSC fields)

**Fab / import / review** — `import_gerber` (measure a fab folder: pads, holes,
outline, pitch — geometry only, no nets) · `panelize_board` (KiKit) ·
`diff_boards` (revA vs revB)

---

## Install

```bash
git clone <this repo> mixelpixx__KiCAD-MCP-Server
cd mixelpixx__KiCAD-MCP-Server

npm install
npm run build                 # produces dist/index.js - the MCP config points here

# Python deps are VENDORED into python/ (pip --target), NOT system-wide.
# The server imports from its own folder; a normal install leaves it unable to import.
python -m pip install --target python -r python/requirements.txt
python -m pip install --target python pymupdf pynng kicad-python kicad-skip \
        jsonschema pydantic requests python-dotenv protobuf sexpdata typing-extensions
```

Claude Desktop — `%APPDATA%\Claude\claude_desktop_config.json`:

```json
"kicad-mixelpixx": {
  "command": "C:\\Program Files\\nodejs\\node.exe",
  "args": ["<PATH>\\mixelpixx__KiCAD-MCP-Server\\dist\\index.js"],
  "env": {
    "KICAD_PYTHON": "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe",
    "JAVA_TOOL_OPTIONS": "-Djdk.net.unixdomain.tmpdir=C:\\Temp"
  }
}
```

`JAVA_TOOL_OPTIONS` is not optional — **Freerouting will not start without it**,
and it needs **Java 25** (the jar is class-file v69). `check_freerouting`
reporting "ready" on Java 21 is a **false positive**.

### Verify the fork, not upstream

```
run get_unconnected_items on any .kicad_pcb
```

If that tool does not exist, you are running upstream.

---

## What is not committed

- `node_modules/` — `npm install`
- `dist/` — `npm run build`
- the vendored Python packages under `python/` — the pip commands above

Only **source** is tracked, so the fork stays small and rebuildable. The
`.gitignore` lists all 72 vendored entries explicitly, resolved from each
package's own `dist-info` metadata rather than guessed.

---

## Keeping up with upstream

```bash
git remote add upstream https://github.com/mixelpixx/KiCAD-MCP-Server
git fetch upstream
git merge upstream/main          # expect conflicts in the 13 customised files
```

The customisation lives in:

```
python/kicad_interface.py
python/commands/{component,design_rules,freerouting,routing}.py
python/commands/board/{__init__,view}.py
src/tools/{board,component,design-rules,freerouting,pcb-import,routing}.ts
```

**Never `git checkout` or hard-reset those files from upstream** — that silently
removes all 23 tools, and the loss only shows up when a tool call fails much
later.

---

## Context

Used throughout the GEM project: <https://github.com/69fortnitenoobmaster69-source/GEM>
`docs/KICAD_AI_GUIDE.md` there maps every tool to the task it belongs to.
