"""
Design rules command implementations for KiCAD interface
"""

import logging
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pcbnew
from commands.routing import persist_net_assignment_to_project
from utils.kicad_cli import kicad_cli_not_found_message, resolve_kicad_cli
from utils.kicad_dru import (
    build_layer_constraint_rule,
    persist_layer_constraint_rule,
    resolve_dru_path,
    rule_name_for_layer,
)

logger = logging.getLogger("kicad_interface")


class DesignRuleCommands:
    """Handles design rule checking and configuration"""

    def __init__(self, board: Optional[pcbnew.BOARD] = None):
        """Initialize with optional board instance"""
        self.board = board

    def set_design_rules(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Set design rules for the PCB"""
        try:
            if not self.board:
                return {
                    "success": False,
                    "message": "No board is loaded",
                    "errorDetails": "Load or create a board first",
                }

            design_settings = self.board.GetDesignSettings()

            # Convert mm to nanometers for KiCAD internal units
            scale = 1000000  # mm to nm

            # Set clearance
            if "clearance" in params:
                design_settings.m_MinClearance = int(params["clearance"] * scale)

            # KiCAD 9.0: Use SetCustom* methods instead of SetCurrent* (which were removed)
            # Track if we set any custom track/via values
            custom_values_set = False

            if "trackWidth" in params:
                design_settings.SetCustomTrackWidth(int(params["trackWidth"] * scale))
                custom_values_set = True

            # Via settings
            if "viaDiameter" in params:
                design_settings.SetCustomViaSize(int(params["viaDiameter"] * scale))
                custom_values_set = True
            if "viaDrill" in params:
                design_settings.SetCustomViaDrill(int(params["viaDrill"] * scale))
                custom_values_set = True

            # KiCAD 9.0: Activate custom track/via values so they become the current values
            if custom_values_set:
                design_settings.UseCustomTrackViaSize(True)

            # Set micro via settings (use properties - methods removed in KiCAD 9.0)
            if "microViaDiameter" in params:
                design_settings.m_MicroViasMinSize = int(params["microViaDiameter"] * scale)
            if "microViaDrill" in params:
                design_settings.m_MicroViasMinDrill = int(params["microViaDrill"] * scale)

            # Set minimum values
            if "minTrackWidth" in params:
                design_settings.m_TrackMinWidth = int(params["minTrackWidth"] * scale)
            if "minViaDiameter" in params:
                design_settings.m_ViasMinSize = int(params["minViaDiameter"] * scale)

            # KiCAD 9.0: m_ViasMinDrill removed - use m_MinThroughDrill instead
            if "minViaDrill" in params:
                design_settings.m_MinThroughDrill = int(params["minViaDrill"] * scale)

            if "minMicroViaDiameter" in params:
                design_settings.m_MicroViasMinSize = int(params["minMicroViaDiameter"] * scale)
            if "minMicroViaDrill" in params:
                design_settings.m_MicroViasMinDrill = int(params["minMicroViaDrill"] * scale)

            # KiCAD 9.0: m_MinHoleDiameter removed - use m_MinThroughDrill
            if "minHoleDiameter" in params:
                design_settings.m_MinThroughDrill = int(params["minHoleDiameter"] * scale)

            # KiCAD 9.0: Added hole clearance settings
            if "holeClearance" in params:
                design_settings.m_HoleClearance = int(params["holeClearance"] * scale)
            if "holeToHoleMin" in params:
                design_settings.m_HoleToHoleMin = int(params["holeToHoleMin"] * scale)

            # Build response with KiCAD 9.0 compatible properties
            # After UseCustomTrackViaSize(True), GetCurrent* returns the custom values
            response_rules = {
                "clearance": design_settings.m_MinClearance / scale,
                "trackWidth": design_settings.GetCurrentTrackWidth() / scale,
                "viaDiameter": design_settings.GetCurrentViaSize() / scale,
                "viaDrill": design_settings.GetCurrentViaDrill() / scale,
                "microViaDiameter": design_settings.m_MicroViasMinSize / scale,
                "microViaDrill": design_settings.m_MicroViasMinDrill / scale,
                "minTrackWidth": design_settings.m_TrackMinWidth / scale,
                "minViaDiameter": design_settings.m_ViasMinSize / scale,
                "minThroughDrill": design_settings.m_MinThroughDrill / scale,
                "minMicroViaDiameter": design_settings.m_MicroViasMinSize / scale,
                "minMicroViaDrill": design_settings.m_MicroViasMinDrill / scale,
                "holeClearance": design_settings.m_HoleClearance / scale,
                "holeToHoleMin": design_settings.m_HoleToHoleMin / scale,
                "viasMinAnnularWidth": design_settings.m_ViasMinAnnularWidth / scale,
            }

            return {
                "success": True,
                "message": "Updated design rules",
                "rules": response_rules,
            }

        except Exception as e:
            logger.error(f"Error setting design rules: {str(e)}")
            return {
                "success": False,
                "message": "Failed to set design rules",
                "errorDetails": str(e),
            }

    def get_design_rules(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get current design rules - KiCAD 9.0 compatible"""
        try:
            if not self.board:
                return {
                    "success": False,
                    "message": "No board is loaded",
                    "errorDetails": "Load or create a board first",
                }

            design_settings = self.board.GetDesignSettings()
            scale = 1000000  # nm to mm

            # Build rules dict with KiCAD 9.0 compatible properties
            rules = {
                # Core clearance and track settings
                "clearance": design_settings.m_MinClearance / scale,
                "trackWidth": design_settings.GetCurrentTrackWidth() / scale,
                "minTrackWidth": design_settings.m_TrackMinWidth / scale,
                # Via settings (current values from methods)
                "viaDiameter": design_settings.GetCurrentViaSize() / scale,
                "viaDrill": design_settings.GetCurrentViaDrill() / scale,
                # Via minimum values
                "minViaDiameter": design_settings.m_ViasMinSize / scale,
                "viasMinAnnularWidth": design_settings.m_ViasMinAnnularWidth / scale,
                # Micro via settings
                "microViaDiameter": design_settings.m_MicroViasMinSize / scale,
                "microViaDrill": design_settings.m_MicroViasMinDrill / scale,
                "minMicroViaDiameter": design_settings.m_MicroViasMinSize / scale,
                "minMicroViaDrill": design_settings.m_MicroViasMinDrill / scale,
                # KiCAD 9.0: Hole and drill settings (replaces removed m_ViasMinDrill and m_MinHoleDiameter)
                "minThroughDrill": design_settings.m_MinThroughDrill / scale,
                "holeClearance": design_settings.m_HoleClearance / scale,
                "holeToHoleMin": design_settings.m_HoleToHoleMin / scale,
                # Other constraints
                "copperEdgeClearance": design_settings.m_CopperEdgeClearance / scale,
                "silkClearance": design_settings.m_SilkClearance / scale,
            }

            return {"success": True, "rules": rules}

        except Exception as e:
            logger.error(f"Error getting design rules: {str(e)}")
            return {
                "success": False,
                "message": "Failed to get design rules",
                "errorDetails": str(e),
            }

    def set_layer_constraints(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Set per-layer minimum track width / clearance / via dimensions.

        Unlike ``set_design_rules`` (global board settings, mutated on the
        live ``pcbnew.BOARD``), per-layer constraints are not exposed by any
        pcbnew API — real KiCad 9+ per-layer rules are expressed in a
        project-scoped ``.kicad_dru`` custom-rules text file, sibling to the
        ``.kicad_pcb``, which ``kicad-cli pcb drc`` (and the GUI) picks up
        automatically. This writes a ``(rule "mcp_layer_constraint_<layer>"
        ...)`` block to that file — pure text, no live board mutation — so
        the constraint takes effect on the *next* DRC run (``run_drc`` /
        ``get_drc_violations``), not retroactively on data already computed.
        """
        try:
            if not self.board:
                return {
                    "success": False,
                    "message": "No board is loaded",
                    "errorDetails": "Load or create a board first",
                }

            layer = params.get("layer")
            if not layer:
                return {
                    "success": False,
                    "message": "Missing parameter",
                    "errorDetails": "layer is required",
                }

            # The layer name is interpolated into two quoted S-expression
            # tokens — (rule "mcp_layer_constraint_<layer>") and
            # (layer "<layer>") — so a quote, backslash or paren would both
            # corrupt the .kicad_dru and break the by-name lookup that a later
            # update relies on to find and replace this rule. Reject those
            # rather than write a file KiCad cannot parse. Deliberately not an
            # allowlist of known layer names: KiCad 10 reports "F.Silkscreen"
            # while ".kicad_dru" and kicad-cli also accept "F.SilkS", and user
            # layers can be renamed, so a strict check would reject valid input.
            if any(c in str(layer) for c in '"\\()\n\r'):
                return {
                    "success": False,
                    "message": "Invalid layer name",
                    "errorDetails": (
                        f"Layer name {layer!r} contains a character that cannot appear "
                        'in a .kicad_dru quoted token (one of: " \\ ( ) newline)'
                    ),
                }

            min_track_width = params.get("minTrackWidth")
            min_clearance = params.get("minClearance")
            min_via_diameter = params.get("minViaDiameter")
            min_via_drill = params.get("minViaDrill")

            if not any(
                v is not None
                for v in (min_track_width, min_clearance, min_via_diameter, min_via_drill)
            ):
                return {
                    "success": False,
                    "message": "No constraints provided",
                    "errorDetails": (
                        "Provide at least one of minTrackWidth, minClearance, "
                        "minViaDiameter, minViaDrill"
                    ),
                }

            try:
                board_path = self.board.GetFileName()
            except Exception:
                board_path = None
            dru_path = resolve_dru_path(board_path)

            rule_name = rule_name_for_layer(layer)
            rule_text = build_layer_constraint_rule(
                layer,
                min_track_width=min_track_width,
                min_clearance=min_clearance,
                min_via_diameter=min_via_diameter,
                min_via_drill=min_via_drill,
            )
            persist = persist_layer_constraint_rule(dru_path, rule_name, rule_text)

            if not persist.get("persisted"):
                return {
                    "success": False,
                    "message": "Failed to set layer constraints",
                    "errorDetails": persist.get("warning"),
                }

            return {
                "success": True,
                "message": f"Set layer constraints for {layer}",
                "layer": layer,
                "ruleName": rule_name,
                "druFile": persist["druFile"],
            }

        except Exception as e:
            logger.error(f"Error setting layer constraints: {str(e)}")
            return {
                "success": False,
                "message": "Failed to set layer constraints",
                "errorDetails": str(e),
            }

    def assign_net_to_class(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Assign an existing net to an existing net class.

        Mirrors ``RoutingCommands.create_netclass``'s dual-write shape: a
        best-effort in-memory ``NETINFO_ITEM.SetClass`` for the live SWIG
        session, plus a durable write to the project's
        ``net_settings.netclass_assignments`` (KiCad 7+ net-class membership
        lives in ``.kicad_pro``, not the ``.kicad_pcb`` the SWIG board save
        writes — same reasoning as issue #302).
        """
        try:
            if not self.board:
                return {
                    "success": False,
                    "message": "No board is loaded",
                    "errorDetails": "Load or create a board first",
                }

            net_name = params.get("net")
            class_name = params.get("netClass")

            if not net_name or not class_name:
                return {
                    "success": False,
                    "message": "Missing parameters",
                    "errorDetails": "net and netClass are both required",
                }

            netinfo = self.board.GetNetInfo()
            nets_map = netinfo.NetsByName()
            if not nets_map.has_key(net_name):
                return {
                    "success": False,
                    "message": f"Net not found: {net_name}",
                    "errorDetails": f"'{net_name}' does not exist on the board",
                }
            net = nets_map[net_name]

            # KiCad 6/7 returns NETCLASSES with .Find; KiCad 9/10 returns a
            # dict-like netclasses_map. Same defensive lookup as create_netclass.
            net_classes = self.board.GetNetClasses()
            resolved = None
            if hasattr(net_classes, "Find"):
                resolved = net_classes.Find(class_name)
            else:
                try:
                    if class_name in net_classes:
                        resolved = net_classes[class_name]
                except Exception:
                    resolved = None

            if resolved is None:
                return {
                    "success": False,
                    "message": f"Net class not found: {class_name}",
                    "errorDetails": f"Create it first with create_netclass (got '{class_name}')",
                }

            in_memory_warning = None
            try:
                net.SetClass(resolved)
            except Exception as exc:
                in_memory_warning = f"in-memory net class assignment failed: {exc}"
                logger.warning("assign_net_to_class: %s", in_memory_warning)

            pro_path = None
            try:
                board_path = self.board.GetFileName()
                if board_path and board_path.endswith(".kicad_pcb"):
                    pro_path = str(Path(board_path).with_suffix(".kicad_pro"))
            except Exception:
                pro_path = None

            persist = persist_net_assignment_to_project(pro_path, net_name, class_name)

            warnings = [w for w in (in_memory_warning, persist.get("warning")) if w]
            if in_memory_warning and not persist.get("persisted"):
                # Neither the live board nor the project file received the assignment.
                return {
                    "success": False,
                    "message": "Failed to assign net to class",
                    "errorDetails": "; ".join(warnings),
                }

            result = {
                "success": True,
                "message": f"Assigned net {net_name} to class {class_name}",
                "net": net_name,
                "netClass": class_name,
                "persisted": persist.get("persisted", False),
            }
            if persist.get("projectFile"):
                result["projectFile"] = persist["projectFile"]
            if warnings:
                result["warning"] = "; ".join(warnings)
            return result

        except Exception as e:
            logger.error(f"Error assigning net to class: {str(e)}")
            return {
                "success": False,
                "message": "Failed to assign net to class",
                "errorDetails": str(e),
            }

    def check_clearance(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Check the measured clearance between two PCB items against the board's
        minimum clearance design rule.

        Items resolve to an axis-aligned bounding box (``GetBoundingBox()``) —
        the same AABB approximation ``check_courtyard_overlaps`` already uses
        for footprint-to-footprint checks. This is approximate for
        non-rectangular/angled items (e.g. a circular pad's bbox is its
        bounding square, an angled track's bbox is larger than the track
        itself), so it can read closer than the true clearance never further.
        It is a fast ad-hoc check, not a substitute for a full DRC run
        (``run_drc`` / ``get_drc_violations``), which uses KiCad's exact
        polygon-based clearance resolver.

        Item resolution supports ``id`` (item UUID) for any type, and
        ``reference`` for ``type: "component"``. Position-based lookup is not
        supported in this version — callers should query the item's UUID
        first (e.g. via ``query_traces`` / ``get_component_pads``).
        """
        try:
            if not self.board:
                return {
                    "success": False,
                    "message": "No board is loaded",
                    "errorDetails": "Load or create a board first",
                }

            item1_spec = params.get("item1")
            item2_spec = params.get("item2")
            if not item1_spec or not item2_spec:
                return {
                    "success": False,
                    "message": "Missing parameters",
                    "errorDetails": "item1 and item2 are both required",
                }

            item1, err1 = self._resolve_clearance_item(item1_spec)
            if err1:
                return {
                    "success": False,
                    "message": "Could not resolve item1",
                    "errorDetails": err1,
                }
            item2, err2 = self._resolve_clearance_item(item2_spec)
            if err2:
                return {
                    "success": False,
                    "message": "Could not resolve item2",
                    "errorDetails": err2,
                }

            scale = 1000000  # nm to mm
            distance_mm = self._bbox_gap_nm(item1.GetBoundingBox(), item2.GetBoundingBox()) / scale

            required_mm = self.board.GetDesignSettings().m_MinClearance / scale

            return {
                "success": True,
                "actualClearance": round(distance_mm, 6),
                "requiredClearance": round(required_mm, 6),
                "meetsRequirement": distance_mm >= required_mm,
                "unit": "mm",
            }

        except Exception as e:
            logger.error(f"Error checking clearance: {str(e)}")
            return {
                "success": False,
                "message": "Failed to check clearance",
                "errorDetails": str(e),
            }

    def _resolve_clearance_item(self, spec: Dict[str, Any]) -> Tuple[Optional[Any], Optional[str]]:
        """Resolve a ``check_clearance`` item spec to a board item.

        Returns ``(item, None)`` on success or ``(None, error_message)`` on
        failure. Supports ``id`` (UUID, any type) and ``reference``
        (``type: "component"`` only).
        """
        item_type = spec.get("type")
        item_id = spec.get("id")
        reference = spec.get("reference")

        if item_type == "component":
            if reference:
                fp = self.board.FindFootprintByReference(reference)
                if fp:
                    return fp, None
                return None, f"component '{reference}' not found"
            if item_id:
                for fp in self.board.GetFootprints():
                    if fp.m_Uuid.AsString() == item_id:
                        return fp, None
                return None, f"component with id '{item_id}' not found"
            return None, "component requires 'reference' or 'id'"

        if item_type in ("track", "via"):
            if not item_id:
                return None, f"{item_type} requires 'id' (position lookup is not supported)"
            for track in self.board.GetTracks():
                if track.m_Uuid.AsString() == item_id:
                    return track, None
            return None, f"{item_type} with id '{item_id}' not found"

        if item_type == "pad":
            if not item_id:
                return None, "pad requires 'id' (position lookup is not supported)"
            for fp in self.board.GetFootprints():
                for pad in fp.Pads():
                    if pad.m_Uuid.AsString() == item_id:
                        return pad, None
            return None, f"pad with id '{item_id}' not found"

        if item_type == "zone":
            if not item_id:
                return None, "zone requires 'id' (position lookup is not supported)"
            for zone in self.board.Zones():
                if zone.m_Uuid.AsString() == item_id:
                    return zone, None
            return None, f"zone with id '{item_id}' not found"

        return None, f"unknown item type: {item_type!r}"

    @staticmethod
    def _bbox_gap_nm(box1: Any, box2: Any) -> float:
        """Edge-to-edge gap (nm) between two pcbnew ``BOX2I`` bounding boxes.

        Returns 0 when the boxes overlap or touch.
        """
        dx = max(0, max(box1.GetLeft() - box2.GetRight(), box2.GetLeft() - box1.GetRight()))
        dy = max(0, max(box1.GetTop() - box2.GetBottom(), box2.GetTop() - box1.GetBottom()))
        return math.hypot(dx, dy)

    # ------------------------------------------------------------------
    # Routing pre-flight + connectivity oracles (added for AI routing)
    # ------------------------------------------------------------------

    @staticmethod
    def _pt_seg_dist_nm(px, py, ax, ay, bx, by) -> float:
        """Distance (nm) from point (px,py) to segment (ax,ay)-(bx,by)."""
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            return math.hypot(px - ax, py - ay)
        t = ((px - ax) * dx + (py - ay) * dy) / float(dx * dx + dy * dy)
        t = max(0.0, min(1.0, t))
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    @classmethod
    def _seg_seg_dist_nm(cls, a1, a2, b1, b2) -> float:
        """Minimum distance (nm) between segment a1-a2 and segment b1-b2.

        Returns 0 if they intersect. a*/b* are (x,y) tuples in nm.
        """
        def ccw(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        d1, d2 = ccw(b1, b2, a1), ccw(b1, b2, a2)
        d3, d4 = ccw(a1, a2, b1), ccw(a1, a2, b2)
        if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
            return 0.0
        return min(
            cls._pt_seg_dist_nm(a1[0], a1[1], b1[0], b1[1], b2[0], b2[1]),
            cls._pt_seg_dist_nm(a2[0], a2[1], b1[0], b1[1], b2[0], b2[1]),
            cls._pt_seg_dist_nm(b1[0], b1[1], a1[0], a1[1], a2[0], a2[1]),
            cls._pt_seg_dist_nm(b2[0], b2[1], a1[0], a1[1], a2[0], a2[1]),
        )

    @staticmethod
    def _item_radius_nm(item) -> float:
        """Conservative bounding radius (nm) — half the bbox diagonal."""
        try:
            bb = item.GetBoundingBox()
            return math.hypot(bb.GetWidth(), bb.GetHeight()) / 2.0
        except Exception:
            return 0.0

    def _point_from(self, spec, default_unit="mm"):
        """(x_nm, y_nm) from a {x,y,unit} spec using pcbnew.FromMM etc."""
        import pcbnew
        unit = (spec.get("unit") or default_unit).lower()
        x, y = float(spec["x"]), float(spec["y"])
        if unit == "mm":
            return pcbnew.FromMM(x), pcbnew.FromMM(y)
        if unit == "inch":
            return pcbnew.FromMils(x * 1000), pcbnew.FromMils(y * 1000)
        return pcbnew.FromMils(x), pcbnew.FromMils(y)  # mil

    def _required_clearance_nm(self, params):
        """Clearance (nm): explicit param (mm) else board min clearance."""
        import pcbnew
        c = params.get("clearance")
        if c is not None:
            return pcbnew.FromMM(float(c))
        try:
            return self.board.GetDesignSettings().m_MinClearance
        except Exception:
            return pcbnew.FromMM(0.2)

    def check_route_path(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Pre-flight a proposed trace: would a segment of the given width on the
        given layer collide with existing copper of *other* nets?

        Returns collides + the offending items and the nearest gap, WITHOUT
        modifying the board. Geometry uses centerline distance minus half-widths
        (item shapes approximated by their bounding radius — conservative on
        item size). Run this before route_trace to stop the fine-pitch shorts.
        """
        try:
            import pcbnew
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            a = self._point_from(params["start"])
            b = self._point_from(params["end"])
            width_nm = pcbnew.FromMM(float(params.get("width", 0.25)))
            net = params.get("net")
            req = self._required_clearance_nm(params)
            layer_name = params.get("layer", "F.Cu")
            try:
                layer_id = self.board.GetLayerID(layer_name)
            except Exception:
                layer_id = pcbnew.F_Cu if layer_name == "F.Cu" else pcbnew.B_Cu

            hits = []

            def consider(kind, ref, other_net, gap_nm, pos_nm):
                if gap_nm < req:
                    hits.append({
                        "type": kind, "ref": ref, "net": other_net,
                        "gapMm": round(gap_nm / 1e6, 4),
                        "pos": {"x": round(pos_nm[0] / 1e6, 3), "y": round(pos_nm[1] / 1e6, 3)},
                    })

            for trk in self.board.GetTracks():
                if net is not None and trk.GetNetname() == net:
                    continue
                is_via = isinstance(trk, pcbnew.PCB_VIA)
                if not is_via and trk.GetLayer() != layer_id:
                    continue
                if is_via and not trk.IsOnLayer(layer_id):
                    continue
                if is_via:
                    p = trk.GetPosition()
                    # PCB_VIA.GetWidth() needs a layer arg in KiCad 10; use bbox radius.
                    gap = self._pt_seg_dist_nm(p.x, p.y, a[0], a[1], b[0], b[1]) \
                        - self._item_radius_nm(trk) - width_nm / 2.0
                    consider("via", None, trk.GetNetname(), gap, (p.x, p.y))
                else:
                    s, e = trk.GetStart(), trk.GetEnd()
                    gap = self._seg_seg_dist_nm((a[0], a[1]), (b[0], b[1]), (s.x, s.y), (e.x, e.y)) \
                        - trk.GetWidth() / 2.0 - width_nm / 2.0
                    consider("track", None, trk.GetNetname(), gap, (s.x, s.y))

            for fp in self.board.GetFootprints():
                for pad in fp.Pads():
                    if net is not None and pad.GetNetname() == net:
                        continue
                    if not (pad.IsOnLayer(layer_id) or pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                            or pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH):
                        continue
                    p = pad.GetPosition()
                    gap = self._pt_seg_dist_nm(p.x, p.y, a[0], a[1], b[0], b[1]) \
                        - self._item_radius_nm(pad) - width_nm / 2.0
                    consider("pad", f"{fp.GetReference()}.{pad.GetPadName()}",
                             pad.GetNetname(), gap, (p.x, p.y))

            hits.sort(key=lambda h: h["gapMm"])
            return {
                "success": True,
                "collides": len(hits) > 0,
                "requiredClearanceMm": round(req / 1e6, 4),
                "nearestGapMm": hits[0]["gapMm"] if hits else None,
                "collisions": hits[:25],
                "collisionCount": len(hits),
            }
        except Exception as e:
            logger.error(f"check_route_path failed: {e}")
            return {"success": False, "message": "check_route_path failed", "errorDetails": str(e)}

    def can_place_via(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Pre-flight a via: is (x,y) clear of other-net copper AND any hole?

        A via spans all copper layers, so this checks every layer. Holes (PTH/
        NPTH pads, e.g. mounting pegs) block regardless of net. No board change.
        """
        try:
            import pcbnew
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            cx, cy = self._point_from(params)
            via_r = pcbnew.FromMM(float(params.get("diameter", 0.6))) / 2.0
            net = params.get("net")
            req = self._required_clearance_nm(params)
            blockers = []

            def consider(kind, ref, other_net, gap_nm, pos_nm, reason):
                if gap_nm < req:
                    blockers.append({
                        "type": kind, "ref": ref, "net": other_net, "reason": reason,
                        "gapMm": round(gap_nm / 1e6, 4),
                        "pos": {"x": round(pos_nm[0] / 1e6, 3), "y": round(pos_nm[1] / 1e6, 3)},
                    })

            for trk in self.board.GetTracks():
                if net is not None and trk.GetNetname() == net:
                    continue
                p = trk.GetPosition() if isinstance(trk, pcbnew.PCB_VIA) else None
                if p is not None:
                    gap = math.hypot(cx - p.x, cy - p.y) - via_r - self._item_radius_nm(trk)
                    consider("via", None, trk.GetNetname(), gap, (p.x, p.y), "copper")
                else:
                    s, e = trk.GetStart(), trk.GetEnd()
                    gap = self._pt_seg_dist_nm(cx, cy, s.x, s.y, e.x, e.y) - via_r - trk.GetWidth() / 2.0
                    consider("track", None, trk.GetNetname(), gap, (s.x, s.y), "copper")

            for fp in self.board.GetFootprints():
                for pad in fp.Pads():
                    is_hole = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                    same_net = net is not None and pad.GetNetname() == net
                    if same_net and not is_hole:
                        continue  # own-net copper pad is fine; a hole never is
                    p = pad.GetPosition()
                    gap = math.hypot(cx - p.x, cy - p.y) - via_r - self._item_radius_nm(pad)
                    consider("pad", f"{fp.GetReference()}.{pad.GetPadName()}",
                             pad.GetNetname(), gap, (p.x, p.y),
                             "hole" if is_hole else "copper")

            blockers.sort(key=lambda h: h["gapMm"])
            return {
                "success": True,
                "canPlace": len(blockers) == 0,
                "requiredClearanceMm": round(req / 1e6, 4),
                "nearestGapMm": blockers[0]["gapMm"] if blockers else None,
                "blockers": blockers[:25],
                "blockerCount": len(blockers),
            }
        except Exception as e:
            logger.error(f"can_place_via failed: {e}")
            return {"success": False, "message": "can_place_via failed", "errorDetails": str(e)}

    def get_unconnected_items(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """The routing-completeness oracle: how many connections remain unrouted,
        accounting for existing tracks AND filled zones.

        Count comes from pcbnew connectivity (zone-aware, instant). The per-pad
        item list comes from kicad-cli DRC's ``unconnected_items`` (authoritative)
        unless detail=false. fullyRouted==True means the board is done.
        """
        try:
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            count = None
            try:
                self.board.BuildConnectivity()
                count = int(self.board.GetConnectivity().GetUnconnectedCount(False))
            except Exception as e:
                logger.warning(f"GetUnconnectedCount failed: {e}")

            items = []
            detail_error = None
            if params.get("detail", True):
                import json
                import subprocess
                import tempfile
                board_file = self.board.GetFileName()
                kicad_cli = self._find_kicad_cli()
                if not board_file or not os.path.exists(board_file):
                    detail_error = "board not saved; per-item detail needs a saved .kicad_pcb"
                elif not kicad_cli:
                    detail_error = "kicad-cli not found; returning count only"
                else:
                    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
                        out = tmp.name
                    try:
                        subprocess.run(
                            [kicad_cli, "pcb", "drc", "--format", "json", "--output", out,
                             "--units", "mm", board_file],
                            capture_output=True, text=True, timeout=int(params.get("timeoutSec", 300)),
                        )
                        with open(out, "r", encoding="utf-8") as f:
                            report = json.load(f)
                        for v in report.get("unconnected_items", []):
                            eps = [{"desc": it.get("description"),
                                    "pos": it.get("pos")} for it in v.get("items", [])]
                            items.append({"description": v.get("description"), "endpoints": eps})
                    except Exception as e:
                        detail_error = f"DRC detail failed: {e}"
                    finally:
                        try:
                            os.unlink(out)
                        except Exception:
                            pass

            effective = count if count is not None else len(items)
            result = {
                "success": True,
                "unconnectedCount": effective,
                "fullyRouted": effective == 0,
                "items": items,
            }
            if detail_error:
                result["detailNote"] = detail_error
            return result
        except Exception as e:
            logger.error(f"get_unconnected_items failed: {e}")
            return {"success": False, "message": "get_unconnected_items failed", "errorDetails": str(e)}

    def get_free_space(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Keepout-aware free-space map: over a region, return the grid points where
        a pad/via of ``probeDiameter`` fits clear of other-net copper AND holes on
        the given layer. Use it to place power-injection pads etc. without probing.
        """
        try:
            import pcbnew
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            region = params.get("region")
            if not region or len(region) != 4:
                return {"success": False, "message": "Missing region",
                        "errorDetails": "region [x1,y1,x2,y2] in mm is required"}
            x1, y1, x2, y2 = (float(v) for v in region)
            x1, x2 = min(x1, x2), max(x1, x2)
            y1, y2 = min(y1, y2), max(y1, y2)
            grid = float(params.get("gridMm", 1.0))
            probe_r = pcbnew.FromMM(float(params.get("probeDiameter", 0.6))) / 2.0
            net = params.get("net")
            req = self._required_clearance_nm(params)
            layer_name = params.get("layer", "F.Cu")
            try:
                layer_id = self.board.GetLayerID(layer_name)
            except Exception:
                layer_id = pcbnew.F_Cu if layer_name == "F.Cu" else pcbnew.B_Cu

            nx = int((x2 - x1) / grid) + 1
            ny = int((y2 - y1) / grid) + 1
            if nx * ny > 4000:
                return {"success": False, "message": "Grid too fine",
                        "errorDetails": f"{nx*ny} points > 4000; raise gridMm or shrink region"}

            # Gather obstacles once.
            obs = []
            for trk in self.board.GetTracks():
                onet = trk.GetNetname()
                if isinstance(trk, pcbnew.PCB_VIA):
                    p = trk.GetPosition()
                    obs.append({"kind": "pt", "x": p.x, "y": p.y,
                                "r": self._item_radius_nm(trk), "net": onet, "hole": False})
                elif trk.GetLayer() == layer_id:
                    s, e = trk.GetStart(), trk.GetEnd()
                    obs.append({"kind": "seg", "seg": (s.x, s.y, e.x, e.y),
                                "r": trk.GetWidth() / 2.0, "net": onet, "hole": False})
            for fp in self.board.GetFootprints():
                for pad in fp.Pads():
                    is_hole = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                    if not (pad.IsOnLayer(layer_id) or is_hole):
                        continue
                    p = pad.GetPosition()
                    obs.append({"kind": "pt", "x": p.x, "y": p.y,
                                "r": self._item_radius_nm(pad), "net": pad.GetNetname(), "hole": is_hole})

            gx = pcbnew.FromMM(grid)
            px1, py1 = pcbnew.FromMM(x1), pcbnew.FromMM(y1)
            px2, py2 = pcbnew.FromMM(x2), pcbnew.FromMM(y2)
            free = []
            y = py1
            while y <= py2:
                x = px1
                while x <= px2:
                    ok = True
                    for ob in obs:
                        if net is not None and ob["net"] == net and not ob["hole"]:
                            continue
                        if ob["kind"] == "pt":
                            gap = math.hypot(x - ob["x"], y - ob["y"]) - probe_r - ob["r"]
                        else:
                            sx, sy, ex, ey = ob["seg"]
                            gap = self._pt_seg_dist_nm(x, y, sx, sy, ex, ey) - probe_r - ob["r"]
                        if gap < req:
                            ok = False
                            break
                    if ok:
                        free.append({"x": round(x / 1e6, 3), "y": round(y / 1e6, 3)})
                    x += gx
                y += gx

            return {"success": True, "layer": layer_name, "gridMm": grid,
                    "probeDiameterMm": round(probe_r * 2 / 1e6, 3),
                    "freePointCount": len(free), "freePoints": free[:2000]}
        except Exception as e:
            logger.error(f"get_free_space failed: {e}")
            return {"success": False, "message": "get_free_space failed", "errorDetails": str(e)}

    @staticmethod
    def _parse_price_tier(price_json: str, total_qty: int):
        """Unit price for the tier covering total_qty. price_json like
        '1-99:0.0737,100-299:0.0587,...' (tiers ascending)."""
        try:
            best = None
            for seg in price_json.split(","):
                rng, price = seg.split(":")
                lo = rng.split("-")[0].strip()
                lo = int(lo) if lo.isdigit() else 1
                if total_qty >= lo:
                    best = float(price)
            return round(best, 5) if best is not None else None
        except Exception:
            return None

    def _lcsc_of_footprint(self, fp):
        for getter in ("LCSC", "LCSC Part #", "JLCPCB"):
            try:
                v = fp.GetFieldText(getter)
                if v and v.strip().upper().startswith("C"):
                    return v.strip()
            except Exception:
                pass
        try:
            for fld in fp.GetFields():
                nm = fld.GetName().lower()
                if "lcsc" in nm or "jlc" in nm:
                    v = (fld.GetText() or "").strip()
                    if v.upper().startswith("C"):
                        return v
        except Exception:
            pass
        return None

    def estimate_cost(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Rough manufacturing cost: PCB fab + SMT assembly + parts. Parts are priced
        from the local JLCPCB DB at the requested quantity tier; Basic parts have no
        per-part setup fee, Extended do. All rates are approximate & overridable — a
        planning estimate, NOT a quote."""
        try:
            import os
            import sqlite3
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            qty = int(params.get("quantity", 5))
            pcb_base = float(params.get("pcbBaseUsd", 2.0))
            assembly_setup = float(params.get("assemblySetupUsd", 8.0))
            extended_fee = float(params.get("extendedPartFeeUsd", 3.0))
            joint_rate = float(params.get("perJointUsd", 0.0017))

            try:
                bb = self.board.GetBoardEdgesBoundingBox()
                w_mm, h_mm = bb.GetWidth() / 1e6, bb.GetHeight() / 1e6
                area_cm2 = (w_mm * h_mm) / 100.0
            except Exception:
                w_mm = h_mm = area_cm2 = 0.0

            placements = 0
            joints = 0
            parts = {}
            unmatched = []
            for fp in self.board.GetFootprints():
                npads = len(list(fp.Pads()))
                if npads == 0:
                    continue
                placements += 1
                joints += npads
                lc = self._lcsc_of_footprint(fp)
                if lc:
                    parts[lc] = parts.get(lc, 0) + 1
                else:
                    unmatched.append(fp.GetReference())

            parts_cost = 0.0
            extended_unique = basic_unique = 0
            unpriced = []
            try:
                from utils.platform_helper import PlatformHelper
                db = os.path.join(str(PlatformHelper.get_data_dir()), "jlcpcb_parts.db")
            except Exception:
                db = os.path.join(os.path.expanduser("~"), ".kicad-mcp", "data", "jlcpcb_parts.db")
            if os.path.exists(db) and parts:
                con = sqlite3.connect(db)
                for lc, cnt in parts.items():
                    row = con.execute(
                        "SELECT library_type, price_json, stock FROM components WHERE lcsc=?",
                        (lc,)).fetchone()
                    if not row:
                        unpriced.append(lc)
                        continue
                    lib, price_json, _stock = row
                    unit = self._parse_price_tier(price_json or "", qty * cnt)
                    parts_cost += (unit or 0.0) * cnt * qty
                    if lib == "Extended":
                        extended_unique += 1
                    else:
                        basic_unique += 1
                con.close()
            elif not os.path.exists(db):
                unpriced = list(parts.keys())

            pcb_cost = pcb_base
            if qty > 5:
                pcb_cost += (qty - 5) * (pcb_base / 5.0) * 0.6
            if area_cm2 > 100:
                pcb_cost *= area_cm2 / 100.0
            assembly = assembly_setup + extended_unique * extended_fee + joints * joint_rate * qty
            total = pcb_cost + assembly + parts_cost

            return {
                "success": True,
                "quantity": qty,
                "board": {"width_mm": round(w_mm, 2), "height_mm": round(h_mm, 2),
                          "area_cm2": round(area_cm2, 2)},
                "counts": {"placements": placements, "joints": joints, "uniqueParts": len(parts),
                           "basicParts": basic_unique, "extendedParts": extended_unique,
                           "unmatchedFootprints": unmatched, "unpricedLcsc": unpriced},
                "costUsd": {"pcbFab": round(pcb_cost, 2), "assembly": round(assembly, 2),
                            "parts": round(parts_cost, 2), "total": round(total, 2)},
                "assumptions": {"pcbBaseUsd": pcb_base, "assemblySetupUsd": assembly_setup,
                                "extendedPartFeeUsd": extended_fee, "perJointUsd": joint_rate},
                "note": ("Rough planning estimate (JLCPCB-style economy rates), NOT a quote. "
                         "Unmatched footprints have no LCSC field; unpriced LCSC weren't in the DB."),
            }
        except Exception as e:
            logger.error(f"estimate_cost failed: {e}")
            return {"success": False, "message": "estimate_cost failed", "errorDetails": str(e)}

    def audit_decoupling(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Heuristic power-integrity lint: for each IC power net, is there a
        decoupling cap (cap-to-GND on that net) within ``maxDistanceMm`` of an IC
        pad on it? Flags power nets with no nearby cap. Heuristic (net-name +
        geometry) — not a substitute for review."""
        try:
            import re as _re
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            max_d_nm = float(params.get("maxDistanceMm", 5.0)) * 1e6
            min_pins = int(params.get("minIcPins", 4))
            gnd_re = _re.compile(r"(^|/)(GND|GROUND|VSS|[AD]GND|VEE)\b|GND$", _re.I)
            pwr_re = _re.compile(r"(VCC|VDD|VBAT|VIN|VOUT|AVDD|DVDD|VREF|\+?\d+V\d*|\+\d+)", _re.I)

            def is_gnd(n):
                return bool(n) and bool(gnd_re.search(n))

            def is_pwr(n):
                return bool(n) and not is_gnd(n) and bool(pwr_re.search(n))

            # decoupling caps: ref C*, 2 pads, one on GND -> the other net is "decoupled"
            decap = {}
            for fp in self.board.GetFootprints():
                pads = list(fp.Pads())
                if not fp.GetReference().upper().startswith("C") or len(pads) != 2:
                    continue
                nets = [p.GetNetname() for p in pads]
                if any(is_gnd(n) for n in nets):
                    other = [n for n in nets if not is_gnd(n)]
                    if other and other[0]:
                        pos = fp.GetPosition()
                        decap.setdefault(other[0], []).append((pos.x, pos.y))

            results = []
            missing = 0
            for fp in self.board.GetFootprints():
                ref = fp.GetReference()
                pads = list(fp.Pads())
                if not (ref.upper().startswith(("U", "IC")) or len(pads) >= min_pins):
                    continue
                padnets = {}
                for pad in pads:
                    n = pad.GetNetname()
                    if is_pwr(n):
                        p = pad.GetPosition()
                        padnets.setdefault(n, []).append((p.x, p.y))
                for n, positions in padnets.items():
                    caps = decap.get(n, [])
                    nearest = None
                    for (px, py) in positions:
                        for (cx, cy) in caps:
                            d = math.hypot(px - cx, py - cy)
                            if nearest is None or d < nearest:
                                nearest = d
                    ok = nearest is not None and nearest <= max_d_nm
                    results.append({"ref": ref, "net": n, "decoupled": ok,
                                    "nearestCapMm": round(nearest / 1e6, 3) if nearest is not None else None})
                    if not ok:
                        missing += 1

            results.sort(key=lambda r: (r["decoupled"], r["ref"]))
            return {"success": True, "maxDistanceMm": max_d_nm / 1e6,
                    "powerNetsChecked": len(results), "undecoupledCount": missing,
                    "pins": results[:200],
                    "note": ("Heuristic (net-name + geometry). 'decoupled:false' = no cap-to-GND on "
                             "that net within maxDistanceMm of an IC pad. Verify against the schematic.")}
        except Exception as e:
            logger.error(f"audit_decoupling failed: {e}")
            return {"success": False, "message": "audit_decoupling failed", "errorDetails": str(e)}

    def run_dfm(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Design-for-manufacturing check against FAB limits (defaults = JLCPCB
        economy 2-layer). Complements run_drc (which checks the board's OWN rules)
        by checking hard fab limits: min trace, min drill, min via, annular ring,
        hole-to-hole, and copper-to-edge (bbox-approx). All limits overridable (mm).
        """
        try:
            import pcbnew
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            NM = 1e6
            # Defaults = JLCPCB economy 2-layer 1oz published limits.
            lim = {
                "minTraceMm": float(params.get("minTraceMm", 0.127)),      # 5 mil
                "minDrillMm": float(params.get("minDrillMm", 0.2)),         # PTH floor
                "minViaDiaMm": float(params.get("minViaDiaMm", 0.5)),       # via pad
                "minAnnularMm": float(params.get("minAnnularMm", 0.15)),    # 6 mil
                "minHoleToHoleMm": float(params.get("minHoleToHoleMm", 0.254)),  # 10 mil
                "minEdgeClearanceMm": float(params.get("minEdgeClearanceMm", 0.3)),
            }
            issues = []

            def add(rule, detail, pos=None):
                v = {"rule": rule, "detail": detail}
                if pos is not None:
                    v["pos"] = {"x": round(pos[0] / NM, 3), "y": round(pos[1] / NM, 3)}
                issues.append(v)

            holes = []  # (x_nm, y_nm, radius_nm)
            for trk in self.board.GetTracks():
                if isinstance(trk, pcbnew.PCB_VIA):
                    p = trk.GetPosition()
                    drill = trk.GetDrillValue()
                    dia = self._item_radius_nm(trk) * 2.0  # bbox-based (GetWidth needs a layer in KiCad 10)
                    if drill / NM < lim["minDrillMm"]:
                        add("min_drill", f"via drill {drill/NM:.3f} < {lim['minDrillMm']} mm", (p.x, p.y))
                    if dia / NM < lim["minViaDiaMm"]:
                        add("min_via", f"via dia {dia/NM:.3f} < {lim['minViaDiaMm']} mm", (p.x, p.y))
                    if (dia - drill) / 2.0 / NM < lim["minAnnularMm"]:
                        add("annular_ring", f"via annular {(dia-drill)/2/NM:.3f} < {lim['minAnnularMm']} mm", (p.x, p.y))
                    holes.append((p.x, p.y, drill / 2.0))
                else:
                    if trk.GetWidth() / NM < lim["minTraceMm"]:
                        s = trk.GetStart()
                        add("min_trace", f"trace {trk.GetWidth()/NM:.3f} < {lim['minTraceMm']} mm", (s.x, s.y))

            for fp in self.board.GetFootprints():
                for pad in fp.Pads():
                    try:
                        drill = pad.GetDrillSize().x
                    except Exception:
                        drill = 0
                    if drill <= 0:
                        continue
                    p = pad.GetPosition()
                    if drill / NM < lim["minDrillMm"]:
                        add("min_drill", f"{fp.GetReference()} pad drill {drill/NM:.3f} < {lim['minDrillMm']} mm", (p.x, p.y))
                    try:
                        pad_min = min(pad.GetSize().x, pad.GetSize().y)
                        if (pad_min - drill) / 2.0 / NM < lim["minAnnularMm"]:
                            add("annular_ring", f"{fp.GetReference()} annular {(pad_min-drill)/2/NM:.3f} < {lim['minAnnularMm']} mm", (p.x, p.y))
                    except Exception:
                        pass
                    holes.append((p.x, p.y, drill / 2.0))

            # hole-to-hole (capped O(n^2))
            if len(holes) <= 1500:
                for i in range(len(holes)):
                    xi, yi, ri = holes[i]
                    for j in range(i + 1, len(holes)):
                        xj, yj, rj = holes[j]
                        gap = (math.hypot(xi - xj, yi - yj) - ri - rj) / NM
                        if gap < lim["minHoleToHoleMm"]:
                            add("hole_to_hole", f"holes {gap:.3f} < {lim['minHoleToHoleMm']} mm apart", (xi, yi))

            # copper-to-edge (bbox approximation)
            try:
                edge = self.board.GetBoardEdgesBoundingBox()
                el, er_, et, eb = edge.GetLeft(), edge.GetRight(), edge.GetTop(), edge.GetBottom()
                minedge_nm = lim["minEdgeClearanceMm"] * NM
                for trk in self.board.GetTracks():
                    bb = trk.GetBoundingBox()
                    d = min(bb.GetLeft() - el, er_ - bb.GetRight(), bb.GetTop() - et, eb - bb.GetBottom())
                    if d < minedge_nm:
                        c = trk.GetPosition()
                        add("copper_to_edge", f"copper {max(d,0)/NM:.3f} < {lim['minEdgeClearanceMm']} mm from board edge (bbox approx)", (c.x, c.y))
            except Exception:
                pass

            by_rule = {}
            for v in issues:
                by_rule[v["rule"]] = by_rule.get(v["rule"], 0) + 1
            return {
                "success": True,
                "pass": len(issues) == 0,
                "limits": lim,
                "violationCount": len(issues),
                "byRule": by_rule,
                "violations": issues[:200],
                "note": "Fab-limit check (JLCPCB economy 2-layer defaults). copper_to_edge is a bbox approximation. Run run_drc for the board's own electrical/spacing rules.",
            }
        except Exception as e:
            logger.error(f"run_dfm failed: {e}")
            return {"success": False, "message": "run_dfm failed", "errorDetails": str(e)}

    def set_stackup(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Read (and optionally set) board stackup basics: total thickness and copper
        layer count. Reports the effective outer-layer dielectric height for microstrip
        impedance. NOTE: KiCad's detailed per-dielectric stackup isn't exposed to Python
        (edit that in the GUI); this covers thickness + layer count. Auto-saved if set."""
        try:
            import pcbnew
            if not self.board:
                return {"success": False, "message": "No board is loaded",
                        "errorDetails": "Load or create a board first"}
            ds = self.board.GetDesignSettings()
            changed = []
            if params.get("boardThicknessMm") is not None:
                ds.SetBoardThickness(int(pcbnew.FromMM(float(params["boardThicknessMm"]))))
                changed.append("boardThickness")
            if params.get("copperLayerCount") is not None:
                self.board.SetCopperLayerCount(int(params["copperLayerCount"]))
                changed.append("copperLayerCount")
            thick_mm = ds.GetBoardThickness() / 1e6
            n_cu = self.board.GetCopperLayerCount()
            copper_mm = float(params.get("copperOz", 1.0)) * 0.035
            diel_h = round(max(thick_mm - 2 * copper_mm, 0.0), 3) if n_cu <= 2 else None
            return {
                "success": True, "changed": changed,
                "boardThicknessMm": round(thick_mm, 3), "copperLayerCount": n_cu,
                "outerDielectricHeightMm": diel_h,
                "note": ("Detailed per-layer dielectric stackup isn't exposed to Python (edit in GUI). "
                         "outerDielectricHeightMm feeds calc_impedance for 2-layer microstrip; for >2 "
                         "layers set dielectricHeight explicitly from your fab's stackup."),
            }
        except Exception as e:
            logger.error(f"set_stackup failed: {e}")
            return {"success": False, "message": "set_stackup failed", "errorDetails": str(e)}

    def calc_trace_width(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """IPC-2221 minimum trace width for a target current. Board-independent.
        Approximate — derate for long runs / vias / high ambient."""
        try:
            current = float(params.get("current"))
            temp_rise = float(params.get("tempRise", 10.0))
            copper_oz = float(params.get("copperOz", 1.0))
            layer = params.get("layer", "external")
            k = 0.048 if layer == "external" else 0.024  # IPC-2221 constants
            area_mils2 = (current / (k * (temp_rise ** 0.44))) ** (1.0 / 0.725)
            thickness_mils = copper_oz * 1.378  # 1 oz ≈ 1.378 mils
            width_mils = area_mils2 / thickness_mils
            return {
                "success": True,
                "widthMm": round(width_mils * 0.0254, 4),
                "widthMils": round(width_mils, 2),
                "crossSectionMils2": round(area_mils2, 2),
                "assumptions": {"current_A": current, "tempRise_C": temp_rise,
                                "copper_oz": copper_oz, "layer": layer, "standard": "IPC-2221"},
                "note": "Approximation; derate for long runs, vias, ambient. Use a field solver when critical.",
            }
        except (TypeError, ValueError) as e:
            return {"success": False, "message": "calc_trace_width: bad params",
                    "errorDetails": f"'current' (amps) is required. {e}"}

    def calc_impedance(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Approximate controlled-impedance: single-ended microstrip or stripline,
        plus differential if edge-to-edge ``spacing`` is given. FR4 er≈4.3."""
        try:
            import math as _m
            typ = params.get("type", "microstrip")
            w = float(params.get("traceWidth"))
            h = float(params.get("dielectricHeight"))
            t = float(params.get("traceThickness", 0.035))
            er = float(params.get("er", 4.3))
            if typ == "stripline":
                zo = (60.0 / _m.sqrt(er)) * _m.log(4.0 * h / (0.67 * _m.pi * (0.8 * w + t)))
            else:
                zo = (87.0 / _m.sqrt(er + 1.41)) * _m.log(5.98 * h / (0.8 * w + t))
            out = {"success": True, "type": typ, "singleEndedOhms": round(zo, 2),
                   "assumptions": {"traceWidth_mm": w, "dielectricHeight_mm": h,
                                   "traceThickness_mm": t, "er": er},
                   "note": "Closed-form approximation; use a 2D field solver for tight tolerances."}
            s = params.get("spacing")
            if s is not None:
                s = float(s)
                out["differentialOhms"] = round(2.0 * zo * (1.0 - 0.48 * _m.exp(-0.96 * s / h)), 2)
                out["assumptions"]["spacing_mm"] = s
            return out
        except (TypeError, ValueError) as e:
            return {"success": False, "message": "calc_impedance: bad params",
                    "errorDetails": f"traceWidth & dielectricHeight (mm) required. {e}"}

    def run_drc(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Run Design Rule Check using kicad-cli"""
        import json
        import platform
        import shutil
        import subprocess
        import tempfile

        try:
            if not self.board:
                return {
                    "success": False,
                    "message": "No board is loaded",
                    "errorDetails": "Load or create a board first",
                }

            report_path = params.get("reportPath")
            # Caller-overridable timeout (seconds). Defaults to 600s for big boards
            # but smaller MCP transport budgets (e.g. 120s) can lower it explicitly.
            try:
                timeout_sec = int(params.get("timeoutSec", 600))
            except (TypeError, ValueError):
                timeout_sec = 600
            timeout_sec = max(10, min(timeout_sec, 1800))  # clamp to [10, 1800]

            # Get the board file path
            board_file = self.board.GetFileName()
            if not board_file or not os.path.exists(board_file):
                return {
                    "success": False,
                    "message": "Board file not found",
                    "errorDetails": "Cannot run DRC without a saved board file",
                }

            # Find kicad-cli executable
            kicad_cli = self._find_kicad_cli()
            if not kicad_cli:
                return {
                    "success": False,
                    "message": kicad_cli_not_found_message(),
                }

            # Create temporary JSON output file
            with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
                json_output = tmp.name

            try:
                # Build command
                cmd = [
                    kicad_cli,
                    "pcb",
                    "drc",
                    "--format",
                    "json",
                    "--output",
                    json_output,
                    "--units",
                    "mm",
                    board_file,
                ]

                logger.info(f"Running DRC command (timeout={timeout_sec}s): {' '.join(cmd)}")

                # Run DRC. subprocess.run kills the child on TimeoutExpired.
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                )

                if result.returncode != 0:
                    logger.error(f"DRC command failed: {result.stderr}")
                    return {
                        "success": False,
                        "message": "DRC command failed",
                        "errorDetails": result.stderr,
                    }

                # Read JSON output
                with open(json_output, "r", encoding="utf-8") as f:
                    drc_data = json.load(f)

                # Parse violations from kicad-cli output
                violations = []
                violation_counts: dict[str, int] = {}
                severity_counts = {"error": 0, "warning": 0, "info": 0}

                for violation in drc_data.get("violations", []):
                    vtype = violation.get("type", "unknown")
                    vseverity = violation.get("severity", "error")

                    # Extract location from first item's pos (kicad-cli JSON format)
                    items = violation.get("items", [])
                    loc_x, loc_y = 0, 0
                    if items and "pos" in items[0]:
                        loc_x = items[0]["pos"].get("x", 0)
                        loc_y = items[0]["pos"].get("y", 0)

                    violations.append(
                        {
                            "type": vtype,
                            "severity": vseverity,
                            "message": violation.get("description", ""),
                            "location": {
                                "x": loc_x,
                                "y": loc_y,
                                "unit": "mm",
                            },
                        }
                    )

                    # Count violations by type
                    violation_counts[vtype] = violation_counts.get(vtype, 0) + 1

                    # Count by severity
                    if vseverity in severity_counts:
                        severity_counts[vseverity] += 1

                # Determine where to save the violations file
                board_dir = os.path.dirname(board_file)
                board_name = os.path.splitext(os.path.basename(board_file))[0]
                violations_file = os.path.join(board_dir, f"{board_name}_drc_violations.json")

                # Always save violations to JSON file (for large result sets)
                with open(violations_file, "w", encoding="utf-8") as f:
                    json.dump(
                        {
                            "board": board_file,
                            "timestamp": drc_data.get("date", "unknown"),
                            "total_violations": len(violations),
                            "violation_counts": violation_counts,
                            "severity_counts": severity_counts,
                            "violations": violations,
                        },
                        f,
                        indent=2,
                    )

                # Save text report if requested
                if report_path:
                    report_path = os.path.abspath(os.path.expanduser(report_path))
                    cmd_report = [
                        kicad_cli,
                        "pcb",
                        "drc",
                        "--format",
                        "report",
                        "--output",
                        report_path,
                        "--units",
                        "mm",
                        board_file,
                    ]
                    subprocess.run(cmd_report, capture_output=True, timeout=timeout_sec)

                # Return summary only (not full violations list)
                return {
                    "success": True,
                    "message": f"Found {len(violations)} DRC violations",
                    "summary": {
                        "total": len(violations),
                        "by_severity": severity_counts,
                        "by_type": violation_counts,
                    },
                    "violationsFile": violations_file,
                    "reportPath": report_path if report_path else None,
                }

            finally:
                # Clean up temp JSON file
                if os.path.exists(json_output):
                    os.unlink(json_output)

        except subprocess.TimeoutExpired:
            logger.error(f"DRC command timed out after {timeout_sec}s")
            return {
                "success": False,
                "message": "DRC command timed out",
                "errorDetails": (
                    f"Command took longer than {timeout_sec} seconds; "
                    "raise timeoutSec param for very large boards"
                ),
            }
        except Exception as e:
            logger.error(f"Error running DRC: {str(e)}")
            return {
                "success": False,
                "message": "Failed to run DRC",
                "errorDetails": str(e),
            }

    def _find_kicad_cli(self) -> Optional[str]:
        """Find kicad-cli executable via the centralized resolver.

        Resolution order: $KICAD_CLI override -> next to the running interpreter
        (KiCad's bundled python bin/) -> PATH -> known per-OS install locations.
        """
        return resolve_kicad_cli()

    def get_drc_violations(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get list of DRC violations

        Note: This command internally uses run_drc() which calls kicad-cli.
        The old BOARD.GetDRCMarkers() API was removed in KiCAD 9.0.
        This implementation provides backward compatibility by parsing kicad-cli output.
        """
        import json

        try:
            if not self.board:
                return {
                    "success": False,
                    "message": "No board is loaded",
                    "errorDetails": "Load or create a board first",
                }

            severity = params.get("severity", "all")

            # Run DRC using kicad-cli (this saves violations to JSON file)
            drc_result = self.run_drc({})

            if not drc_result.get("success"):
                return drc_result  # Return the error from run_drc

            # Read violations from the saved JSON file
            violations_file = drc_result.get("violationsFile")
            if not violations_file or not os.path.exists(violations_file):
                return {
                    "success": False,
                    "message": "Violations file not found",
                    "errorDetails": "run_drc did not create violations file",
                }

            # Load violations from file
            with open(violations_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            all_violations = data.get("violations", [])

            # Filter by severity if specified
            if severity != "all":
                filtered_violations = [v for v in all_violations if v.get("severity") == severity]
            else:
                filtered_violations = all_violations

            return {
                "success": True,
                "violations": filtered_violations,
                "violationsFile": violations_file,  # Include file path for reference
            }

        except Exception as e:
            logger.error(f"Error getting DRC violations: {str(e)}")
            return {
                "success": False,
                "message": "Failed to get DRC violations",
                "errorDetails": str(e),
            }
