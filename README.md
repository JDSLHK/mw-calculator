# MWCalculator — 精确分子量计算器

> **Exact Mass Calculator** for LC-MS: single & batch formula parsing, 22 adduct modes, 20+ isotope labels, NIST-accurate masses.

一个面向质谱工作者的高精度分子量计算工具：输入分子式，一键计算精确质量（Exact Mass）与各加合离子 m/z，支持批量处理与 CSV 导出。

![软件界面](docs/screenshot.png)

**不想装 Python？** 前往 [Releases](../../releases/latest) 下载免安装版 `MWCalculator.exe`（Windows）。

## ✨ 特性

- **NIST 权威数据源**：92 种元素的精确原子质量来自 NIST Atomic Weights and Isotopic Compositions，电子质量采用 CODATA 2018 推荐值（0.000548579909 Da）
- **6 位小数精度**：满足高分辨质谱（HRMS）精确质量测定需求
- **22 种内置加合离子模式**：覆盖 ESI+/ESI- 常见模式，支持自定义（如 `[2M+H]+`、`[3M-H]-`）
- **20+ 种同位素标记**：D、T、¹³C、¹⁵N、¹⁸O、³⁴S、³⁷Cl、⁵⁶/⁵⁷Fe……覆盖代谢流分析（MFA）、SILAC、同位素内标定量等场景
- **三种输入方式**：单分子式 / 批量粘贴 / CSV、TXT 文件导入
- **一键导出 CSV**：UTF-8-BOM 编码，Excel 直接打开无乱码
- **零第三方依赖**：纯 Python 标准库（tkinter），clone 即用

## 🚀 快速开始

```bash
git clone https://github.com/JDSLHK/mw-calculator.git
cd mw-calculator
python gui.py
```

- 要求：Python 3.8+（无需安装任何第三方包）
- 平台：Windows / macOS / Linux（GUI 基于 tkinter）

## 🧪 计算精度验证

以下结果与文献/NIST 参考值比对通过：

| 分子式 | 精确质量 (Da) | [M+H]⁺ m/z |
|--------|--------------|------------|
| C6H12O6 | 180.063388 | 181.070665 |
| C8H10N4O2（咖啡因） | 194.080376 | 195.087652 |
| C27H46O（胆固醇） | 386.354866 | 387.362142 |

同位素标记验证：

| 分子式 | 精确质量 (Da) |
|--------|--------------|
| 13C6H12O6 | 186.083517 |
| D7C33H58NO3 | 530.540382 |
| H2(18O) | 20.014810 |
| 6Li2CO3 | 72.014989 |
| 57Fe2O3 | 161.855532 |

## 🔬 内置加合离子模式

**正离子（12 种）**：`[M+H]+` `[M+Na]+` `[M+K]+` `[M+NH4]+` `[M+H-H2O]+` `[M+2H]2+` `[M+3H]3+` `[M+H+Na]2+` `[M+2Na]2+` `[M+Li]+` `[M+Ag]+` `[M]`

**负离子（10 种）**：`[M-H]-` `[M+Cl]-` `[M+Br]-` `[M+HCOO]-` `[M+CH3COO]-` `[M-2H]2-` `[M-3H]3-` `[M+CF3COO]-` `[M+NO3]-` `[M+HSO4]-`

**自定义加合**：支持任意组合，如 `[2M+H]+`（二聚体质子化）、`[3M-H]-`（三聚体去质子化）。

## ⌨️ 同位素写法

- 质量数前缀：`13C6H12O6`、`D7C33H58NO3`
- 括号写法：`C5(13C)H12O6`、`H2(18O)`
- 独立元素：D（氘）、T（氚）

## 📖 适用场景

- LC-MS / HRMS 数据解析：由分子式快速推算目标 m/z
- 代谢组学 / 脂质组学：靶向方法开发中的 m/z 列表生成
- 代谢流分析（MFA）、SILAC、同位素内标设计

## 📄 License

[MIT](LICENSE)

---
数据来源：[NIST Atomic Weights and Isotopic Compositions](https://www.nist.gov/pml/atomic-weights-and-isotopic-compositions-relative-atomic-masses)
