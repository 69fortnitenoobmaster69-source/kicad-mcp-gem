/**
 * Design rules tools for KiCAD MCP server
 *
 * These tools handle design rule checking and configuration
 */

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { logger } from "../logger.js";
import { formatKicadResult } from "./tool-response.js";

// Command function type for KiCAD script calls
type CommandFunction = (command: string, params: Record<string, unknown>) => Promise<any>;

/**
 * Register design rule tools with the MCP server
 *
 * @param server MCP server instance
 * @param callKicadScript Function to call KiCAD script commands
 */
export function registerDesignRuleTools(server: McpServer, callKicadScript: CommandFunction): void {
  logger.info("Registering design rule tools");

  server.tool(
    "set_stackup",
    "Read (and optionally set) board stackup basics: total thickness + copper layer count, and report the effective outer-layer dielectric height for microstrip impedance. NOTE: detailed per-dielectric stackup isn't exposed to Python (edit in GUI).",
    {
      boardThicknessMm: z.number().optional().describe("Set total board thickness mm (e.g. 1.6)"),
      copperLayerCount: z.number().optional().describe("Set copper layer count (2, 4, ...)"),
      copperOz: z.number().optional().describe("Copper weight oz for the dielectric-height estimate (default 1.0)"),
    },
    async (args: any) => {
      const result = await callKicadScript("set_stackup", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "audit_decoupling",
    "Heuristic power-integrity lint: for each IC power net, is there a decoupling cap (cap-to-GND on that net) within maxDistanceMm of an IC pad? Flags undecoupled power nets. Heuristic (net-name + geometry) — verify against the schematic.",
    {
      maxDistanceMm: z.number().optional().describe("Max cap-to-pin distance to count as decoupled (default 5)"),
      minIcPins: z.number().optional().describe("Min pad count to treat a footprint as an IC (default 4)"),
    },
    async (args: any) => {
      const result = await callKicadScript("audit_decoupling", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "run_dfm",
    "Design-for-manufacturing check against FAB limits (defaults = JLCPCB economy 2-layer). Complements run_drc (your board's own rules) by checking hard fab limits: min trace, min drill, min via, annular ring, hole-to-hole, copper-to-edge. Returns violations grouped by rule.",
    {
      minTraceMm: z.number().optional().describe("Min trace width mm (default 0.127)"),
      minDrillMm: z.number().optional().describe("Min drill mm (default 0.2)"),
      minViaDiaMm: z.number().optional().describe("Min via pad diameter mm (default 0.5)"),
      minAnnularMm: z.number().optional().describe("Min annular ring mm (default 0.15)"),
      minHoleToHoleMm: z.number().optional().describe("Min hole-to-hole mm (default 0.254)"),
      minEdgeClearanceMm: z.number().optional().describe("Min copper-to-edge mm (default 0.3)"),
    },
    async (args: any) => {
      const result = await callKicadScript("run_dfm", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "estimate_cost",
    "Rough manufacturing cost: PCB fab + SMT assembly + parts. Parts priced from the local JLCPCB DB at the requested qty tier (Basic parts = no per-part setup fee, Extended = fee). A planning estimate, NOT a quote. All rates overridable.",
    {
      quantity: z.number().optional().describe("Board quantity (default 5)"),
      pcbBaseUsd: z.number().optional().describe("Base PCB fab cost for ~5 small boards (default 2)"),
      assemblySetupUsd: z.number().optional().describe("One-time assembly setup (default 8)"),
      extendedPartFeeUsd: z.number().optional().describe("Fee per unique Extended part (default 3)"),
      perJointUsd: z.number().optional().describe("Cost per solder joint (default 0.0017)"),
    },
    async (args: any) => {
      const result = await callKicadScript("estimate_cost", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "calc_trace_width",
    "IPC-2221 minimum trace width for a target current (board-independent). Returns width in mm & mils. Approximate — derate for long runs/vias/ambient.",
    {
      current: z.number().describe("Target current in amps"),
      tempRise: z.number().optional().describe("Allowed temperature rise °C (default 10)"),
      copperOz: z.number().optional().describe("Copper weight in oz (default 1.0)"),
      layer: z.enum(["external", "internal"]).optional().describe("Copper layer (default external)"),
    },
    async (args: any) => {
      const result = await callKicadScript("calc_trace_width", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "calc_impedance",
    "Approximate controlled-impedance: single-ended microstrip or stripline, plus differential if edge-to-edge spacing given. FR4 er≈4.3. Closed-form approximation — use a field solver for tight tolerances.",
    {
      type: z.enum(["microstrip", "stripline"]).optional().describe("Geometry (default microstrip)"),
      traceWidth: z.number().describe("Trace width in mm"),
      dielectricHeight: z.number().describe("Dielectric height to reference plane in mm"),
      traceThickness: z.number().optional().describe("Copper thickness mm (default 0.035 = 1oz)"),
      er: z.number().optional().describe("Dielectric constant (default 4.3 FR4)"),
      spacing: z.number().optional().describe("Diff-pair edge-to-edge spacing mm (returns Zdiff)"),
    },
    async (args: any) => {
      const result = await callKicadScript("calc_impedance", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "get_free_space",
    "Keepout-aware free-space map: over a region [x1,y1,x2,y2] mm, returns grid points where a pad/via of probeDiameter fits clear of other-net copper AND holes on the given layer. Use to place power-injection pads without probing.",
    {
      region: z.array(z.number()).describe("[x1,y1,x2,y2] in mm (board coords)"),
      layer: z.string().optional().describe("Copper layer (default F.Cu)"),
      gridMm: z
        .number()
        .optional()
        .describe("Grid step in mm (default 1.0; finer = slower, capped at 4000 points)"),
      probeDiameter: z
        .number()
        .optional()
        .describe("Diameter of the pad/via you want to place, mm (default 0.6)"),
      net: z.string().optional().describe("If set, same-net copper is allowed (holes still block)"),
      clearance: z.number().optional().describe("Required clearance mm (default: board minimum)"),
    },
    async (args: any) => {
      const result = await callKicadScript("get_free_space", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  // ------------------------------------------------------
  // Routing pre-flight + completeness oracles (AI routing aids)
  // ------------------------------------------------------
  server.tool(
    "check_route_path",
    "Pre-flight a proposed trace WITHOUT drawing it: does a segment of the given width on the given layer collide with existing copper of OTHER nets? Returns collides + offenders + nearest gap. Run this before route_trace to avoid fine-pitch shorts.",
    {
      start: z
        .object({ x: z.number(), y: z.number(), unit: z.enum(["mm", "mil", "inch"]).optional() })
        .describe("Segment start point"),
      end: z
        .object({ x: z.number(), y: z.number(), unit: z.enum(["mm", "mil", "inch"]).optional() })
        .describe("Segment end point"),
      layer: z.string().optional().describe("Copper layer, e.g. F.Cu / B.Cu (default F.Cu)"),
      width: z.number().optional().describe("Proposed trace width in mm (default 0.25)"),
      net: z
        .string()
        .optional()
        .describe("Net of the proposed trace; items on this net are ignored (same-net is fine)"),
      clearance: z
        .number()
        .optional()
        .describe("Required clearance in mm (default: board minimum clearance)"),
    },
    async (args: any) => {
      const result = await callKicadScript("check_route_path", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "can_place_via",
    "Pre-flight a via at (x,y) WITHOUT placing it: is it clear of other-net copper on every layer AND of any hole (PTH/NPTH pads, mounting pegs)? Returns canPlace + blockers + nearest gap.",
    {
      x: z.number().describe("Via center X"),
      y: z.number().describe("Via center Y"),
      unit: z.enum(["mm", "mil", "inch"]).optional().describe("Coordinate unit (default mm)"),
      diameter: z.number().optional().describe("Via diameter in mm (default 0.6)"),
      drill: z.number().optional().describe("Via drill in mm (optional)"),
      net: z
        .string()
        .optional()
        .describe("Via net; same-net copper is allowed, but holes still block"),
      clearance: z
        .number()
        .optional()
        .describe("Required clearance in mm (default: board minimum clearance)"),
    },
    async (args: any) => {
      const result = await callKicadScript("can_place_via", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  server.tool(
    "get_unconnected_items",
    "Routing-completeness oracle: how many connections remain unrouted, accounting for existing tracks AND filled zones (unlike get_ratsnest, which ignores traces). Returns unconnectedCount, fullyRouted, and per-pad items (from kicad-cli DRC unless detail=false).",
    {
      detail: z
        .boolean()
        .optional()
        .describe("Include per-pad item list via kicad-cli DRC (default true; false = fast count only)"),
      timeoutSec: z.number().optional().describe("kicad-cli DRC timeout in seconds (default 300)"),
    },
    async (args: any) => {
      const result = await callKicadScript("get_unconnected_items", args);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    },
  );

  // ------------------------------------------------------
  // Set Design Rules Tool
  // ------------------------------------------------------
  server.tool(
    "set_design_rules",
    "Configure PCB design rules: clearance, track width, via dimensions and courtyard requirements.",
    {
      clearance: z.number().optional().describe("Minimum clearance between copper items (mm)"),
      trackWidth: z.number().optional().describe("Default track width (mm)"),
      viaDiameter: z.number().optional().describe("Default via diameter (mm)"),
      viaDrill: z.number().optional().describe("Default via drill size (mm)"),
      microViaDiameter: z.number().optional().describe("Default micro via diameter (mm)"),
      microViaDrill: z.number().optional().describe("Default micro via drill size (mm)"),
      minTrackWidth: z.number().optional().describe("Minimum track width (mm)"),
      minViaDiameter: z.number().optional().describe("Minimum via diameter (mm)"),
      minViaDrill: z.number().optional().describe("Minimum via drill size (mm)"),
      minMicroViaDiameter: z.number().optional().describe("Minimum micro via diameter (mm)"),
      minMicroViaDrill: z.number().optional().describe("Minimum micro via drill size (mm)"),
      minHoleDiameter: z.number().optional().describe("Minimum hole diameter (mm)"),
      requireCourtyard: z
        .boolean()
        .optional()
        .describe("Whether to require courtyards for all footprints"),
      courtyardClearance: z
        .number()
        .optional()
        .describe("Minimum clearance between courtyards (mm)"),
    },
    async (params) => {
      logger.debug("Setting design rules");
      const result = await callKicadScript("set_design_rules", params);

      return formatKicadResult(result);
    },
  );

  // ------------------------------------------------------
  // Get Design Rules Tool
  // ------------------------------------------------------
  server.tool(
    "get_design_rules",
    "Return the current PCB design rules (clearance, track width, via sizes, courtyard settings).",
    {},
    async () => {
      logger.debug("Getting design rules");
      const result = await callKicadScript("get_design_rules", {});

      return formatKicadResult(result);
    },
  );

  // ------------------------------------------------------
  // Run DRC Tool
  // ------------------------------------------------------
  server.tool(
    "run_drc",
    "Run the KiCAD Design Rule Check (DRC) on the current PCB and return violations. Optionally save the report to a file.",
    {
      reportPath: z.string().optional().describe("Optional path to save the DRC report"),
    },
    async ({ reportPath }) => {
      logger.debug("Running DRC check");
      const result = await callKicadScript("run_drc", { reportPath });

      return formatKicadResult(result);
    },
  );

  // ------------------------------------------------------
  // Assign Net to Class Tool
  // ------------------------------------------------------
  server.tool(
    "assign_net_to_class",
    "Assign a net to an existing net class to apply its specific design rules.",
    {
      net: z.string().describe("Name of the net"),
      netClass: z.string().describe("Name of the net class"),
    },
    async ({ net, netClass }) => {
      logger.debug(`Assigning net ${net} to class ${netClass}`);
      const result = await callKicadScript("assign_net_to_class", {
        net,
        netClass,
      });

      return formatKicadResult(result);
    },
  );

  // ------------------------------------------------------
  // Set Layer Constraints Tool
  // ------------------------------------------------------
  server.tool(
    "set_layer_constraints",
    "Set per-layer design rule constraints (minimum track width, clearance and via dimensions).",
    {
      layer: z.string().describe("Layer name (e.g., 'F.Cu')"),
      minTrackWidth: z.number().optional().describe("Minimum track width for this layer (mm)"),
      minClearance: z.number().optional().describe("Minimum clearance for this layer (mm)"),
      minViaDiameter: z.number().optional().describe("Minimum via diameter for this layer (mm)"),
      minViaDrill: z.number().optional().describe("Minimum via drill size for this layer (mm)"),
    },
    async ({ layer, minTrackWidth, minClearance, minViaDiameter, minViaDrill }) => {
      logger.debug(`Setting constraints for layer: ${layer}`);
      const result = await callKicadScript("set_layer_constraints", {
        layer,
        minTrackWidth,
        minClearance,
        minViaDiameter,
        minViaDrill,
      });

      return formatKicadResult(result);
    },
  );

  // ------------------------------------------------------
  // Check Clearance Tool
  // ------------------------------------------------------
  server.tool(
    "check_clearance",
    "Check the actual clearance between two PCB items (track, via, pad, zone or component) and report whether it meets the design rules.",
    {
      item1: z
        .object({
          type: z
            .enum(["track", "via", "pad", "zone", "component"])
            .describe("Type of the first item"),
          id: z.string().optional().describe("ID of the first item (if applicable)"),
          reference: z.string().optional().describe("Reference designator (for component)"),
          position: z
            .object({
              x: z.number().optional(),
              y: z.number().optional(),
              unit: z.enum(["mm", "mil", "inch"]).optional(),
            })
            .optional()
            .describe("Position to check (if ID not provided)"),
        })
        .describe("First item to check"),
      item2: z
        .object({
          type: z
            .enum(["track", "via", "pad", "zone", "component"])
            .describe("Type of the second item"),
          id: z.string().optional().describe("ID of the second item (if applicable)"),
          reference: z.string().optional().describe("Reference designator (for component)"),
          position: z
            .object({
              x: z.number().optional(),
              y: z.number().optional(),
              unit: z.enum(["mm", "mil", "inch"]).optional(),
            })
            .optional()
            .describe("Position to check (if ID not provided)"),
        })
        .describe("Second item to check"),
    },
    async ({ item1, item2 }) => {
      logger.debug(`Checking clearance between ${item1.type} and ${item2.type}`);
      const result = await callKicadScript("check_clearance", {
        item1,
        item2,
      });

      return formatKicadResult(result);
    },
  );

  // ------------------------------------------------------
  // Get DRC Violations Tool
  // ------------------------------------------------------
  server.tool(
    "get_drc_violations",
    "Return the list of current DRC violations on the PCB, optionally filtered by severity (error, warning).",
    {
      severity: z
        .enum(["error", "warning", "all"])
        .optional()
        .describe("Filter violations by severity"),
    },
    async ({ severity }) => {
      logger.debug("Getting DRC violations");
      const result = await callKicadScript("get_drc_violations", { severity });

      return formatKicadResult(result);
    },
  );

  logger.info("Design rule tools registered");
}
