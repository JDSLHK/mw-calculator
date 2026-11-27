"""
精确分子量计算核心模块
"""
import re
from typing import Dict, List, Tuple, Optional
from elements import (
    ISOTOPES, ADDUCT_MODES, ADDUCT_MASSES,
    ELECTRON_MASS, get_monoisotopic_mass
)

# 构建所有支持的质量数前缀同位素映射
# 如: 13 -> C, 15 -> N, 18 -> O, 33 -> S, 34 -> S, 37 -> Cl 等
ISOTOPE_MASSNUM_MAP = {}
for elem, isotopes in ISOTOPES.items():
    if elem in ('D', 'T'):
        continue  # D/T 作为独立元素处理
    for mass_num, exact_mass, abundance in isotopes:
        if mass_num not in ISOTOPE_MASSNUM_MAP:
            ISOTOPE_MASSNUM_MAP[mass_num] = []
        ISOTOPE_MASSNUM_MAP[mass_num].append(elem)

# 常见同位素标记质量数（用于快速查找）
COMMON_ISOTOPE_MASSNUMS = sorted(ISOTOPE_MASSNUM_MAP.keys())


def parse_custom_adduct(adduct_str: str) -> Tuple[str, int, str]:
    """
    解析自定义加合模式字符串
    支持格式: [M], [M+H]+, [2M+Na]+, [M-H]-, [M+HCOO]-, [3M+2H]2+, [M+2Na]2+
    返回: (加合物分子式, 电荷数, 描述, n分子数, 符号)
    """
    adduct_str = adduct_str.strip().replace(' ', '')

    # 特殊情况: [M] 或 [nM] — 不加合，中性分子
    simple_pattern = r'^\[(\d*)M\]$'
    simple_match = re.match(simple_pattern, adduct_str)
    if simple_match:
        n_str = simple_match.group(1)
        n = int(n_str) if n_str else 1
        return ('', 0, f"{n}M(中性分子)", n, '+')

    # 匹配模式: [nM+X]z+ 或 [nM-X]z-
    # 示例: [M+H]+, [2M+Na]+, [M-H]-, [3M+2H]2+
    pattern = r'^\[(\d*)M([+-])([^\]]*)\](\d*)([+-])$'
    match = re.match(pattern, adduct_str)

    if not match:
        raise ValueError(f"无法解析加合模式: {adduct_str}，格式应为 [M], [nM+X]z+ 或 [nM-X]z-")

    n_str, sign, adduct_formula, charge_str, charge_sign = match.groups()
    n = int(n_str) if n_str else 1
    charge = int(charge_str) if charge_str else 1

    # 根据电荷符号确定正负
    if charge_sign == '-':
        charge = -charge

    # 构建描述
    desc = f"{n}M"
    if sign == '+':
        desc += f"+{adduct_formula}"
    else:
        desc += f"-{adduct_formula}"
    if abs(charge) > 1:
        desc += f"({abs(charge)}电荷)"
    elif charge > 0:
        desc += "(正离子)"
    else:
        desc += "(负离子)"

    # 验证加合物分子式
    try:
        parse_formula(adduct_formula)
    except ValueError as e:
        raise ValueError(f"加合物分子式错误: {adduct_formula}")

    return (adduct_formula, charge, desc, n, sign)



def parse_formula(formula: str) -> Dict[str, int]:
    """解析分子式为元素计数字典"""
    formula = formula.strip().replace(' ', '')
    if not formula:
        raise ValueError("分子式不能为空")

    # 支持括号嵌套和同位素标记，如 C6H12O6, (CH3)2SO4, 13C6H12O6, D3C4H8
    # 同位素标记格式:
    #   - 质量数+元素符号: 13C, 15N, 18O (必须出现在开头或括号后)
    #   - 别名: D=2H, T=3H (作为普通元素处理，后面可跟数量)
    def parse_group(s: str, start: int) -> Tuple[Dict[str, int], int]:
        counts = {}
        i = start
        while i < len(s):
            if s[i] == '(':
                sub_counts, i = parse_group(s, i + 1)
                # 读取括号后的数字
                num_str = ''
                while i < len(s) and s[i].isdigit():
                    num_str += s[i]
                    i += 1
                multiplier = int(num_str) if num_str else 1
                for elem, cnt in sub_counts.items():
                    counts[elem] = counts.get(elem, 0) + cnt * multiplier
            elif s[i] == ')':
                return counts, i + 1
            elif s[i].isupper():
                elem = s[i]
                i += 1
                if i < len(s) and s[i].islower():
                    elem += s[i]
                    i += 1
                # 读取该元素的数量
                num_str = ''
                while i < len(s) and s[i].isdigit():
                    num_str += s[i]
                    i += 1
                count = int(num_str) if num_str else 1
                counts[elem] = counts.get(elem, 0) + count
            elif s[i].isdigit():
                # 数字出现在这里只可能是同位素标记（如 13C）
                # 因为普通元素数量已经在上面处理
                mass_num_str = ''
                while i < len(s) and s[i].isdigit():
                    mass_num_str += s[i]
                    i += 1
                # 然后读取元素符号
                if i < len(s) and s[i].isupper():
                    elem = s[i]
                    i += 1
                    if i < len(s) and s[i].islower():
                        elem += s[i]
                        i += 1
                    # 读取该元素的数量
                    num_str = ''
                    while i < len(s) and s[i].isdigit():
                        num_str += s[i]
                        i += 1
                    count = int(num_str) if num_str else 1
                    # 用质量数标记的元素键，如 "C[13]"
                    labeled_key = f"{elem}[{mass_num_str}]"
                    counts[labeled_key] = counts.get(labeled_key, 0) + count
                else:
                    raise ValueError(f"分子式格式错误: 位置 {i} 处数字后缺少元素符号")
            else:
                i += 1
        return counts, i

    counts, _ = parse_group(formula, 0)
    if not counts:
        raise ValueError(f"无法解析分子式: {formula}")

    return counts


def formula_to_str(counts: Dict[str, int]) -> str:
    """将元素计数字典转换为标准分子式字符串"""
    # 分离普通元素和同位素标记元素
    normal_elems = {}
    isotope_elems = {}
    for elem, cnt in counts.items():
        if '[' in elem:
            isotope_elems[elem] = cnt
        else:
            normal_elems[elem] = cnt

    # 按 C, H, D, T, 其他元素排序
    order = []
    # 同位素标记元素放最前面
    for elem in sorted(isotope_elems.keys()):
        order.append(elem)
    if 'C' in normal_elems:
        order.append('C')
    if 'H' in normal_elems:
        order.append('H')
    if 'D' in normal_elems:
        order.append('D')
    if 'T' in normal_elems:
        order.append('T')
    for elem in sorted(normal_elems.keys()):
        if elem not in ('C', 'H', 'D', 'T'):
            order.append(elem)

    parts = []
    for elem in order:
        cnt = counts[elem]
        # 同位素标记 C[13] 输出为 13C
        match = re.match(r'^([A-Z][a-z]?)\[(\d+)\]$', elem)
        if match:
            elem_str = f"{match.group(2)}{match.group(1)}"
        else:
            elem_str = elem
        parts.append(f"{elem_str}{cnt if cnt > 1 else ''}")
    return ''.join(parts)


def get_element_mass(element: str) -> float:
    """获取元素的精确质量（支持普通元素和同位素标记如 C[13]）"""
    if element in ISOTOPES:
        return ISOTOPES[element][0][1]

    # 检查同位素标记格式，如 C[13], N[15], O[18]
    match = re.match(r'^([A-Z][a-z]?)\[(\d+)\]$', element)
    if match:
        base_elem, mass_num = match.group(1), int(match.group(2))
        if base_elem in ISOTOPES:
            for mn, exact_mass, abundance in ISOTOPES[base_elem]:
                if mn == mass_num:
                    return exact_mass
        raise ValueError(f"元素 {base_elem} 没有质量数 {mass_num} 的同位素")

    raise ValueError(f"未知元素: {element}")


def calculate_exact_mass(formula: str) -> float:
    """计算分子式的单同位素精确质量"""
    counts = parse_formula(formula)
    mass = 0.0
    for element, count in counts.items():
        mass += get_element_mass(element) * count
    return mass


def calculate_with_adduct(formula: str, adduct_mode: str) -> Dict:
    """计算加合离子模式的精确质量，支持预定义模式和自定义模式"""

    if adduct_mode in ADDUCT_MODES:
        # 使用预定义模式
        adduct_formula, charge, adduct_name = ADDUCT_MODES[adduct_mode]
        n = 1
        sign = '+'
    else:
        # 尝试解析自定义模式
        try:
            adduct_formula, charge, adduct_name, n, sign = parse_custom_adduct(adduct_mode)
        except ValueError as e:
            raise ValueError(f"未知加合模式: {adduct_mode}")

    base_mass = calculate_exact_mass(formula)

    # 特殊情况: [M] 中性分子，不加合
    if charge == 0:
        return {
            'formula': formula,
            'base_mass': base_mass,
            'adduct': adduct_mode,
            'adduct_name': adduct_name,
            'charge': charge,
            'mz': base_mass * n,
            'adduct_formula': '',
            'n_molecules': n,
        }

    # 计算加合物的质量
    adduct_counts = parse_formula(adduct_formula)
    adduct_mass = 0.0
    for elem, cnt in adduct_counts.items():
        adduct_mass += get_element_mass(elem) * cnt

    # 计算 m/z
    # nM: n 个分子
    # 正离子: [nM+X]z+ = (n*M + X - z*e) / z
    # 负离子: [nM-X]z- = (n*M - X + z*e) / z
    total_mass = n * base_mass
    if sign == '+':
        total_mass += adduct_mass
    else:
        total_mass -= adduct_mass

    mz = (total_mass - charge * ELECTRON_MASS) / abs(charge)

    return {
        'formula': formula,
        'base_mass': base_mass,
        'adduct': adduct_mode,
        'adduct_name': adduct_name,
        'charge': charge,
        'mz': mz,
        'adduct_formula': adduct_formula,
        'n_molecules': n,
    }


def calculate_isotope_pattern(formula: str, max_peaks: int = 5) -> List[Tuple[float, float]]:
    """
    计算同位素分布模式
    返回: [(m/z, 相对强度), ...]
    """
    counts = parse_formula(formula)

    # 使用多项式展开计算同位素分布
    # 初始: 只有一个峰在 m=0, 强度=1.0
    pattern = {0.0: 1.0}

    for element, count in counts.items():
        isotopes = ISOTOPES[element]
        # 对该元素的每个原子，更新分布
        for _ in range(count):
            new_pattern = {}
            for mass_shift, intensity in pattern.items():
                for mass_num, exact_mass, abundance in isotopes:
                    # 质量偏移 = 该同位素质量 - 主要同位素质量
                    shift = exact_mass - isotopes[0][1]
                    new_mass = mass_shift + shift
                    new_intensity = intensity * abundance
                    new_pattern[new_mass] = new_pattern.get(new_mass, 0.0) + new_intensity
            pattern = new_pattern

    # 转换为绝对质量并排序
    base_mass = calculate_exact_mass(formula)
    peaks = [(base_mass + shift, intensity) for shift, intensity in pattern.items()]
    peaks.sort(key=lambda x: x[1], reverse=True)

    # 归一化到最大峰为 100%
    max_intensity = peaks[0][1] if peaks else 1.0
    peaks = [(mz, intensity / max_intensity * 100.0) for mz, intensity in peaks]

    # 按 m/z 排序并限制峰数
    peaks.sort(key=lambda x: x[0])
    return peaks[:max_peaks]


def batch_calculate(formulas: List[str], adduct_modes: List[str]) -> List[Dict]:
    """批量计算多个分子式的精确质量"""
    results = []
    for formula in formulas:
        formula = formula.strip()
        if not formula:
            continue
        try:
            for adduct in adduct_modes:
                result = calculate_with_adduct(formula, adduct)
                results.append(result)
        except Exception as e:
            results.append({
                'formula': formula,
                'error': str(e),
            })
    return results


def parse_input_text(text: str) -> List[str]:
    """从多行文本中解析分子式列表"""
    formulas = []
    for line in text.strip().split('\n'):
        line = line.strip()
        if line and not line.startswith('#'):
            # 支持 "Name Formula" 格式，提取分子式部分
            parts = line.split()
            if len(parts) >= 2:
                # 尝试找看起来像分子式的部分（包含大写字母）
                for part in parts:
                    if re.search(r'[A-Z]', part):
                        formulas.append(part)
                        break
            else:
                formulas.append(line)
    return formulas
