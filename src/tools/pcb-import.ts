import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";

export function registerPcbImportTools(server: McpServer, callKicadScript: Function) {
  // Diff two board revisions.
  server.tool(
    "diff_boards",
    "Compare two .kicad_pcb revisions: added / removed / moved / changed footprints (by reference), plus footprint/track/net counts. Read-only.",
    {
      boardA: z.string().describe("Path to the older/base .kicad_pcb"),
      boardB: z.string().describe("Path to the newer .kicad_pcb"),
    },
    async (args: any) => {
      const result = await callKicadScript("diff_boards", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  // Panelize a board into a production grid via KiKit.
  server.tool(
    "panelize_board",
    "Panelize a .kicad_pcb into a production panel (grid of rows×cols) with rails, mouse-bites or V-cuts, fiducials and tooling holes, via KiKit. Writes a new *_panel.kicad_pcb. Requires the kikit venv at ~/.kicad-mcp/kikit-venv.",
    {
      input: z.string().optional().describe("Path to the .kicad_pcb (falls back to loaded board)"),
      output: z.string().optional().describe("Output panel path (default <board>_panel.kicad_pcb)"),
      rows: z.number().optional().describe("Grid rows (default 2)"),
      cols: z.number().optional().describe("Grid columns (default 2)"),
      hspace: z.string().optional().describe("Horizontal gap between boards, e.g. '3mm'"),
      vspace: z.string().optional().describe("Vertical gap between boards, e.g. '3mm'"),
      cut: z.enum(["mousebites", "vcuts", "none"]).optional().describe("Join/cut method (default mousebites)"),
      framing: z
        .enum(["railstb", "railslr", "frame", "tightframe", "none"])
        .optional()
        .describe("Frame/rails style (default railstb)"),
      frameWidth: z.string().optional().describe("Frame/rail width, e.g. '5mm'"),
      tabWidth: z.string().optional().describe("Tab width, e.g. '3mm'"),
      fiducials: z.boolean().optional().describe("Add 3 fiducials to the frame"),
      tooling: z.boolean().optional().describe("Add 3 tooling holes to the frame"),
    },
    async (args: any) => {
      const result = await callKicadScript("panelize_board", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  // Measure a Gerber+drill folder into geometry (pads/holes/outline/pitch), in mm.
  server.tool(
    "import_gerber",
    "Measure a folder of Gerber (RS-274X) + Excellon drill files into geometry JSON — pad centers & sizes, hole positions & diameters, board outline, and measured min pad spacing — all in mm. Use to rebuild a PCB from fab outputs with CORRECT pitch instead of guessing. NOTE: Gerbers carry no component refdes/values/footprints/nets, so this is measured geometry only, NOT a netlisted editable board. Requires the gerbonara venv at ~/.kicad-mcp/gerber-venv.",
    {
      gerberDir: z
        .string()
        .describe("Absolute path to a folder containing the Gerber files + Excellon .drl"),
      timeoutSec: z.number().optional().describe("Subprocess timeout in seconds (default 120)"),
    },
    async (args: any) => {
      const result = await callKicadScript("import_gerber", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "import_pcb",
    "Import a vendor PCB file (PADS, Altium, Eagle, CADSTAR, Fabmaster, P-CAD, SolidWorks PCB, " +
      "or a binary Cadence Allegro .brd) and convert it to a KiCad .kicad_pcb file via kicad-cli's " +
      "native pcb importer. Binary Cadence Allegro .brd files must use format 'auto' (kicad-cli " +
      "auto-detects the Allegro binary format; there is no 'allegro' format literal). This only " +
      "imports PCB/layout data — it does not import schematics.",
    {
      inputFile: z.string().describe("Absolute path to the vendor PCB file to import"),
      outputFile: z
        .string()
        .optional()
        .describe("Destination .kicad_pcb path (defaults beside inputFile, same basename)"),
      format: z
        .enum(["auto", "pads", "altium", "eagle", "cadstar", "fabmaster", "pcad", "solidworks"])
        .optional()
        .describe(
          "Input format hint (default 'auto'). Use 'auto' for binary Cadence Allegro .brd files — " +
            "there is no 'allegro' literal in this enum.",
        ),
      reportFormat: z
        .enum(["none", "json", "text"])
        .optional()
        .describe("Capture a structured import report from kicad-cli (default 'none')"),
    },
    async (args: {
      inputFile: string;
      outputFile?: string;
      format?: string;
      reportFormat?: string;
    }) => {
      const result = await callKicadScript("import_pcb", args);
      return {
        content: [
          {
            type: "text" as const,
            text: JSON.stringify(result, null, 2),
          },
        ],
      };
    },
  );
}
