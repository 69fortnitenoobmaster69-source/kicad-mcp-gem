<div align="center">

<img src="gem-fork/assets/mcp-banner.png" alt="KiCad MCP — GEM fork" width="100%">

<br>

![Source](https://img.shields.io/badge/SOURCE%202-THE%20TOOL-22D3EE?style=for-the-badge&labelColor=1a1a1a)
![Added tools](https://img.shields.io/badge/ADDED%20TOOLS-23-22D3EE?style=for-the-badge&labelColor=1a1a1a)
![Diff](https://img.shields.io/badge/DIFF-%2B2032%20%2F%20%E2%88%92142-E2E8F0?style=for-the-badge&labelColor=1a1a1a)

![Fork of](https://img.shields.io/badge/fork%20of-mixelpixx%2FKiCAD--MCP--Server-8b949e?style=flat-square&labelColor=1a1a1a)
![Base](https://img.shields.io/badge/forked%20at-d35dd01-8b949e?style=flat-square&labelColor=1a1a1a)
![Files](https://img.shields.io/badge/customised%20files-13-22D3EE?style=flat-square&labelColor=1a1a1a)
![Parts DB](https://img.shields.io/badge/JLCPCB%20parts-7.15%20M-22D3EE?style=flat-square&labelColor=1a1a1a)
![License](https://img.shields.io/badge/license-MIT-2ea043?style=flat-square&labelColor=1a1a1a)

**A fork of the KiCad MCP server carrying 23 tools upstream does not have.**
<br>They were written for the GEM hardware project, and are what its verification method depends on.

</div>

---

## 🧭 Which repo am I in?

There are **two**. This is the second.

<table>
<tr>
<td width="50%" valign="top">

### 👁 &nbsp;[`GEM`](https://github.com/69fortnitenoobmaster69-source/GEM)

> **THE PRODUCT.**
> The boards, the firmware, the app, the fab files, the history.
> Amber banner.

</td>
<td width="50%" valign="top">

### 🛠 &nbsp;`kicad-mcp-gem` &nbsp;— **you are here**

> **THE TOOL.**
> This fork. The server Claude drives KiCad through.
> Cyan banner.

</td>
</tr>
</table>

> [!NOTE]
> **This README is the fork's.** Upstream's original is preserved verbatim as
> [`UPSTREAM-README.md`](UPSTREAM-README.md) — read it for the base server's own
> documentation. The deep fork notes are in [`GEM-FORK.md`](GEM-FORK.md).

---

## 🔁 The loop these tools exist to close

```mermaid
flowchart LR
    B["🏗️ build<br/><code>batch_add_components</code>"] --> R["👁 render<br/><code>get_board_2d_view</code>"]
    R --> C["📐 check<br/><code>check_route_path</code><br/><code>can_place_via</code>"]
    C --> F["🔧 fix"]
    F --> RT["🛣️ route<br/><code>autoroute</code><br/><code>chain_components</code>"]
    RT --> V["✅ validate<br/><code>run_drc</code> · <code>run_dfm</code><br/><code>get_unconnected_items</code>"]
    V -->|not clean| F
    V -->|clean| D["📦 fab out"]

    style B fill:#161b22,stroke:#22D3EE,color:#e6edf3
    style R fill:#161b22,stroke:#22D3EE,color:#e6edf3
    style C fill:#161b22,stroke:#22D3EE,color:#e6edf3
    style F fill:#1a1a1a,stroke:#8b949e,color:#e6edf3
    style RT fill:#161b22,stroke:#22D3EE,color:#e6edf3
    style V fill:#161b22,stroke:#2ea043,color:#e6edf3
    style D fill:#1a1a1a,stroke:#2ea043,color:#e6edf3
```

**Don't guess geometry — measure it.** That is the whole reason this fork exists.

---

## 🧰 The 23 added tools

<table>
<tr><td width="33%" valign="top">

**👁 See**

`get_board_3d_view`
<br><sub>3D render — collisions and fit</sub>

`highlight_net`
<br><sub>net geometry + bbox</sub>

`get_board_2d_view` → `region:[x1,y1,x2,y2]`
<br><sub>mm crop / zoom</sub>

</td><td width="33%" valign="top">

**📐 Measure — before routing**

`check_route_path`
<br><sub>would this trace collide?</sub>

`can_place_via`
<br><sub>clear of copper *and* holes?</sub>

`get_free_space`
<br>`get_trace_length`
<br>`match_lengths`

**`get_unconnected_items`**

</td><td width="33%" valign="top">

**🛣️ Route / connect**

`chain_components`
<br><sub>LED-strip DOUT→DIN in one call</sub>

`add_test_points`

`export_dsn(includeWiring:false)`
<br><sub>clean re-route</sub>

</td></tr>
<tr><td valign="top">

**✅ Validate**

`run_dfm`
<br><sub>JLCPCB fab limits</sub>

`audit_decoupling`
<br><sub>IC power pins with no nearby cap</sub>

</td><td valign="top">

**⚡ Electrical**

`calc_trace_width`
<br><sub>IPC-2221</sub>

`calc_impedance`
<br><sub>microstrip / stripline / diff</sub>

`set_stackup`

</td><td valign="top">

**🧹 Place / clean up**

`suggest_placement`
<br><sub>force-directed</sub>

`place_component_array`
<br><sub>grid or circular</sub>

`autoplace_silkscreen`
<br>`delete_zone` · `remove_layer`

</td></tr>
<tr><td valign="top">

**💰 Parts / cost**

`estimate_cost`
<br><sub>PCB + assembly + parts; needs LCSC fields</sub>

</td><td colspan="2" valign="top">

**🏭 Fab / import / review**

`import_gerber` <sub>— measure a fab folder: pads, holes, outline, pitch. Geometry only, no nets</sub>
<br>`panelize_board` <sub>— KiKit</sub> · `diff_boards` <sub>— revA vs revB</sub>

</td></tr>
</table>

> [!IMPORTANT]
> **`get_unconnected_items` is the true completeness oracle.**
> `get_ratsnest` ignores existing traces and is **not** a completeness check.

> [!CAUTION]
> **IPC-2221 is for traces, not vias.** A via is conduction-limited — the trace curve
> overstates a via's temperature rise by roughly **600×**.

---

## 📂 Repository layout

<details open>
<summary><b>🛠 &nbsp;gem-fork/ &nbsp;— what this fork adds on top of upstream</b></summary>

```
assets/                 the banner above
```

The fork's own documents live at the root: [`GEM-FORK.md`](GEM-FORK.md) (full notes),
this README, and [`UPSTREAM-README.md`](UPSTREAM-README.md) (upstream's, verbatim).
</details>

<details>
<summary><b>⚙️ &nbsp;The 13 customised files — never reset these from upstream</b></summary>

```
python/kicad_interface.py
python/commands/component.py
python/commands/design_rules.py
python/commands/freerouting.py
python/commands/routing.py
python/commands/board/__init__.py
python/commands/board/view.py

src/tools/board.ts
src/tools/component.ts
src/tools/design-rules.ts
src/tools/freerouting.ts
src/tools/pcb-import.ts
src/tools/routing.ts
```

A `git checkout` or hard reset of any of these **silently removes the added tools**,
and the loss only shows up when a tool call fails much later.
</details>

<details>
<summary><b>📦 &nbsp;Upstream's tree (unchanged)</b></summary>

```
src/            TypeScript MCP server
python/         the KiCad-side command layer
config/         server configuration
docs/           upstream's guides - architecture, Freerouting, JLCPCB, headless
resources/      images and static assets
scripts/        helper scripts
setup-*.ps1 / setup-macos.sh
```
</details>

> [!TIP]
> Only **source** is tracked. `node_modules/`, `dist/` and the vendored Python packages
> under `python/` are all rebuilt by the install below, so the fork stays small. The
> `.gitignore` lists all 72 vendored entries explicitly, resolved from each package's own
> `dist-info` metadata rather than guessed.

---

## 🚀 Install

```bash
git clone https://github.com/69fortnitenoobmaster69-source/kicad-mcp-gem mixelpixx__KiCAD-MCP-Server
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

> [!WARNING]
> **`JAVA_TOOL_OPTIONS` is not optional — Freerouting will not start without it**, and it
> needs **Java 25** (the jar is class-file v69). `check_freerouting` reporting *"ready"*
> on Java 21 is a **false positive**.

### ✅ Verify you are running the fork, not upstream

```
run get_unconnected_items on any .kicad_pcb
```

If that tool does not exist, you are on upstream.

---

## 🔄 Keeping up with upstream

```bash
git remote add upstream https://github.com/mixelpixx/KiCAD-MCP-Server
git fetch upstream
git merge upstream/main          # expect conflicts in the 13 customised files
```

Expect a conflict on `README.md` too — this one is the fork's front page, and upstream's
is kept beside it as `UPSTREAM-README.md`.

---

<div align="center">

### 🔗 Context

Used throughout **[the GEM project](https://github.com/69fortnitenoobmaster69-source/GEM)**.
<br>`docs/KICAD_AI_GUIDE.md` there maps every tool to the task it belongs to.

<br>

![Private](https://img.shields.io/badge/private-repository-8b949e?style=flat-square&labelColor=1a1a1a)
![Upstream](https://img.shields.io/badge/upstream-MIT-2ea043?style=flat-square&labelColor=1a1a1a)

</div>
