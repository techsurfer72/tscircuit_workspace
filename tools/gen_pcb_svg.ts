import { circuitJsonToPcbSvg } from "circuit-to-svg"
import fs from "fs"

const circuitJson = JSON.parse(
  fs.readFileSync("generated/demo/luckfox_pico_max_wireless.circuit.json", "utf-8")
)

const svg = circuitJsonToPcbSvg(circuitJson, { width: 1600, height: 1200 })
fs.writeFileSync("generated/demo/luckfox_pico_max_wireless.pcb.svg", svg)
console.log("Generated PCB SVG")
