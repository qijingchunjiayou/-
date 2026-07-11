#!/usr/bin/env python3
"""生成 Unicode → GBK 映射查找表（C数组格式）"""

def gen_gbk_table():
    """遍历所有合法GBK双字节码，建立 Unicode→GBK 反向映射"""
    table = {}  # unicode_codepoint -> gbk_16bit

    for hi in range(0x81, 0xFF):
        for lo in range(0x40, 0xFF):
            if lo == 0x7F:
                continue
            try:
                b = bytes([hi, lo])
                u = b.decode('gbk')
                cp = ord(u)
                if cp not in table:
                    table[cp] = (hi << 8) | lo
            except (UnicodeDecodeError, UnicodeEncodeError):
                pass

    # 按 Unicode 码点排序
    sorted_items = sorted(table.items(), key=lambda x: x[0])
    return sorted_items

def write_c_array(items, filepath):
    """写出 C 数组"""
    # 分成两个并行数组以节省空间：unicode[] (uint16_t) 和 gbk[] (uint16_t)
    unicodes = [cp for cp, gb in items]
    gbks = [gb for cp, gb in items]
    count = len(items)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write('// 自动生成的 Unicode→GBK 映射表 ({} 条记录)\n'.format(count))
        f.write('// 由 gen_gbk_table.py 生成，请勿手动编辑\n\n')
        f.write('#pragma once\n\n')
        f.write('#include <stdint.h>\n\n')
        f.write('#define GBK_TABLE_SIZE {}\n\n'.format(count))

        # Unicode 数组
        f.write('static const uint16_t g_gbk_unicode[GBK_TABLE_SIZE] = {\n    ')
        line_len = 0
        for i, cp in enumerate(unicodes):
            s = '0x{:04X}, '.format(cp)
            if line_len > 80:
                f.write('\n    ')
                line_len = 0
            f.write(s)
            line_len += len(s)
        f.write('\n};\n\n')

        # GBK 数组
        f.write('static const uint16_t g_gbk_code[GBK_TABLE_SIZE] = {\n    ')
        line_len = 0
        for i, gb in enumerate(gbks):
            s = '0x{:04X}, '.format(gb)
            if line_len > 80:
                f.write('\n    ')
                line_len = 0
            f.write(s)
            line_len += len(s)
        f.write('\n};\n')

    print(f'已生成 {count} 条映射记录 → {filepath}')

if __name__ == '__main__':
    items = gen_gbk_table()
    out = __file__.replace('.py', '.h')
    write_c_array(items, out)
    # 统计：CJK范围
    cjk = sum(1 for cp, _ in items if 0x4E00 <= cp <= 0x9FFF)
    ascii_range = sum(1 for cp, _ in items if cp < 0x80)
    other = len(items) - cjk - ascii_range
    print(f'  CJK: {cjk}, ASCII: {ascii_range}, 其他: {other}')
