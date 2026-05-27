import type { CommonLayoutProps } from "@tscircuit/props"

/**
 * ESP32-C3-SuperMini Module
 *
 * - Board size: 18.00mm × 22.52mm
 * - Pin header pitch: 2.54mm
 * - Row spacing: 15.24mm (6 × 2.54mm)
 * - 2×8 pin female header (16 pins total)
 *
 * Pinout (left side top→bottom): 5V, GND, 3.3V, GPIO4, GPIO3, GPIO2, GPIO1, GPIO0
 * Pinout (right side top→bottom): GPIO5, GPIO6, GPIO7, GPIO8, GPIO9, GPIO10, GPIO20, GPIO21
 */
export const ESP32C3SuperMini = (props: CommonLayoutProps) => {
  return (
    <chip
      name="U1"
      manufacturerPartNumber="ESP32-C3-SuperMini"
      footprint="dip16_w15.24mm_p2.54mm_id1mm_od1.5mm"
      pinLabels={{
        pin1: "5V",
        pin2: "GND",
        pin3: "3V3",
        pin4: "GPIO4",
        pin5: "GPIO3",
        pin6: "GPIO2",
        pin7: "GPIO1",
        pin8: "GPIO0",
        pin9: "GPIO21",
        pin10: "GPIO20",
        pin11: "GPIO10",
        pin12: "GPIO9",
        pin13: "GPIO8",
        pin14: "GPIO7",
        pin15: "GPIO6",
        pin16: "GPIO5",
      }}
      schPortArrangement={{
        leftSide: {
          direction: "top-to-bottom",
          pins: [1, 2, 3, 4, 5, 6, 7, 8],
        },
        rightSide: {
          direction: "top-to-bottom",
          pins: [16, 15, 14, 13, 12, 11, 10, 9],
        },
      }}
      {...props}
    />
  )
}
