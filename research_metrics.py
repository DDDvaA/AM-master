"""Explicit source scopes for monthly SellerSprite supplements."""
import math
import re
from collections import defaultdict


def displayed_number(text):
    text = str(text or '').strip().replace(',', '')
    return float(text) if re.fullmatch(r'\d+(?:\.\d+)?', text) else None


def seller_product(row, snapshot, raw_file=''):
    cells = row.get('cells', [])
    if len(cells) < 13:
        return None
    match = re.search(r'ASIN:\s*([A-Z0-9]{10})', cells[3])
    if not match:
        return None
    parent = re.search(r'父ASIN\s*:\s*([A-Z0-9]{10})', cells[3])
    brand = re.search(r'品牌:\s*([^\n]+)', cells[3])
    child = cells[8].splitlines()[0].strip()
    exact = displayed_number(child)
    lower = re.fullmatch(r'([\d.]+)([KM]?)\+', child, re.I)
    price = cells[10].splitlines()[0].strip()
    symbol = next((s for s in ['€', '£', '$'] if s in price), '')
    expected = {'UK': '£', 'US': '$', 'CA': '$'}.get(snapshot['country'], '€')
    return {'asin': match[1], 'country': snapshot['country'],
            'parent_asin': parent[1] if parent else '',
            'brand': brand[1].strip() if brand else '',
            'parent_units': displayed_number(cells[6].splitlines()[0]),
            'child_units_raw': child, 'units': exact,
            'child_units_lower_bound': float(lower[1]) * {'': 1, 'K': 1000, 'M': 1000000}[lower[2].upper()] if lower else None,
            'display_sales_revenue': cells[7],
            'child_revenue_raw': '\n'.join(cells[8].splitlines()[1:]),
            'reference_price': displayed_number(price.replace(symbol, '').strip()) if symbol == expected else None,
            'source_period': snapshot.get('source_period', ''),
            'sales_source': snapshot.get('url', ''), 'sales_raw_file': raw_file,
            'supplemented_at': snapshot.get('captured_at', ''),
            'sales_basis': '卖家精灵估算；子体精确展示值与下限、父体销量分开；销额展示口径未核准，不入合计'}


def supplement_summaries(products, countries, period):
    output = []
    for country in countries:
        group = [p for p in products if p['country'] == country]
        sales = [p for p in group if p.get('sales_source') and p.get('source_period') == period]
        parents = defaultdict(set)
        for p in sales:
            v = p.get('parent_units')
            if p.get('parent_asin') and isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                parents[p['parent_asin']].add(v)
        clean = {k: next(iter(v)) for k, v in parents.items() if len(v) == 1}
        output.append({'country': country, 'sample': len(group), 'matched_count': len(sales),
                       'sales_coverage': sum(any(p.get(k) is not None for k in ('parent_units', 'units', 'child_units_lower_bound')) for p in sales),
                       'exact_child_count': sum(p.get('units') is not None for p in sales),
                       'bounded_child_count': sum(p.get('child_units_lower_bound') is not None for p in sales),
                       'parent_count': len(clean), 'parent_conflicts': sum(len(v) != 1 for v in parents.values()),
                       'parent_units_deduplicated': sum(clean.values()) if clean else None,
                       'reference_price_count': sum(p.get('reference_price') is not None for p in group),
                       'brand_count': sum(bool(p.get('brand')) for p in group), 'period': period})
    return output


def normalize_market_rows(rows, countries):
    from research_reports import CURRENCIES
    if not isinstance(rows, list) or len(rows) > 10000:
        raise ValueError('节点趋势须为不超过10000条的数组')
    unique = {}
    for row in rows:
        if not isinstance(row, dict) or row.get('country') not in countries or not re.fullmatch(r'\d{4}-(?:0[1-9]|1[0-2])', str(row.get('month', ''))):
            raise ValueError('节点趋势须含国家及YYYY-MM月份')
        if not row.get('node_id') or not row.get('source') or not row.get('scope'):
            raise ValueError('节点趋势须有节点、来源与统计范围')
        if row.get('currency') != CURRENCIES[row['country']]:
            raise ValueError('节点趋势须使用对应国家原币')
        for key in ('units', 'revenue'):
            value = row.get(key)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                raise ValueError('节点销量/销额须为非负数字或空')
        key = (row['country'], str(row['node_id']), row['month'])
        if key in unique and any(unique[key].get(k) != row.get(k) for k in ('units', 'revenue', 'currency')):
            raise ValueError('同国家节点月份存在冲突，请核对来源')
        unique[key] = dict(row)
    result = sorted(unique.values(), key=lambda r: (r['country'], str(r['node_id']), r['month']))
    for row in result:
        y, m = map(int, row['month'].split('-'))
        prior = unique.get((row['country'], str(row['node_id']), f'{y - 1:04d}-{m:02d}'))
        previous = unique.get((row['country'], str(row['node_id']), f'{y if m > 1 else y - 1:04d}-{m - 1 if m > 1 else 12:02d}'))
        for key, base in [('yoy', prior), ('mom', previous)]:
            row[key] = (row['units'] / base['units'] - 1) if base and base.get('units') and row.get('units') is not None and row.get('currency') == base.get('currency') and row['scope'] == base['scope'] else None
    return result


def market_groups(report):
    groups = defaultdict(list)
    for row in report.get('market_trends', []):
        groups[(row['country'], str(row['node_id']))].append(row)
    return [sorted(v, key=lambda r: r['month']) for _, v in sorted(groups.items())]


def market_finding(report):
    from research_reports import COUNTRY_LABELS
    lines = []
    for group in market_groups(report):
        latest = group[-1]
        yoy = f"{latest['yoy']:+.1%}" if latest.get('yoy') is not None else '未取得'
        price = latest['revenue'] / latest['units'] if latest.get('revenue') is not None and latest.get('units') else None
        quote = f"{price:.2f}" if price is not None else '未取得'
        lines.append(f"{COUNTRY_LABELS[latest['country']]}-{latest.get('pet', '')}节点 {latest['month']}：样本月销量{latest.get('units')}，样本月销额{latest.get('revenue')} {latest['currency']}，销量同比{yoy}，销额/销量{quote}；{len(group)}/24个月。")
    return '\n'.join(lines) or '没有有效节点大盘输入。'


def country_judgement(report, country):
    groups = [g for g in market_groups(report) if g[-1]['country'] == country]
    cat = next((g[-1] for g in groups if g[-1].get('pet') == '猫'), None)
    dog = next((g[-1] for g in groups if g[-1].get('pet') == '犬'), None)
    judgement = []
    if cat and cat.get('yoy') is not None:
        if cat['yoy'] >= .1:
            judgement.append(f"猫节点月销量{cat['units']}、同比{cat['yoy']:+.1%}，可列增长试销候选，优先验证可靠性与清洁价值。")
        elif cat['yoy'] < 0:
            judgement.append(f"猫节点月销量{cat['units']}、同比{cat['yoy']:+.1%}，当前不支持普涨判断，需明确替换需求与结构差异，谨慎压货。")
        else:
            judgement.append(f"猫节点月销量{cat['units']}、同比{cat['yoy']:+.1%}，偏成熟竞争，先验证差异与获客成本。")
    if dog and dog.get('yoy') is not None:
        judgement.append(f"犬节点月销量{dog['units']}、同比{dog['yoy']:+.1%}；" + ('绝对量较小，高增速需核对低基数与样本变化，先验证宽深盘、防溅和口水负荷。' if dog['units'] < 10000 else '可作为犬用场景验证候选，重点核验宽深盘、防溅与大负荷供水。'))
    return ''.join(judgement) or '节点需求数据尚不足，先补证再决定试销。'
