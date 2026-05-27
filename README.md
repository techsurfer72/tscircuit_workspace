# ESP32-C3-SuperMini (tscircuit)

ESP32-C3-SuperMini 开发板模块的 **tscircuit 原理图符号与 2.54mm 排母封装**。

- 板载尺寸：**18.00mm × 22.52mm**
- 排母间距：**2.54mm**（标准 2.54mm 排母/排针）
- 双排间距：**15.24mm**（6 × 2.54mm）
- 引脚总数：**2 × 8 = 16pin**

## 引脚定义

| 左侧引脚（左→右视角从上到下） | 功能 | 右侧引脚（左→右视角从上到下） | 功能 |
| :--- | :--- | :--- | :--- |
| 5V | 电源 5V 输入 | GPIO5 | GPIO5 / A5 / MISO |
| GND | 地 | GPIO6 | GPIO6 / MOSI |
| 3V3 | 3.3V 电源输出 | GPIO7 | GPIO7 / SS |
| GPIO4 | GPIO4 / A4 / SCK | GPIO8 | GPIO8 / SDA |
| GPIO3 | GPIO3 / A3 | GPIO9 | GPIO9 / SCL |
| GPIO2 | GPIO2 / A2 | GPIO10 | GPIO10 |
| GPIO1 | GPIO1 / A1 | GPIO20 | GPIO20 / RX |
| GPIO0 | GPIO0 / A0 | GPIO21 | GPIO21 / TX |

> 注：`3V3` 为 `3.3V` 的 tscircuit 兼容写法（pin label 不支持 `.` 字符）。

## 安装依赖

```bash
bun install
# 或 npm install
```

## 运行与导出

| 命令 | 说明 |
|------|------|
| `bun run build` | **推荐**：一键构建，输出 `dist/`（含 circuit.json / schematic.svg / pcb.svg / 3d.png） |
| `bun run export:all` | 导出 `generated/` 下的原理图 + PCB + JSON |
| `bun run export:sch` | 仅导出原理图 SVG |
| `bun run export:pcb` | 仅导出 PCB SVG |
| `bun run export:json` | 仅导出电路 JSON |
| `bun run export:kicad` | 导出 KiCad 工程压缩包 |
| `bun run typecheck` | TypeScript 类型检查 |

## Web 查看方式

### 1. 本地实时预览（推荐开发用）

```bash
bun run dev
# 或
PATH=$HOME/.bun/bin:$PATH bunx tsci dev index.tsx
```

浏览器打开 **http://localhost:3020**，可实时查看：
- **Schematic** — 原理图符号与引脚排列
- **PCB** — 2D 焊盘与丝印封装
- **3D** — 三维模型预览

代码保存后页面自动刷新，与 Vite/Next.js 开发体验一致。

### 2. 导出后用浏览器直接打开

```bash
bun run build
```

生成文件位于 `dist/index/`：
- `schematic.svg` — 用浏览器直接打开查看原理图
- `pcb.svg` — 用浏览器直接打开查看 PCB 封装
- `3d.png` — 3D 渲染预览图
- `circuit.json` — 标准 CircuitJSON，可导入其他 EDA 工具

### 3. tscircuit.com 在线查看器

将 `dist/index/circuit.json` 的内容粘贴到 [tscircuit.com](https://tscircuit.com) 的 Playground / Registry 中即可在线预览。

### 4. 推送到 tscircuit Registry（可选）

```bash
bunx tsci push
```

推送到 [registry.tscircuit.com](https://registry.tscircuit.com) 后，可在任意浏览器打开个人主页查看、分享或复用该模块。

## 在其它电路中使用

```tsx
import { ESP32C3SuperMini } from "./src/esp32_c3_supermini"

export const MyBoard = () => (
  <board width="50mm" height="40mm">
    <ESP32C3SuperMini pcbX="25mm" pcbY="20mm" />
    {/* 继续添加元件和走线 */}
  </board>
)
```

## 文件结构

```
.
├── src/
│   └── esp32_c3_supermini.tsx   # 模块组件（符号 + 封装）
├── index.tsx                     # 默认导出入口
├── package.json                  # 脚本与依赖
├── tsconfig.json                 # TypeScript 配置
├── tscircuit.config.json         # tscircuit 配置
├── .gitignore                    # Git 忽略规则
└── ref/
    └── pin.md                    # 原始引脚参考文档
```

## 技术细节

- **Footprint**: `dip16_w15.24mm_p2.54mm_id1mm_od1.5mm`
  - DIP16 双排直插封装
  - 行间距 `w=15.24mm`
  - 引脚间距 `p=2.54mm`
  - 通孔孔径 `id=1mm`，焊盘外径 `od=1.5mm`
- **原理图端口排列**: 左右双列，每列 8pin，与实物引脚顺序一致
