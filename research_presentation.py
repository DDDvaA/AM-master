"""Shared eleven-section presentation for the UI and workbook exports."""
from collections import defaultdict
from datetime import datetime
from statistics import median

from research_reports import COUNTRY_LABELS, CURRENCIES, is_analyzed_review
from research_conclusions import all_conclusions
from research_metrics import market_groups, country_judgement

TEMPLATE_VERSION = "black-orange-11-v2-complete-conclusions"


def presentation(report):
    from category_profiles import is_crate_category
    if is_crate_category(report['category_path']):
        from crate_presentation import presentation as crate_presentation
        return crate_presentation(report)
    countries = report["countries"]
    products = report["products"]
    summaries = report["summaries"]
    reviews = report["reviews"]
    coverage = report["review_coverage"]
    period = report.get("source_period") or "未指定"
    sections = []

    def add(key, title, conclusion, note, headers, rows, widths):
        sections.append(dict(key=key, title=title, conclusion=conclusion, note=note,
                             headers=headers, rows=rows, widths=widths))

    def label(country):
        return COUNTRY_LABELS.get(country, country)

    def advice(country):
        summary = next(s for s in summaries if s["country"] == country)
        coded = sum(r["origin"] == country and is_analyzed_review(r) for r in reviews)
        gaps = ["节点大盘与24个月趋势未接入", "当地到手价及净利未核验"]
        if summary["units_count"] < summary["sample_count"]:
            gaps.append("当月样本销量不完整")
        if not coded:
            gaps.append("缺少本国合格编码评论")
        return coded, "；".join(gaps)

    verdict = "暂不作入场推荐：先补齐大盘、趋势与利润核算，再开展小样验证"
    add("home", "汇报首页", verdict,
        f"数据日期 {report.get('data_as_of') or '见逐条来源'}；生成时间 {report['created_at']}；样本与节点大盘严格区分。",
        ["决策项", "已有证据", "产品经理判断 / 下一步"], [
            ["产品边界", report["category_path"], "标题初筛整机，保留配件排除；父子变体归并尚不完整"],
            ["覆盖范围", "、".join(label(c) for c in countries), "欧洲五国与北美单列，不合并币种"],
            ["商品与评论", f"{len(products)}个商品；{coverage['unique']}条评论；{coverage['coded']}条合格编码；{coverage['query_asins']}个查询ASIN", "仅为当前样本，不代表BSR100全量历史评论"],
            ["当前入场结论", "缺少节点大盘、完整24个月趋势与成本利润验证", verdict],
            ["开发先后", "；".join(d["priority"] + " " + d["title"] for d in report["development"]), "风险优先的工程验证顺序，不是市场机会排名"],
            ["进入条件", "销量与价格周期对齐、当地配送报价、合规/质量/售后及单位经济模型", "补齐后逐国评审，禁止用高售价代替高利润"],
            ["停止条件", "供水/安全等核心可靠性未通过；贡献利润不成立；证据无法支持需求", "不进入放量；记录失败原因与整改结果"],
        ], [24, 77, 86])

    split_rows = []
    for segment in report["segments"]:
        group = [p for p in products if p["country"] == segment["country"] and p["classification"]["type"] == segment["type"]]
        eligible = [p for p in group if report.get("source_period") and p.get("source_period") == report["source_period"]]
        units = [p["units"] for p in eligible if p["units"] is not None]
        revenues = [p["revenue"] for p in eligible if p["revenue"] is not None and p.get("currency") == segment["currency"]]
        split_rows.append([label(segment["country"]), segment["type"], segment["count"], sum(units) if units else None,
                           sum(revenues) if revenues else None, segment["price_count"], segment["median_price"], segment["currency"], "标题宣称，需实测功能及场景"])
    add("structure", "02-核心拆分总览", "按国家拆分结构、价格与功能，样本销量不可替代市场容量",
        f"销量月份 {period}；未取得数据留空，样本销售额不计算节点市场份额。",
        ["国家", "结构 / 功能分型", "样本数", "同月样本销量", "同月样本销额", "有报价", "报价中位数", "币种", "开发边界"], split_rows,
        [12, 33, 12, 18, 20, 12, 18, 10, 52])

    country_rows = []
    for s in summaries:
        coded, gaps = advice(s["country"])
        country_rows.append([label(s["country"]), "欧洲" if s["country"] in ["UK", "DE", "FR", "IT", "ES"] else "北美补充",
                             "待补证，不作入场推荐", s["sample_count"], s["bsr_count"], s["median_price"], s["currency"], coded,
                             gaps, "补齐节点大盘/趋势/当地成本，再做小样验证"])
    add("countries", "03-国别开品结论", "逐国决策；当前证据不足以给任何国家确定性入场推荐",
        "沿用飞书五国判断结构，按实际选择扩展至七国；报价是展示中位数。",
        ["国家", "区域", "可做程度", "样本", "BSR", "报价中位数", "币种", "合格编码评论", "缺失证据 / 理由", "下一步"], country_rows,
        [12, 16, 30, 10, 10, 17, 10, 16, 72, 62])

    actions = {"供水可靠": "低水位、堵转与断电恢复验证", "水位提醒": "低水位/低电量提醒与余水验证", "易清洗": "拆洗时间、死角和复装测试",
               "过滤维护": "毛发/黏液负荷测试及耗材更换规则", "静音": "夜间与低水位噪声测试", "感应响应": "幼宠、侧向靠近及误触发测试",
               "供电模式限制": "说明插电/电池模式边界并核验续航", "APP连接及边界": "连接恢复与功能宣传核验", "防溅": "犬口鼻尺寸、防溅及防倾倒测试"}
    review_map = {r["review_id"]: r for r in reviews}
    pain_rows = []
    for r in report["rankings"]:
        evidence = review_map[r["review_ids"][0]]
        pain_rows.append([label(r["country"]), r["direction"], r["rank"], r["theme"], r["count"], r["denominator"],
                          f"{r['share']:.1%}", evidence["summary"], actions.get(r["theme"], "按原文明确使用场景，转为可验收需求") if r["direction"] != "好评" else "保留价值点并验证稳定性", ", ".join(r["review_ids"])])
    if not pain_rows:
        pain_rows = [["未取得", "待复核", None, "暂无合格编码主题", None, None, "", "星级不能推断具体好评/不足", "补充原文与人工编码", ""]]
    add("reviews", "04-评论痛点与开品动作", "从真实评论归因到可验收动作，频次排序与工程优先级分别呈现",
        "来源国家归属、评论ID去重；样本比例不是市场发生率。原文与完整ID见证据版。",
        ["来源国", "方向", "排序", "主题", "提及数", "分母", "比例", "解读（非原文）", "产品动作", "证据ID"], pain_rows,
        [12, 16, 10, 24, 10, 10, 12, 70, 65, 65])

    add("market", "05-市场渠道与大盘", "Amazon竞品样本可支持产品观察；大盘容量、增长与其他渠道待补证",
        "禁止以Top100样本总额充当类目总额；未验证平台覆盖不等于当地全渠道。",
        ["国家", "已观察平台", "节点月销售额", "节点同比", "24个月覆盖", "样本销量合计", "样本销额合计", "月份 / 币种", "待补证"],
        [[label(s["country"]), "Amazon", None, None, "0/24（未接入）", s["sample_units"], s["sample_revenue"], period + " / " + s["currency"], "SellerSprite节点大盘、渠道与趋势"] for s in summaries],
        [12, 20, 20, 18, 25, 20, 22, 25, 62])

    route_rows = [[d["priority"], d["title"], d["task"], "待填供应商、负责人及验收阈值", "样机验证→小批试产→复盘放量", d["basis"], ", ".join(d["review_ids"])] for d in report["development"]]
    if not route_rows:
        route_rows = [["待定义", "当前品类未配置开发规则", "根据真实评论形成验收项", "供应商未录入", "样机→试产→复盘", "通用流程建议", ""]]
    add("supply", "06-工厂供应链与路线", "把痛点转成工厂验收任务，供应商能力需要实际验证",
        "这里只提出验证路线，不表示已取得工厂能力、成本或量产证明。",
        ["优先级", "必须能力", "验证任务", "缺失条件", "阶段路线", "依据性质", "评论ID"], route_rows,
        [12, 32, 88, 55, 44, 50, 65])

    brand_rows = []
    for country in countries:
        group = [p for p in products if p["country"] == country]
        brands = defaultdict(list)
        for p in group:
            if str(p.get("brand") or "").strip():
                brands[str(p["brand"]).strip()].append(p)
        for brand, items in sorted(brands.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:10]:
            prices = [p["price"] for p in items if p["price"] is not None and p.get("currency") == CURRENCIES[country]]
            brand_rows.append([label(country), brand, len(items), median(prices) if prices else None, CURRENCIES[country],
                               items[0]["asin"], "样本商品数排序，非销售额Top10；品牌未独立核验"])
        if not brands:
            brand_rows.append([label(country), "品牌信息未取得", None, None, CURRENCIES[country], "", "不从标题猜测品牌，不计算品牌集中度"])
    add("brands", "07-竞品品牌对标", "品牌对标须有可核验品牌与销售证据，不能把样本覆盖率叫市场份额",
        "本页最多展示每国10个已填品牌；无品牌来源时明确留缺。",
        ["国家", "来源品牌", "样本商品数", "报价中位数", "币种", "参考ASIN", "口径 / 限制"], brand_rows,
        [12, 28, 17, 18, 10, 20, 85])

    matrix = [[d["priority"], d["pet"], d["title"], "适用国家待逐国验证", "价格与成本待核", d["task"], "开发验证候选，不作利润承诺"] for d in report["development"]]
    matrix += [["场景差异", "猫 / 犬", d["dimension"], "跨国共用前需验证", "待核", "猫：" + d["cat"] + "；犬：" + d["dog"], d["basis"]] for d in report["pet_differences"]]
    if not matrix:
        matrix = [["待定义", "当前品类", "暂无专项产品矩阵", "国家待核", "待核", "补充产品规格与场景", "不套用其他品类结论"]]
    add("matrix", "08-产品矩阵", "先验证基础可靠性，再评估场景分支与智能溢价",
        "配置与优先级来自当前专项规则；不把开发建议描述为已证实市场机会。",
        ["阶段", "宠物 / 场景", "产品方向", "目标国家", "目标价", "配置与验收", "结论边界"], matrix,
        [16, 24, 34, 35, 24, 100, 68])

    examples = []
    for country in countries:
        for p in [p for p in products if p["country"] == country][:3]:
            examples.append([label(country), p["asin"], p["classification"]["type"], p["price"], p.get("currency"), p.get("title"), p.get("image_url"), p.get("product_url"), "BSR优先展示；图片是外观证据，不证明功能"])
    add("images", "09-图片口径与场景", "代表产品用于外观与场景复核，图片不证明功能有效性",
        "每国最多3个代表商品；完整600个等实际样本与图片链接见完整证据版。界面可直接展示图片。",
        ["国家", "ASIN", "分型", "报价", "币种", "标题 / 场景宣称", "图片链接", "商品链接", "选择口径"], examples,
        [12, 20, 33, 14, 10, 80, 60, 60, 50])

    trace_rows = [["分析记录", report["created_at"], report.get("data_as_of") or "见原始记录", report.get("id") or "", "独立快照", "保留生成时间、输入与结论"]]
    for country in countries:
        group = [p for p in products if p["country"] == country]
        sources = list(dict.fromkeys(str(p.get("raw_file") or p.get("source") or "未记录") for p in group))
        trace_rows.append([label(country) + "商品证据", report["created_at"], period, "；".join(sources[:3]), f"{len(group)}个入选样本", "完整来源逐条见证据版；此处仅列示例"])
    trace_rows += [["证据缺口", report["created_at"], "", "", "待补证", gap] for gap in report["limitations"]]
    add("trace", "10-追溯数据索引", "从结论返回样本、评论ID与原始快照，不隐藏缺口",
        "汇报版不放完整评论和原始数据；完整证据版可追溯所有明细。",
        ["对象", "记录时间", "数据周期", "来源 / ID", "状态", "限制 / 复核动作"], trace_rows,
        [28, 30, 24, 105, 28, 100])

    try:
        anchor = datetime.fromisoformat((report.get("data_as_of") or report["created_at"])[:10])
    except ValueError:
        anchor = datetime.fromisoformat(report["created_at"])
    end = anchor.year * 12 + anchor.month - 2  # Last complete month; current partial month excluded.
    months = [f"{index // 12:04d}-{index % 12 + 1:02d}" for index in range(end - 23, end + 1)]
    add("trends", "24个月趋势与淡旺季", "趋势数据尚未接入，不能判断增长、旺季或淡季",
        f"按数据日期的上个完整月回溯24个月（{months[0]}至{months[-1]}）；月份是待填骨架，不是已抓取数据。",
        ["国家", "月份", "节点销量", "节点销售额", "币种", "同比", "环比", "状态"],
        [[label(country), month, None, None, CURRENCIES[country], None, None, "未接入节点趋势，不推算"] for country in countries for month in months],
        [12, 18, 18, 22, 10, 16, 16, 55])
    voice=report.get('voice_analysis')
    if voice:
        section=next(s for s in sections if s['key']=='reviews')
        section.update(conclusion='真实原文指向供水可靠、可清洗、可维护；每个主题都有评论证据',note=voice['scope'] + ' ' + voice['analysis_method'],
            headers=['来源国','方向','排序','核心主题','提及数','分析分母','样本提及比例','原文摘句','中文归因','产品动作','评论ID / 原始链接'],widths=[12,16,10,24,10,12,16,76,76,80,75])
        section['rows']=[]
        from review_voice import TASKS
        for direction,field in [('不足/约束','bad'),('好评','good')]:
            for rank in voice[field]:
                item=next(r for r in reviews if r['review_id']==rank['representative_id'])
                section['rows'].append(['跨国分析样本',direction,rank['rank'],rank['theme'],rank['count'],rank['denominator'],f"{rank['share']:.1%}",rank['representative_quote'],f"涉及{rank['query_asins']}个查询ASIN；" + item['summary'],rank['task'] if field=='bad' else '保留已认可价值，验证长期一致性',', '.join(rank['review_ids'])+'\n'+item['url']])
        for rank in report['rankings']:
            item=next(r for r in reviews if r['review_id']==rank['review_ids'][0])
            section['rows'].append([label(rank['country']),rank['direction'],rank['rank'],rank['theme'],rank['count'],rank['denominator'],f"{rank['share']:.1%}",item.get('evidence_quote'),item['summary'],TASKS.get(rank['theme'],('','','原文定义场景'))[2] if rank['direction']!='好评' else '保留用户已认可价值，并通过真实工况验证持续稳定', ', '.join(rank['review_ids'])+'\n'+item['url']])
        sections[0]['rows'][2]=['商品与评论',f"{len(products)}个商品、{coverage['unique']}条评论原文；已分析{coverage['coded']}条、排除{coverage['excluded']}条、其余{coverage['pending']}条待分析",'原文采集日期2026-11，2026-12-03核验与AI逐条分析；并非今天新增全量评论']
    conclusions = all_conclusions(report)
    by_key = {item["key"]: item for item in conclusions}
    groups = market_groups(report)
    if groups:
        verdict = "开发先验证可靠供水与易清洗，再做猫犬场景分支；国别需求趋势已补充，放量仍需本地净利验证"
        sections[0]['conclusion'] = verdict
        sections[0]['rows'][3] = ['当前入场结论', f"已接入{len(groups)}个饮水机节点逐月样本；成本、本地到手价仍待核", verdict]
        market = next(s for s in sections if s['key'] == 'market')
        market.update(conclusion='按国家与猫犬节点分别评估需求；节点样本估算不等于全市场整机交易', headers=['国家 / 节点', '月度周期', '节点样本销量', '节点样本销额', '币种', '销量同比', '销量环比', '有效月份', '范围与来源'], widths=[30,16,20,24,10,16,16,16,100])
        market['rows'] = [[label(g[-1]['country']) + ' / ' + g[-1].get('pet','') + ' ' + g[-1]['node_id'], g[-1]['month'], g[-1]['units'], g[-1]['revenue'], g[-1]['currency'], f"{g[-1]['yoy']:.1%}" if g[-1].get('yoy') is not None else None, f"{g[-1]['mom']:.1%}" if g[-1].get('mom') is not None else None, f"{sum(r.get('units') is not None for r in g)}/24", g[-1]['node_path'] + '；' + g[-1]['scope']] for g in groups]
        trends = next(s for s in sections if s['key'] == 'trends')
        trends.update(conclusion='逐月趋势与同比已接入；峰谷是观察结果，固定旺季需复核', note='猫犬节点分别展示；同比、环比由同国家、同节点、同范围的月销量计算。缺月留空，拒绝把24个月合计写作单月。')
        trends['headers'][0] = '国家 / 猫犬节点'
        trends['widths'][0] = 35
        trends['rows'] = [[label(r['country']) + ' / ' + r.get('pet','') + ' ' + r['node_id'], r['month'], r['units'], r['revenue'], r['currency'], f"{r['yoy']:.1%}" if r.get('yoy') is not None else None, f"{r['mom']:.1%}" if r.get('mom') is not None else None, '授权节点样本估算；' + r['scope']] for g in groups for r in g]
        country_section = next(s for s in sections if s['key'] == 'countries')
        for row, summary in zip(country_section['rows'], summaries):
            count = sum(g[-1]['country'] == summary['country'] for g in groups)
            if count:
                row[8] = f"已补{count}个节点逐月趋势；当地到手价、成本利润与完整评论仍需验证"
                row[2] = '需求已观察，待净利与可靠性验证'
                row[9] = country_judgement(report, summary['country'])
        trace = next(s for s in sections if s['key'] == 'trace')
        trace['rows'] += [['补数日志', log.get('captured_at'), log.get('period'), log.get('source'), log.get('result'), '缺失ASIN：' + ', '.join(log.get('missing_asins', [])) + '；' + log.get('remaining_reason','')] for log in report.get('supplement_log', [])]
        trace['rows'] += [['节点原始证据', g[-1].get('captured_at'), g[-1]['month'], g[-1]['source'], g[-1]['node_path'], g[-1].get('raw_file','')] for g in groups]
    home = sections[0]
    home["headers"] = ["对应Sheet / 决策项", "数据发现", "产品经理判断", "行动 / 验收", "证据范围与限制"]
    home["widths"] = [30, 95, 75, 80, 75]
    home["rows"] = [[row[0], row[1], row[2], "", ""] for row in home["rows"]]
    for item in conclusions:
        for index, finding in enumerate(item["finding"].splitlines()):
            home["rows"].append([item["sheet"], finding, item["judgement"] if index == 0 else "同该Sheet判断", item["action"] if index == 0 else "同该Sheet行动", item["limits"] if index == 0 else "同该Sheet限制"])
    for section in sections[1:]:
        finding = by_key[section["key"]]
        section["data_conclusion"] = finding
    return {"template_version": TEMPLATE_VERSION, "headline": verdict, "sections": sections, "sheet_conclusions": conclusions}
