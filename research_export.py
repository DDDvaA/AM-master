"""Portable report export using AM master's existing spreadsheet dependency."""
import re
import math
import unicodedata

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from research_reports import COUNTRY_LABELS
from research_presentation import presentation


def safe_cell(value):
    if not isinstance(value, str):
        return value
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", value)[:32766]
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def populate_research_workbook(book, report, view="full"):
    if view not in ("brief", "full"):
        raise ValueError("报告视图须为brief或full")
    if len(book.worksheets) == 1 and book.active.max_row == 1 and book.active["A1"].value is None:
        book.remove(book.active)

    def table(name, headers, rows, widths, note, conclusion=""):
        ws = book.create_sheet(name)
        ws.sheet_view.showGridLines = False
        for rownum, text, size, color, fill in [(1, conclusion or report["title"] + " " + name, 18, "FFFFFF", "202124"), (2, note, 10, "3C4043", "FFF1E8"), (4, name, 12, "FFFFFF", "202124")]:
            ws.merge_cells(start_row=rownum, start_column=1, end_row=rownum, end_column=len(headers))
            cell = ws.cell(rownum, 1, safe_cell(text))
            cell.font = Font(name="Microsoft YaHei", size=size, bold=rownum != 2, italic=rownum == 2, color=color)
            cell.fill = PatternFill("solid", fgColor=fill)
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.row_dimensions[rownum].height = 60 if rownum == 1 else 48 if rownum == 2 else 28
        ws.row_dimensions[3].height = 14
        for i, h in enumerate(headers, 1):
            cell = ws.cell(5, i, h)
            cell.font = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="F26B21")
            cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left")
        ws.row_dimensions[5].height = 32
        for rownum, row in enumerate(rows, 6):
            line_count = 1
            for colnum, value in enumerate(row, 1):
                cell = ws.cell(rownum, colnum, safe_cell(value))
                cell.font = Font(name="Microsoft YaHei", size=10, color="3C4043")
                cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="right" if isinstance(value, (int, float)) else "left")
                cell.border = Border(bottom=Side(style="thin", color="DADCE0"))
                if rownum % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor="F5F6F7")
                if isinstance(value, float):
                    cell.number_format = "0.00"
                if isinstance(value, str):
                    width = widths[colnum - 1] if colnum <= len(widths) else 30
                    line_count = max(line_count, sum(max(1, math.ceil(sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in line) / max(5, width - 2))) for line in value.splitlines() or [""]))
                    if headers[colnum - 1] in ("可做程度", "状态", "结论边界", "依据性质"):
                        negative = any(word in value for word in ("停止", "不通过", "淘汰"))
                        caution = any(word in value for word in ("待", "缺", "未", "不作", "候选", "建议"))
                        cell.fill = PatternFill("solid", fgColor="FCE8E6" if negative else "FEF7E0" if caution else "E6F4EA")
                        cell.font = Font(name="Microsoft YaHei", size=10, color="D93025" if negative else "795B16" if caution else "188038")
            ws.row_dimensions[rownum].height = min(409, max(48, line_count * 15 + 10))
        for i, width in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        ws.freeze_panes = "C6" if len(headers) > 8 else "A6"
        ws.auto_filter.ref = f"A5:{get_column_letter(len(headers))}{max(5, ws.max_row)}"
        return ws

    for section in presentation(report)["sections"]:
        ws = table(section["title"], section["headers"], section["rows"], section["widths"], section["note"], section["conclusion"])
        finding = section.get('data_conclusion')
        if finding:
            ws.cell(4, 1, safe_cell(section['title'] + '｜判断：' + finding['judgement'] + ' 行动：' + finding['action']))
            ws.row_dimensions[4].height = 50
    if view == "brief":
        return

    def summary(markets):
        return [[COUNTRY_LABELS[s["country"]], s["sample_count"], s["bsr_count"], s["price_count"], s["median_price"], s["currency"], s["source_period"], s["units_count"], s["sample_units"], s["revenue_count"], s["sample_revenue"], s["sales_unperiodized"]] for s in report["summaries"] if s["country"] in markets]

    sh = ["国家", "整机候选", "BSR入选", "有原币报价", "报价中位数", "币种", "销量周期", "有销量样本", "样本销量合计", "有销额样本", "样本销售额合计", "销量周期未明样本"]
    note = "BSR优先、搜索补充至每国最多100个。未知销量留空，样本不是市场总量；现价/配送/税费口径见证据缺口。"
    table("欧洲五国", sh, summary(["UK", "DE", "FR", "IT", "ES"]), [12, 14, 14, 16, 16, 10, 16, 16, 20, 16, 22, 22], note)
    table("北美补充", sh, summary(["US", "CA"]), [12, 14, 14, 16, 16, 10, 16, 16, 20, 16, 22, 22], note)
    table("分型报价", ["国家", "分型", "候选数", "报价数", "最低价", "中位数", "最高价", "币种"],
          [[COUNTRY_LABELS[r["country"]], r["type"], r["count"], r["price_count"], r["min_price"], r["median_price"], r["max_price"], r["currency"]] for r in report["segments"]], [12, 34, 14, 14, 16, 16, 16, 12], "不同币种不合并。分型以标题初筛为主，联网/电池/净污分离可能重叠，不代表实测能力。")
    table("功能核验", ["国家", "功能", "标题提及", "样本数", "未核验", "证据ASIN", "口径"],
          [[COUNTRY_LABELS[r["country"]], r["feature"], r["mentioned"], r["sample"], r["unverified"], ", ".join(r["asins"]), r["basis"]] for r in report.get("feature_checks", [])], [12, 24, 14, 14, 14, 100, 65], "仅统计标题中的功能宣称，不将未提及当缺失，也不代表功能有效性已实测。")
    table("产品开发", ["优先级", "适用对象", "开发方向", "任务与验证", "证据ID", "判断性质"],
          [[r["priority"], r["pet"], r["title"], r["task"], ", ".join(r["review_ids"]), r["basis"]] for r in report["development"]], [12, 18, 32, 78, 65, 50], "风险优先的验证顺序，不是市场差评频率排名；无对应评论时明确标记通用建议。")
    table("猫狗差异", ["维度", "猫方向", "犬方向", "依据与边界"],
          [[r["dimension"], r["cat"], r["dog"], r["basis"]] for r in report["pet_differences"]], [22, 64, 64, 70], "按场景拆解产品，不是物种对照试验，不将个案当普遍规律。")
    ranking = table("评论排序", ["评价来源国", "方向", "样本排序", "主题", "提及数", "合格分母", "样本提及比例", "评论ID"],
                    [[COUNTRY_LABELS[r["country"]], r["direction"], r["rank"], r["theme"], r["count"], r["denominator"], r["share"], ", ".join(r["review_ids"])] for r in report["rankings"]], [14, 18, 14, 28, 12, 14, 18, 90], "只统计逐条原文分析；AI与人工方式逐条标识。评论ID去重、按来源国归属，同频并列。分层目的样本，比例不是市场发生率。")
    for row in ranking.iter_rows(min_row=6, min_col=7, max_col=7):
        row[0].number_format = "0.0%"
    table("整机竞品", ["国家", "ASIN", "BSR选样名次", "标题", "分型", "价格", "币种", "月销量", "月销额", "销量周期", "取样来源", "采集时间", "商品链接", "图片链接", "价格口径", "原始证据"],
          [[COUNTRY_LABELS[p["country"]], p["asin"], p["bsr_rank"], p.get("title"), p["classification"]["type"], p["price"], p.get("currency"), p["units"], p["revenue"], p["source_period"], p["sample_source"], p.get("captured_at") or p.get("source_date"), p.get("product_url"), p.get("image_url"), p.get("price_status", "配送/税费未独立核验"), p.get("raw_file") or p.get("source")] for p in report["products"]], [12, 18, 18, 80, 32, 14, 10, 16, 18, 16, 20, 28, 55, 55, 60, 70], "名次保留选样口径，猫/狗两榜最小名次不是官方合并榜。标题未提及不等于没有该功能。")
    table("评论证据", ["评价来源国", "采集站点", "查询ASIN", "评论ID", "星级", "宠物", "页面变体", "状态/排除", "人工解读", "好评主题", "不足/约束", "原文", "在线来源", "本地快照"],
          [[COUNTRY_LABELS.get(r["origin"], r["origin"]), "/".join(r["sites"]), r["asin"], r["review_id"], r["rating"], r["pet"], r["variant"], r["exclude"] or r["coding_status"], r["summary"], "/".join(r["good"]), "/".join(r["bad"]), r["body"], r["url"], r["raw_file"]] for r in report["reviews"]], [16, 18, 18, 24, 10, 18, 38, 44, 85, 45, 45, 100, 55, 70], "星级与具体褒贬分离；查询ASIN不保证是评论实际子体。未复核评论不自动参与好评/不足排序。")
    table("排除待核", ["国家", "ASIN", "标题", "原因"], [[COUNTRY_LABELS.get(p["country"], p["country"]), p["asin"], p["title"], p["reason"]] for p in report["excluded"]], [12, 18, 100, 50], "保留配件、非目标产品、待核和超100个上限项，防止把它们计入整机报价。")
    table("证据缺口", ["项目", "内容"], [["报告生成时间", report["created_at"]], ["输入数据日期", report.get("data_as_of") or "原始来源时间见商品/评论"], ["评论覆盖", str(report["review_coverage"])], *[["证据边界", text] for text in report["limitations"]]], [30, 130], "保留缺口，不以0替代缺失，不称全量尽调。")
    table("分析记录", ["任务ID", "报告", "类目", "国家", "生成时间", "模式"], [[report["id"], report["title"], report["category_path"], "/".join(report["countries"]), report["created_at"], report["mode"]]], [40, 55, 60, 32, 32, 45], "独立快照保存在本机数据库；后续同步不改写这次报告，重新生成创建新记录。")
    # Append explicit monthly fields without replacing the original price/source columns.
    ws = book['整机竞品']
    columns = [('明确品牌', 'brand'), ('父ASIN', 'parent_asin'), ('父体月销量（不可逐行累加）', 'parent_units'), ('子体销量原始显示', 'child_units_raw'), ('子体销量下限', 'child_units_lower_bound'), ('月度参考价', 'reference_price'), ('参考价月份', 'reference_price_period'), ('授权销量来源', 'sales_source'), ('授权原始文件', 'sales_raw_file')]
    for colnum, (header, field) in enumerate(columns, 17):
        ws.cell(5, colnum, header)
        ws.cell(5, colnum).font = Font(name='Microsoft YaHei', bold=True, color='FFFFFF')
        ws.cell(5, colnum).fill = PatternFill('solid', fgColor='F26B21')
        ws.cell(5, colnum).alignment = Alignment(wrap_text=True)
        ws.column_dimensions[get_column_letter(colnum)].width = 65 if 'source' in field or 'file' in field else 28
        for rownum, product in enumerate(report['products'], 6):
            cell = ws.cell(rownum, colnum, safe_cell(product.get(field)))
            cell.alignment = Alignment(wrap_text=True, vertical='top')
            cell.font = Font(name='Microsoft YaHei', size=10, color='3C4043')
            if field == 'reference_price' and product.get(field) is not None:
                from research_reports import CURRENCIES
                cell.number_format = '0.00 "' + CURRENCIES[product['country']] + '"'
    ws.auto_filter.ref = f'A5:Y{ws.max_row}'
    for merged in list(ws.merged_cells.ranges):
        if merged.min_row in (1,2,4):
            ws.unmerge_cells(str(merged))
            ws.merge_cells(start_row=merged.min_row, start_column=1, end_row=merged.max_row, end_column=25)
    metrics = {s['country']: s for s in report.get('supplement_summary', [])}
    for sheet, markets in [('欧洲五国', ['UK','DE','FR','IT','ES']), ('北美补充', ['US','CA'])]:
        ws = book[sheet]
        extra = [('授权匹配商品', 'matched_count'), ('有数值销量商品', 'sales_coverage'), ('无冲突父体数', 'parent_count'), ('父体去重销量（可能含耗材）', 'parent_units_deduplicated'), ('子体下限商品数', 'bounded_child_count'), ('月度参考价覆盖', 'reference_price_count')]
        for colnum, (header, key) in enumerate(extra, 13):
            ws.cell(5, colnum, header)
            ws.cell(5, colnum).font = Font(name='Microsoft YaHei',bold=True,color='FFFFFF')
            ws.cell(5, colnum).fill = PatternFill('solid',fgColor='F26B21')
            ws.cell(5, colnum).alignment = Alignment(wrap_text=True)
            ws.column_dimensions[get_column_letter(colnum)].width = 28
            for rownum, summary in enumerate([s for s in report['summaries'] if s['country'] in markets],6):
                ws.cell(rownum,colnum,metrics.get(summary['country'],{}).get(key))
        ws.auto_filter.ref = f'A5:R{ws.max_row}'
    gaps = book['证据缺口']
    for log in report.get('supplement_log', []):
        gaps.append(['补数结果 ' + log['country'], safe_cell(str(log))])
    ws=book['评论证据']
    extra=[('原文证据摘句','evidence_quote'),('分析方式','analysis_method'),('分析日期','analyzed_at'),('来源核验','provenance_status'),('评论日期原文','review_date_text'),('采集日期','collected_at'),('正文SHA256','body_sha256')]
    for colnum,(header,key) in enumerate(extra,15):
        ws.cell(5,colnum,header)
        ws.cell(5,colnum).font=Font(name='Microsoft YaHei',bold=True,color='FFFFFF')
        ws.cell(5,colnum).fill=PatternFill('solid',fgColor='F26B21')
        ws.cell(5,colnum).alignment=Alignment(wrap_text=True)
        ws.column_dimensions[get_column_letter(colnum)].width=76 if key=='evidence_quote' else 38
        for rownum,r in enumerate(report['reviews'],6):
            cell=ws.cell(rownum,colnum,safe_cell(r.get(key)))
            cell.alignment=Alignment(wrap_text=True,vertical='top')
            cell.font=Font(name='Microsoft YaHei',size=10,color='3C4043')
    ws.auto_filter.ref=f'A5:U{ws.max_row}'
    if report.get('review_study'):
        gaps.append(['评论分析设计',safe_cell(str(report['review_study']))])
