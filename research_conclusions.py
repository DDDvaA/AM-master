"""Data-derived conclusions shared by chapter summaries and the first sheet."""
from collections import Counter

from research_reports import COUNTRY_LABELS, CURRENCIES, is_analyzed_review
from research_metrics import market_finding, market_groups, country_judgement


def all_conclusions(report):
    products, reviews = report["products"], report["reviews"]
    summaries = report["summaries"]
    coverage = report["review_coverage"]
    result = []

    def add(key, sheet, finding, judgement, action, limits):
        result.append(dict(key=key, sheet=sheet, finding=finding, judgement=judgement, action=action, limits=limits))

    def topics(country, direction):
        return [r for r in report["rankings"] if r["country"] == country and r["direction"] == direction]

    structure = []
    country_findings = []
    prices = []
    for s in summaries:
        country, count = s["country"], s["sample_count"]
        label = COUNTRY_LABELS[country]
        segments = [x for x in report["segments"] if x["country"] == country]
        segments.sort(key=lambda x: -x["count"])
        structure.append(label + "：" + "、".join(f"{x['type']}{x['count']}个/{count}个" for x in segments))
        negative = topics(country, "不足/约束")
        positive = topics(country, "好评")
        coded = sum(r["origin"] == country and is_analyzed_review(r) for r in reviews)
        rank_text = lambda rows: "、".join(f"{r['theme']} {r['count']}/{r['denominator']}" for r in rows if r["rank"] <= 3) or "暂无合格编码"
        quote = f"{s['median_price']:.2f} {s['currency']}" if s["median_price"] is not None else "未取得"
        country_findings.append(f"{label}：报价中位数{quote}（{s['price_count']}/{count}个有原币报价）；来源国合格评论{coded}条；好评前三位：{rank_text(positive)}；不足前三位：{rank_text(negative)}")
        prices.append(f"{label} {quote}，{s['price_count']}/{count}个")
    add("structure", "02-核心拆分总览", "\n".join(structure), "分型数量反映当前选样结构；据此建立基础循环、无线感应和联网等验证分支，不能据数量宣称畅销。", "分别核验各分型销量、成本与场景，避免把低价循环款和联网款混在同一价格带。", "每国最多100个，BSR优先；分型依据标题，父子体未完全归并。")
    add("countries", "03-国别开品结论", "\n".join(country_findings), "国家之间应分别定义验证任务；当前不足以按市场规模/利润确定优先入场国家。", "按来源国痛点设试用任务；为每国补当月节点销量、品牌压力、配送价格及成本模型。", "小样本的前三位允许同频并列；评论来源国不等于采集站点，报价不等于当地到手价。")
    good, bad = Counter(), Counter()
    eligible = [r for r in reviews if is_analyzed_review(r)]
    for r in eligible:
        good.update(set(r["good"]))
        bad.update(set(r["bad"]))
    themes = lambda c: "、".join(f"{theme}{count}/{len(eligible)}条" for theme, count in c.most_common(5)) or "暂无已编码主题"
    add("reviews", "04-评论痛点与开品动作", f"跨来源国合并的{len(eligible)}条合格样本：好评提及{themes(good)}；不足/约束提及{themes(bad)}。另有{coverage['excluded']}条排除、{coverage['pending']}条待复核。", "购买价值和失败约束应一起保留；高星评论同样可能反映停泵、滤芯或连接问题。", "保留高频价值点；把不足转换为断水、噪声、拆洗、耗材与连接恢复验收项，P0按风险排序。", "多主题可重叠，跨国汇总不代表任何单一国家比例，更不是市场发生率。")
    units = sum(s["units_count"] for s in summaries)
    revenue = sum(s["revenue_count"] for s in summaries)
    add("market", "05-市场渠道与大盘", f"已观察Amazon {len(summaries)}个站点；指定周期有销量记录{units}/{len(products)}，有同币种销额记录{revenue}/{len(products)}。当前没有有效节点大盘输入，其他渠道没有可核验记录。", "当前可做产品定义与竞品观察；市场容量、增长和渠道优先级尚不能下定论。", "补卖家精灵同节点/同月份大盘和24个月趋势，并单独核对其他渠道；样本额保持独立。", "不从BSR反推销量，不混合币种、月份或父子体。")
    supported = [d for d in report["development"] if d["review_ids"]]
    add("supply", "06-工厂供应链与路线", "；".join(f"{d['priority']} {d['title']}：{len(set(d['review_ids']))}条支持评论" for d in report["development"]) or "当前品类没有专项开发项。", f"{len(supported)}个方向有已编码不足证据。工厂能力、量产良率、报价和交期尚未录入，不能写成已有供应链优势。", "样机阶段验证可靠供水/安全、清洁和宠物接受；试产复核装配、漏水、噪声、包装，达标后再放量。", "验收阈值需样机与标准确认；通用工程建议和评论支持方向分别标识。")
    brand_findings = []
    for s in summaries:
        group = [p for p in products if p["country"] == s["country"]]
        brands = Counter(p["brand"] for p in group if p.get("brand"))
        known = sum(brands.values())
        brand_findings.append(f"{s['label']}：明确品牌{known}/{len(group)}个；已覆盖品牌" + ("、".join(f"{k} {v}个" for k, v in brands.most_common(3)) or "未取得"))
    add("brands", "07-竞品品牌对标", "\n".join(brand_findings), "品牌覆盖可用于对标对象筛选；现有品牌样本不能计算市场集中度或销售额Top10。", "仅从品牌栏/官方店铺标识补品牌；销量齐备后以同周期同口径父体去重再计算销售集中度。", "未知品牌不从标题首词猜测；已记录品牌仍受当前样本覆盖限制。")
    differences = "；".join(f"{d['dimension']}：猫侧{d['cat']}；犬侧{d['dog']}" for d in report["pet_differences"])
    add("matrix", "08-产品矩阵", differences or "当前品类没有专项猫狗差异规则。", "猫犬的饮水口、负荷、防溅与接受测试应分支；联网功能应在基础可靠性通过后验证其增量价值。" if differences else "需按本品类场景建立产品矩阵。", "按P0基础可靠性→P1猫犬场景→P2联网边界安排开发；目标价由本地成本、售后和净利模型确定。", "为开发假设，不是物种对照试验；无成本不能承诺利润款。")
    image_count = sum(bool(p.get("image_url")) for p in products)
    add("images", "09-图片口径与场景", f"{len(products)}个商品中{image_count}个保留图片链接；汇报页每国最多3个代表产品，完整列表在软件及证据版。", "可据图片核对盘形、占地、清洗路径与摆放场景；不能据图证明钢材等级、续航、静音和APP性能。", "对代表款补尺寸、部件拆解与实测；将外观证据与功能验证一对一关联ASIN。", "图片链接可能失效；页面与评论可能对应其他变体，复核具体型号。")
    source_count = sum(bool(p.get("raw_file") or p.get("source")) for p in products)
    add("trace", "10-追溯数据索引", f"商品来源字段覆盖{source_count}/{len(products)}；评论{coverage['unique']}条按ID去重；数据日期{report.get('data_as_of') or '逐条见来源'}，生成时间{report['created_at']}；原始选样和后续补充各留时间。", "先复核口径再使用结论；历史抓取不能冒充当日现价或完整销量。", "保持输入快照、补数日志、字段来源与失败原因；更新后保存新分析记录，不覆盖旧报告。", "来源存在不等于口径已验证；查询ASIN不保证真实评论子体。")
    add("trends", "24个月趋势与淡旺季", f"当前{len(summaries)}国均无有效节点24个月序列；页面展示的是24个月待填骨架，销量、销额和增长值为空。", "不能判断增长、淡旺季、异常月份或现在是否适合备货。", "以节点、原币和月份保存授权趋势；有连续同口径数据后计算同比、环比和峰谷，不用商品BSR推算。", "授权失效或账号风险时记录具体阻塞；不以其他宠物类目趋势代替饮水机。")
    add("europe", "欧洲五国", "；".join(x for x in prices if not x.startswith("美国") and not x.startswith("加拿大")), "国别报价分开比较，不合并GBP和EUR。", "将原币展示价与本地配送、税费、优惠及成本核对。", "目前价格样本不是成交加权均价。")
    add("north_america", "北美补充", "；".join(x for x in prices if x.startswith("美国") or x.startswith("加拿大")) or "本次未选北美站点。", "北美样本单列，避免套用欧洲价格与痛点。", "分别核对美国和加拿大的规格、配送成本与评论来源。", "未选国家不输出空泛市场结论。")
    add("pricing", "分型报价", "\n".join(f"{COUNTRY_LABELS[s['country']]} {s['type']}：{s['price_count']}/{s['count']}个有报价，中位数{s['median_price']} {s['currency']}" for s in report["segments"]), "同国家同分型内比较价格；联网/电池/净污分离的标价差异不自动证明溢价或利润。", "确定直接竞品集合后核对容量、附件、优惠、配送与功能有效性。", "报价分布受样本与变体影响，不能用最高价制定目标零售价。")
    features = [f for f in report.get("feature_checks", []) if f["mentioned"]]
    add("features", "功能核验", "；".join(f"{COUNTRY_LABELS[c]}：" + "、".join(f"{f['feature']} {f['mentioned']}/{f['sample']}" for f in features if f["country"] == c) for c in report["countries"]), "这里只确认标题宣称的覆盖情况；未写不等于没有，写了不等于实测达标。", "优先对目标竞品逐项核对说明书、详情与样机，记录证据和缺口。", "标题关键词不能替代像素或性能实测。")
    for key, sheet, finding, judgement, action, limits in [
        ("development", "产品开发", "；".join(d["priority"] + " " + d["title"] for d in report["development"]) or "未配置", "工程风险优先级独立于市场频次。", "把任务落实为验收记录与负责人。", "缺样机实测时只能作为开发方向。"),
        ("pet_differences", "猫狗差异", differences or "无专项规则", "按体型、姿态与负荷拆解需求。", "同机猫犬试用对照，记录失败场景。", "个案不推广为所有猫狗差异。"),
        ("rankings", "评论排序", f"{len(report['rankings'])}条国别方向主题排序；分母为来源国合格编码评论数。", "同频并列，正负主题分开。", "保留评论ID回查原文与编码。", "非随机样本，不代表市场比例。"),
        ("products", "整机竞品", f"{len(products)}个入选商品，{sum(p.get('bsr_rank') is not None for p in products)}个有BSR；国家+ASIN去重。", "按BSR优先、搜索补充形成候选，不等于官方合并BSR榜。", "销量按父子体、月份和来源分开保存。", "父体混入耗材时尤其不能累加父销量。"),
        ("review_evidence", "评论证据", f"{coverage['unique']}条去重评论、{coverage['coded']}条合格编码、{coverage['query_asins']}个查询ASIN。", "覆盖尚窄，不能叫每国BSR100全评论。", "优先补每国高销量产品低星与高星的多页原文。", "不按星级推断原因，不把物流差评算硬件缺陷。"),
        ("excluded", "排除待核", f"保留{len(report['excluded'])}条排除/待核/超上限记录（包含候选级重复可能）。", "滤芯、水泵、重力补水与非目标设备不能拉低整机价格。", "按排除理由复核边界与变体，不静默删除证据。", "记录数不等于去重后的排除商品数。"),
        ("gaps", "证据缺口", f"{len(report['limitations'])}条证据边界；销量、节点趋势、当地到手价及供应商能力仍需逐项核实。", "有缺口必须给补齐路径和结果，不能只有笼统的待补证。", "见补数日志：记录已尝试来源、时间、补齐数量、失败原因和下一步。", "公开资料不能替代用户工厂报价和检测结果。"),
        ("history", "分析记录", f"报告ID {report.get('id') or '待生成'}；数据日期 {report.get('data_as_of') or '逐条来源'}；生成 {report['created_at']}。", "版式重绘与数据更新分别记录。", "补数形成新快照，原记录可回查。", "旧数据不标作今天的新抓取结果。"),
    ]:
        add(key, sheet, finding, judgement, action, limits)
    by_key = {r['key']: r for r in result}
    if report.get('supplement_summary'):
        by_key['market'].update(finding='\n'.join(f"{COUNTRY_LABELS[s['country']]}：{s['period']}授权商品覆盖{s['sales_coverage']}/{s['sample']}；{s['parent_count']}个无冲突父体去重销量{s['parent_units_deduplicated']}；{s['bounded_child_count']}个子体仅有下限，{s['parent_conflicts']}个父体冲突不入合计。" for s in report['supplement_summary']) + '\n' + market_finding(report), judgement='已接入授权节点样本，支持观察国别需求趋势；猫犬节点有交叉且可能含耗材，不合计为全国整机规模。', action='按节点同月同比检验需求，再核对整机边界、本地配送与成本；父体和子体销量保持独立。')
        by_key['pricing']['finding'] += '\n' + '\n'.join(f"{COUNTRY_LABELS[s['country']]}另取得{s['reference_price_count']}/{s['sample']}个{ s['period']}月度参考价，单列保存，未混入上述展示价中位数。" for s in report['supplement_summary'])
        by_key['market']['finding'] = '\n'.join(f"{COUNTRY_LABELS[s['country']]}：{s['period']}授权商品匹配{s.get('matched_count', s['sales_coverage'])}/{s['sample']}；有数值销量{s['sales_coverage']}/{s['sample']}；{s['parent_count']}个无冲突父体去重销量{s['parent_units_deduplicated']}；{s['bounded_child_count']}个子体仅有下限，{s['parent_conflicts']}个父体冲突不入合计。" for s in report['supplement_summary']) + '\n' + market_finding(report)
    if market_groups(report):
        by_key['countries']['finding'] += '\n' + '\n'.join(COUNTRY_LABELS[c] + '开发判断：' + country_judgement(report, c) for c in report['countries'])
        by_key['countries']['judgement'] = '需求增长、成熟竞争和收缩分别制定试销任务；犬节点高增速须同时看绝对量与低基数。未核成本，不给利润承诺。'
        lines = []
        for group in market_groups(report):
            valid = [r for r in group if r.get('units') is not None]
            if not valid:
                continue
            peak, trough = max(valid, key=lambda r:r['units']), min(valid, key=lambda r:r['units'])
            lines.append(f"{COUNTRY_LABELS[group[0]['country']]}-{group[0].get('pet','')}节点{group[0]['node_id']}：{len(valid)}/24个月有销量，观察峰值{peak['month']}（{peak['units']}），谷值{trough['month']}（{trough['units']}）。")
        by_key['trends'].update(finding=market_finding(report) + '\n' + '\n'.join(lines), judgement='以逐月原币样本序列评估增长；观察峰谷需结合两年同月与促销核验，单月峰值不能直接称固定旺季。', action='根据同口径同比和供货周期安排小批试销；核查峰谷是否受新品、促销或样本变化影响。', limits='授权估算，不是平台交易账单；猫犬节点分别展示，不累加。')
    by_key['features']['finding'] = by_key['features']['finding'].replace('；', '\n')
    if report.get('supplement_log'):
        by_key['gaps']['finding'] = '\n'.join(COUNTRY_LABELS[r['country']] + '：' + r['result'] + '；无数值销量' + str(len(r.get('missing_asins',[]))) + '个；无有效报价' + str(len(r.get('missing_price_asins',[]))) + '个。' for r in report['supplement_log'])
        by_key['gaps']['limits'] = '授权查询成功不等于每个字段有值；源页“-”保留为空，不以0替代。新增评论尚未人工复核，排序仍限原已编码样本。'
    voice = report.get('voice_analysis')
    if voice:
        by_key['reviews'].update(
            finding=f"逐条读完{report.get('review_study',{}).get('sample_count')}条原文，{coverage['coded']}条纳入分析、{coverage['excluded']}条排除；{coverage['pending']}条仍待分析。" + '\n核心不足：' + '、'.join(f"{r['theme']}{r['count']}/{r['denominator']}条，涉及{r['query_asins']}个查询ASIN" for r in voice['bad'][:6]) + '\n获认可价值：' + '、'.join(f"{r['theme']}{r['count']}条" for r in voice['good'][:5]),
            judgement='核心开发顺序是可靠供水、可彻底清洗和可维护；静音要同时管泵声、落水声、低水位与启动声。先解决这些，再验证联网溢价。',
            action='每个排序主题回查评论ID、原话与中文解读，按工程严重性而非星级设置验收；详见痛点与动作及评论证据。',
            limits=voice['scope'] + ' ' + voice['analysis_method'])
        by_key['rankings']['limits'] = voice['scope']
        by_key['rankings']['action'] = '按评论ID回查原文摘句、完整正文与中文归因；AI分析和人工编码分别标识。'
        by_key['review_evidence'].update(finding=f"{coverage['unique']}条去重原文；{coverage['coded']}条逐条分析、{coverage['excluded']}条排除、{coverage['pending']}条待分析；每条已分析记录保留原文摘句、来源和分析方式。", judgement='核验评论ID与原始页面正文后归因，排除耗材和户外喷水玩具；不把抓取数量说成分析数量。', limits='原文来自2026-11缓存，2026-12-03核验和分析；今日刷新48个页面未获得新增评论。')
        by_key['gaps']['limits'] = '剩余评论未逐条分析；来源核验存在差异的旧记录保留待核。商品价格/销量缺口仍按补数日志披露。'
        pet_lines=[]
        for group in voice['pets']:
            pet_lines.append(group['pet'] + f"明确使用样本{group['reviewed']}条；主要不足：" + ('、'.join(f"{r['theme']}{r['count']}条" for r in group['bad'][:4]) or '无已分析不足'))
        by_key['pet_differences'].update(finding='\n'.join(pet_lines), judgement='猫侧关注胡须/幼猫可达与低水位供水，犬侧验证盘口/高度、防溅与日常负荷；本次分层目的样本不足以证明物种总体差异。', action='同一原型分别做猫、犬体型对照试用；混养和未明示宠物的评论不硬分到猫或犬。', limits='猫犬分组来自用户原文明示；犬组额外目的抽样，不能横向比较故障率。')
        by_key['matrix'].update(finding=by_key['pet_differences']['finding'], judgement=by_key['pet_differences']['judgement'],action=by_key['pet_differences']['action'],limits=by_key['pet_differences']['limits'])
    return result
