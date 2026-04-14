#!/usr/bin/env python3
"""
Parse LCEDA .epru file and generate tscircuit TSX source + export script.
Extracts component instances with PAD_NET connections and generates
a schematic declaration with automatic trace routing.
"""

import json
import os
import re
from collections import defaultdict

EPRU_PATH = "epro2_extracted/luckfox_pico_max_wireless.epru"
OUT_TSX_PATH = "src/luckfox_pico_max_wireless.tsx"
OUT_EXPORT_PATH = "scripts/export.ts"


def parse_epru(path: str):
    components = {}          # id -> payload
    attrs = defaultdict(list)  # parentId -> list of attr payloads
    pad_nets = defaultdict(list)  # comp_id -> list of (pin_num, pad_id, net_name)
    parts = {}               # partId -> payload

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts_line = line.split("||")
            if len(parts_line) < 2:
                continue
            try:
                header = json.loads(parts_line[0])
            except json.JSONDecodeError:
                continue
            payload_str = parts_line[1].rstrip("|")
            if not payload_str:
                continue
            try:
                payload = json.loads(payload_str)
            except json.JSONDecodeError:
                continue

            t = header.get("type")
            if t == "COMPONENT":
                components[header["id"]] = payload
            elif t == "ATTR":
                attrs[payload.get("parentId", "")].append(payload)
            elif t == "PAD_NET":
                arr = json.loads(header["id"])
                comp_id, pin_num, pad_id = arr[1], arr[2], arr[3]
                pad_nets[comp_id].append((pin_num, pad_id, payload.get("padNet", "")))
            elif t == "PART":
                parts[header["id"]] = payload

    return components, attrs, pad_nets, parts


def infer_component_type(designator: str, pin_count: int) -> str:
    prefix = ""
    if designator:
        prefix = "".join(ch for ch in designator if ch.isalpha()).upper()

    if prefix in ("C",):
        return "capacitor"
    if prefix in ("R",):
        return "resistor"
    if prefix in ("L",):
        return "inductor"
    if prefix in ("LED",):
        return "led"
    if prefix in ("D",):
        return "diode"
    if prefix in ("X", "Y") and pin_count <= 4:
        return "crystal"
    return "chip"


def infer_footprint(comp_type: str, pin_count: int, footprint_attr: str) -> str:
    if footprint_attr and footprint_attr not in ("", "None", "null"):
        fp = footprint_attr.strip()
        if "0402" in fp:
            return "0402"
        if "0603" in fp:
            return "0603"
        if "0805" in fp:
            return "0805"
        if "1206" in fp:
            return "1206"
        if "SOT-23-3" in fp or "SOT-23_L2.9" in fp:
            return "sot23"
        if "SOT-23-5" in fp:
            return "sot23_5"
        if "SOT-23-6" in fp:
            return "sot23_6"
        if "SOT-563" in fp:
            return "sot563"
        if "SOD" in fp:
            return "sod123"
        if "QFN" in fp.upper():
            return f"qfn{pin_count}"
        if "LQFP" in fp.upper() or "TQFP" in fp.upper():
            return f"tqfp{pin_count}"
        if "TSSOP" in fp.upper():
            return "tssop20"
        if "SOIC" in fp.upper():
            return "soic8"

    if comp_type == "capacitor":
        return "0402"
    if comp_type == "resistor":
        return "0402"
    if comp_type == "inductor":
        return "0402"
    if comp_type == "led":
        return "0603"
    if comp_type == "diode":
        return "sod123"
    if comp_type == "crystal":
        return "hc49"
    if pin_count <= 3:
        return "sot23"
    if pin_count <= 6:
        return "sot23_6"
    if pin_count <= 8:
        return "soic8"
    if pin_count <= 16:
        return "qfn16"
    if pin_count <= 32:
        return "qfn32"
    if pin_count <= 48:
        return "qfn48"
    if pin_count <= 64:
        return "qfp64"
    if pin_count <= 100:
        return "bga100"
    return "bga256"


def infer_value(comp_type: str, value_attr: str) -> str:
    if value_attr and value_attr.strip() and value_attr.strip() not in ("None", "null", "N/A"):
        return value_attr.strip()
    if comp_type == "capacitor":
        return "100nF"
    if comp_type == "resistor":
        return "10k"
    if comp_type == "inductor":
        return "1uH"
    if comp_type == "crystal":
        return "24MHz"
    return ""


def sanitize_net_name(name: str) -> str:
    if not name:
        return ""
    name = name.strip()
    if not name:
        return ""
    safe = re.sub(r"[^a-zA-Z0-9_/]", "_", name)
    safe = safe.lstrip("_")
    if safe and safe[0].isdigit():
        safe = "NET_" + safe
    if not safe:
        safe = "NET"
    return safe


def build_sch_port_arrangement(pin_count: int):
    if pin_count <= 2:
        return None
    half = pin_count // 2
    left = list(range(1, half + 1))
    right = list(range(pin_count, half, -1))
    return {
        "leftSide": {"direction": "top-to-bottom", "pins": left},
        "rightSide": {"direction": "bottom-to-top", "pins": right},
    }


def generate_project(components, attrs, pad_nets, parts):
    active = []
    name_counts = defaultdict(int)
    for cid, pns in pad_nets.items():
        if cid not in components:
            continue
        comp = components[cid]
        comp_attrs = attrs.get(cid, [])
        designator = next((a["value"] for a in comp_attrs if a["key"] == "Designator"), f"X{cid}")
        footprint_attr = next((a["value"] for a in comp_attrs if a["key"] == "Footprint"), "")
        value_attr = next((a["value"] for a in comp_attrs if a["key"] == "Value"), "")
        pin_count = len(pns)
        comp_type = infer_component_type(designator, pin_count)
        footprint = infer_footprint(comp_type, pin_count, footprint_attr)
        value = infer_value(comp_type, value_attr)

        net_by_pin = {}
        for pin_num, pad_id, net_name in pns:
            try:
                pin_int = int(pin_num)
            except ValueError:
                continue
            net_by_pin[pin_int] = net_name

        active.append({
            "id": cid,
            "base_name": designator,
            "type": comp_type,
            "footprint": footprint,
            "value": value,
            "pin_count": pin_count,
            "net_by_pin": net_by_pin,
        })

    # Resolve duplicate names
    name_usage = defaultdict(int)
    for comp in active:
        name_usage[comp["base_name"]] += 1

    seen = defaultdict(int)
    for comp in active:
        base = comp["base_name"]
        seen[base] += 1
        if name_usage[base] > 1:
            comp["name"] = f"{base}_{seen[base]}"
        else:
            comp["name"] = base

    active.sort(key=lambda c: c["name"])

    # Simple grid placement to help the pack solver
    cols = 16
    spacing_x = 12
    spacing_y = 10
    for idx, comp in enumerate(active):
        comp["pcbX"] = f"{(idx % cols) * spacing_x + 6}mm"
        comp["pcbY"] = f"{(idx // cols) * spacing_y + 5}mm"

    board_w = cols * spacing_x + 4
    board_h = ((len(active) + cols - 1) // cols) * spacing_y + 10

    # Generate JSX
    jsx_lines = []
    jsx_lines.append('import type { CommonLayoutProps } from "@tscircuit/props"')
    jsx_lines.append("")
    jsx_lines.append("/**")
    jsx_lines.append(" * Luckfox Pico Max Wireless - Schematic generated from LCEDA .epru")
    jsx_lines.append(" */")
    jsx_lines.append("export const LuckfoxPicoMaxWireless = (props: CommonLayoutProps) => {")
    jsx_lines.append('  return (')
    jsx_lines.append(f'    <board width="{board_w}mm" height="{board_h}mm" autorouter={{null}} {{...props}} >')
    jsx_lines.append("")

    for comp in active:
        name = comp["name"]
        comp_type = comp["type"]
        footprint = comp["footprint"]
        value = comp["value"]
        pcb_x = comp["pcbX"]
        pcb_y = comp["pcbY"]

        if comp_type == "capacitor":
            jsx_lines.append(f'      <capacitor name="{name}" capacitance="{value}" footprint="{footprint}" pcbX="{pcb_x}" pcbY="{pcb_y}" />')
        elif comp_type == "resistor":
            jsx_lines.append(f'      <resistor name="{name}" resistance="{value}" footprint="{footprint}" pcbX="{pcb_x}" pcbY="{pcb_y}" />')
        elif comp_type == "inductor":
            jsx_lines.append(f'      <inductor name="{name}" inductance="{value}" footprint="{footprint}" pcbX="{pcb_x}" pcbY="{pcb_y}" />')
        elif comp_type == "led":
            jsx_lines.append(f'      <led name="{name}" footprint="{footprint}" pcbX="{pcb_x}" pcbY="{pcb_y}" />')
        elif comp_type == "diode":
            jsx_lines.append(f'      <diode name="{name}" footprint="{footprint}" pcbX="{pcb_x}" pcbY="{pcb_y}" />')
        elif comp_type == "crystal":
            jsx_lines.append(f'      <crystal name="{name}" frequency="{value}" footprint="{footprint}" pcbX="{pcb_x}" pcbY="{pcb_y}" />')
        else:
            pin_labels = {f"pin{i}": str(i) for i in comp["net_by_pin"].keys()}
            pin_labels_json = json.dumps(pin_labels, ensure_ascii=False)
            arr = build_sch_port_arrangement(comp["pin_count"])
            if arr and comp["pin_count"] > 2:
                arr_json = json.dumps(arr, ensure_ascii=False)
                jsx_lines.append(f'      <chip')
                jsx_lines.append(f'        name="{name}"')
                jsx_lines.append(f'        footprint="{footprint}"')
                jsx_lines.append(f'        pinLabels={{{pin_labels_json}}}')
                jsx_lines.append(f'        schPortArrangement={{{arr_json}}}')
                jsx_lines.append(f'        pcbX="{pcb_x}" pcbY="{pcb_y}"')
                jsx_lines.append(f'      />')
            else:
                jsx_lines.append(f'      <chip name="{name}" footprint="{footprint}" pinLabels={{{pin_labels_json}}} pcbX="{pcb_x}" pcbY="{pcb_y}" />')

    jsx_lines.append("")

    net_to_pins = defaultdict(list)
    for comp in active:
        name = comp["name"]
        for pin_int, net_name in comp["net_by_pin"].items():
            if not net_name:
                continue
            safe_net = sanitize_net_name(net_name)
            if not safe_net:
                continue
            port = f"{name}.pin{pin_int}"
            net_to_pins[safe_net].append(port)

    for net_name in sorted(net_to_pins.keys()):
        ports = net_to_pins[net_name]
        if len(ports) < 2:
            continue
        jsx_lines.append(f'      {{/* Net: {net_name} */}}')
        for port in ports:
            jsx_lines.append(f'      <trace from="{port}" to="net.{net_name}" />')
        jsx_lines.append("")

    jsx_lines.append('    </board>')
    jsx_lines.append('  )')
    jsx_lines.append('}')

    tsx = "\n".join(jsx_lines)
    return tsx, active, board_w, board_h


def write_export_script(board_w, board_h):
    content = f'''import {{
  Circuit,
  Board,
  Chip,
  Resistor,
  Capacitor,
  Inductor,
  Led,
  Diode,
  Crystal,
  Trace,
}} from "@tscircuit/core"
import {{
  circuitJsonToSchematicSvg,
  circuitJsonToPcbSvg,
}} from "circuit-to-svg"
import fs from "fs"

async function main() {{
  const circuit = new Circuit()
  const board = new Board({{
    width: "{board_w}mm",
    height: "{board_h}mm",
    autorouter: "sequential_trace",
  }})
  circuit.add(board)

  // Components and traces will be added dynamically by importing the generated TSX
  // For programmatic export, we parse the generated TSX via tsci export instead.
  // This script is a fallback placeholder.
}}

main().catch((err) => {{
  console.error(err)
  process.exit(1)
}})
'''
    with open(OUT_EXPORT_PATH, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    print("Parsing .epru ...")
    components, attrs, pad_nets, parts = parse_epru(EPRU_PATH)
    print(f"Components: {len(components)}, Active: {len([c for c in pad_nets if c in components])}")

    tsx, active, board_w, board_h = generate_project(components, attrs, pad_nets, parts)
    os.makedirs(os.path.dirname(OUT_TSX_PATH), exist_ok=True)
    with open(OUT_TSX_PATH, "w", encoding="utf-8") as f:
        f.write(tsx)
    print(f"Wrote {OUT_TSX_PATH} ({len(active)} components)")

    write_export_script(board_w, board_h)
    print(f"Wrote {OUT_EXPORT_PATH}")

    with open("index.tsx", "w", encoding="utf-8") as f:
        f.write('export { LuckfoxPicoMaxWireless as default } from "./src/luckfox_pico_max_wireless"\n')
    print("Updated index.tsx")


if __name__ == "__main__":
    main()
