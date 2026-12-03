"""Local, evidence-first research reports. No model calls or inferred sales."""
from __future__ import annotations

import copy
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from statistics import median
from category_profiles import is_crate_category, classify_crate, CRATE_FEATURES, crate_directions


COUNTRY_LABELS = {"UK": "英国", "DE": "德国", "FR": "法国", "IT": "意大利", "ES": "西班牙", "US": "美国", "CA": "加拿大"}
CURRENCIES = {"UK": "GBP", "DE": "EUR", "FR": "EUR", "IT": "EUR", "ES": "EUR", "US": "USD", "CA": "CAD"}
ORIGINS = {"the United Kingdom": "UK", "United Kingdom": "UK", "Germany": "DE", "France": "FR", "Italy": "IT", "Spain": "ES", "the United States": "US", "United States": "US", "Canada": "CA"}
THEMES = {
    "供水可靠": r"pump|no water|stop|pumpe|pompe|bomba|pompa|停泵|断水|不出水",
    "静音": r"quiet|silent|noise|leise|geräusch|silenci|silenz|静音|噪声",
    "易清洗": r"clean|wash|reinigen|nettoy|pulir|limpi|清洗|清洁",
    "感应响应": r"sensor|motion|détect|感应|传感",
    "供电模式限制": r"batter|akku|cord|cable|电池|插电|电线",
    "过滤维护": r"filter|filtr|hair|slime|滤芯|毛发|黏液",
    "水位提醒": r"water level|low water|wasserstand|niveau|水位|缺水|低电量",
    "APP连接及边界": r"\bapp\b|bluetooth|wi.?fi|gateway|网关|蓝牙|远程",
    "容量及补水": r"capacity|litre|liter|refill|容量|补水",
    "防溅": r"splash|spill|éclabous|洒水|溅水",
    "多宠识别": r"multiple cats|multi.cat|which cat|多猫|多宠|识别",
}
FOUNTAIN_FEATURES = {
    "不锈钢": r"stainless|edelstahl|inox|acero inoxidable|不锈钢",
    "易清洗": r"dishwasher|easy.{0,12}clean|easy.{0,12}wash|spülmaschinen|lavastoviglie|易清洗|可拆洗",
    "静音": r"quiet|silent|leise|silenci|silenz|静音",
    "电池供电": r"batter|akku|rechargeable|电池",
    "感应出水": r"sensor|motion|détect|感应",
    "APP联网": r"\bapp\b|wi.?fi|wlan|bluetooth|联网",
    "净污分离": r"waste.?water|clean.{0,12}dirty|净污|污水",
    "缺水提醒": r"low.water.{0,12}(?:alert|alarm|remind)|water.shortage|缺水提醒",
    "水位可视": r"water.level|wasserstand|niveau d.eau|水位可视",
    "防溅": r"splash|spill.proof|防溅",
    "过滤": r"filter|filtr|过滤",
    "高度可调": r"adjustable.height|height.adjustable|höhenverstellbar|高度可调",
}


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def is_fountain_category(category):
    return bool(re.search(r"fountain|饮水|喂水|trinkbrunnen|fontaine|fontanell|bebedero", category, re.I))


def classify_fountain(title):
    text = str(title or "").lower()
    excludes = [
        (r"^replacement pump|^pump for|^fountain pump|^filter pack|^filters? for|^filters? compatible|^cartridge|^cleaning kit|^brush set|^cleaning disc|^copper disc|^wireless filter,\s*\d|^set of \d+.*filters|^\d+ pieces.*filters|^ersatz|^filtri di ricambio", "配件/耗材"),
        (r"heated|heating|thermal|antifreeze|frost.free|加热", "加热水碗"),
        (r"float valve|floating valve|floating ball|livestock|cattle|sheep|auto.fill|self.filling|automatic filling|wall.mounted|接管|浮阀", "接管浮阀补水器"),
        (r"gravity|non.electric|water tower|no electricity|safe and unplugged|fountain bottle|重力", "非电动补水器"),
        (r"garden hose|outside hose|paw.activated|step.on|sprinkler|pedal|pédale|户外踩踏", "户外接管设备"),
        (r"smartwatch|pill dispenser|washing station|splash pad|portable.*bottle|cleaning tube", "非目标产品"),
    ]
    # Included filters are not replacement-filter listings.
    if re.search(r"^.{0,45}(?:\d+[- ]?(?:pack|pcs|pieces|count)).{0,30}(?:replacement filters|filters for)", text):
        return {"status": "excluded", "type": "配件/耗材", "reason": "配件标题"}
    for pattern, label in excludes:
        if re.search(pattern, text):
            return {"status": "excluded", "type": label, "reason": "标题筛选"}
    if not re.search(r"fountain|trinkbrunnen|katzenbrunnen|wasserbrunnen|fontaine|fontana|fontanella|fuente|quiet pump|silent pump|饮水机", text):
        return {"status": "unconfirmed", "type": "待核", "reason": "未见明确循环/饮水机证据"}
    if re.search(r"\bapp\b|wi.?fi|wlan|bluetooth", text):
        kind = "APP/联网智能整机"
    elif re.search(r"waste.?water|clean.*dirty|filterless|filter.free|净污|污水", text):
        kind = "净污分离整机"
    elif re.search(r"batter|akku|cordless|rechargeable|sensor|motion|电池|感应", text):
        kind = "感应/电池整机"
    else:
        kind = "循环饮水整机/智能待核"
    return {"status": "candidate", "type": kind, "reason": "标题初筛，非实物验证"}


def origin_country(review):
    explicit = review.get("review_country") or ""
    if explicit in COUNTRY_LABELS:
        return explicit
    if explicit in ORIGINS:
        return ORIGINS[explicit]
    match = re.search(r"Reviewed in (.*?) on\b", review.get("review_date_text", ""))
    if match:
        return ORIGINS.get(match[1], "未确认")
    return "未确认"


def normalize_review(row, coding):
    rid = str(row.get("review_id") or "").strip()
    body = str(row.get("body") or row.get("review_body") or "")
    human = coding.get(rid)
    if human is not None and not isinstance(human, dict):
        raise ValueError("评论编码必须是对象")
    human = human or {}
    for key in ("good", "bad"):
        if not isinstance(human.get(key, []), list) or not all(isinstance(t, str) for t in human.get(key, [])):
            raise ValueError("评论主题必须是字符串数组")
    method = human.get('method', '人工编码')
    if method not in ('人工编码', 'AI逐条原文分析'):
        raise ValueError('评论编码方式须为人工编码或AI逐条原文分析')
    quote = str(human.get('evidence_quote') or '')
    theme_quotes = human.get('evidence_by_theme', {})
    if not isinstance(theme_quotes, dict) or any(not isinstance(k,str) or not isinstance(v,str) or ' '.join(v.split()) not in ' '.join(body.split()) for k,v in theme_quotes.items()):
        raise ValueError('主题引文须为主题到原文摘句的映射，且摘句必须匹配正文')
    if rid in coding and method == 'AI逐条原文分析' and not human.get('exclude'):
        if not quote.strip() or ' '.join(quote.split()) not in ' '.join(body.split()):
            raise ValueError('AI评论分析必须含可在原文中精确找到的证据摘句')
    return {
        "review_id": rid, "asin": str(row.get("asin") or ""), "origin": origin_country(row),
        "sites": list(dict.fromkeys([str(s) for s in row.get("sites", [])] + [str(row.get("country") or "未确认")])),
        "rating": number(row.get("rating")), "body": body,
        "variant": str(row.get("variant") or "未确认"), "pet": str(human.get("pet") or "未明示"),
        "good": list(dict.fromkeys(human.get("good", []))), "bad": list(dict.fromkeys(human.get("bad", []))),
        "summary": str(human.get("summary") or "尚未人工复核，不按星级推断具体好评/差评原因"),
        "exclude": str(human.get("exclude") or ""), "coding_status": method if rid in coding else "待复核",
        'evidence_quote': quote, 'analysis_method': method if rid in coding else '',
        'evidence_by_theme': theme_quotes,
        'analyzed_at': str(human.get('analyzed_at') or ''), 'provenance_status': str(row.get('provenance_status') or ''),
        'review_date_text': str(row.get('review_date_text') or ''), 'collected_at': str(row.get('collected_at') or ''),
        'body_sha256': str(row.get('body_sha256') or ''),
        "neutral_themes": [name for name, pat in THEMES.items() if re.search(pat, body, re.I)],
        "url": str(row.get("url") or row.get("review_url") or ""),
        "raw_file": str(row.get("source") or ""),
        "verified": bool(row.get("verified_purchase") or row.get("verified")), "vine": bool(row.get("vine")),
    }


def is_analyzed_review(review):
    return review.get('coding_status') in ('人工编码', 'AI逐条原文分析') and not review.get('exclude')


def fountain_directions(reviews, has_products):
    if not has_products:
        return []
    rules = [
        ("P0", "全部", "可靠供水与安全余水", ["供水可靠", "水位提醒"], "低水位、堵转、低电量、断电恢复测试；无泵运行也有可取用余水。"),
        ("P0", "全部", "易清洗、水质与材料安全", ["易清洗", "水质与异味", "材料及出厂洁净"], "拆洗泵腔、水嘴和水位窗，核验黏膜、异味与可见残留；记录清洁时间和复装错误，材料安全另需检测。"),
        ("P0", "电池/插电", "电源充电与掉电恢复", ["供电模式限制", "供水可靠"], "验证充电口进水、插拔寿命、低电量与断电重启；把电源、泵和堵塞故障分开诊断。"),
        ("P1", "全部", "滤芯与替换泵持续可得", ["过滤维护", "维修与售后"], "明确整机/耗材变体、滤芯适配表和年耗材预算，替换泵与小部件单售，验证退货期后维修路径。"),
        ("P1", "猫/小宠", "静音、感应延迟和接受度", ["静音", "感应响应", "宠物接受", "供电模式限制"], "幼猫/侧向接近测试，保留插电恒流；给出渐进适应指引，续航标注运行模式。"),
        ("P1", "犬/多宠", "宽深盘、防溅与真实负荷", ["防溅", "容量及补水", "过滤维护", "饮水姿态/口径"], "按犬口鼻尺寸和肩高测盘口/高度、口水/毛发负荷、日补水、满水搬运和防倾倒，不能只放大猫款水箱。"),
        ("P2", "联网分支", "讲清APP边界", ["APP连接及边界", "多宠识别"], "区分无线水泵/电池、蓝牙/WiFi/网关；不能把出现次数当个体饮水量。"),
    ]
    result = []
    for priority, pet, title, themes, task in rules:
        ids = [r["review_id"] for r in reviews if is_analyzed_review(r) and set(themes).intersection(r["bad"])]
        result.append({"priority": priority, "pet": pet, "title": title, "task": task, "review_ids": ids,
                       "basis": "逐条原文分析支持的验证方向" if ids else "通用工程验证建议，当前样本无已分析不足证据"})
    return result


def build_report(products, reviews, coding, countries, category_path, *, title="", limitations=None, source_period="", preserve_selection=False):
    countries = list(dict.fromkeys(countries))
    if not category_path.strip() or not countries or any(c not in COUNTRY_LABELS for c in countries):
        raise ValueError("需填写准确类目，并选择支持的国家")
    if not isinstance(coding, dict):
        raise ValueError("coding必须是评论ID到人工编码的映射")
    fountain = is_fountain_category(category_path)
    crate = is_crate_category(category_path)
    unique = {}
    excluded = []
    for raw in products:
        if raw.get("country") not in countries:
            continue
        # A live DB report must not pull unrelated or unclassified-category records.
        if raw.get("category_path") and raw["category_path"] != category_path:
            continue
        p = copy.deepcopy(raw)
        asin = str(p.get("asin") or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{10}", asin):
            excluded.append({"country": p["country"], "asin": asin, "title": p.get("title", ""), "reason": "ASIN缺失或无效"})
            continue
        p["asin"] = asin
        if preserve_selection and p.get("selected") is False:
            excluded.append({"country": p["country"], "asin": asin, "title": p.get("title", ""), "reason": "历史快照未入选：" + str(p.get("scope") or "候选超出上限")})
            continue
        memberships = p.get("memberships")
        if memberships is None:
            memberships = {}
        if not isinstance(memberships, dict):
            raise ValueError("memberships须为榜单名到名次的对象")
        ranks = [number(v) for v in memberships.values() if number(v) is not None and v > 0]
        rank = number(p.get("bsr_rank"))
        p["bsr_rank"] = min(ranks) if ranks else (rank if rank and rank > 0 else None)
        p["sample_source"] = "BSR" if p["bsr_rank"] is not None else "搜索/授权补充"
        p["classification"] = classify_fountain(p.get("title")) if fountain else {"status": "candidate", "type": "整机/范围待核", "reason": "当前品类未配置专项分类器"}
        if crate:
            p['classification']=classify_crate(p.get('title'))
        # Preserve the previously reviewed exclusion instead of re-including a known wrong listing.
        if fountain and p.get("scope") and "整机" not in p["scope"]:
            p["classification"] = {"status": "excluded", "type": p["scope"], "reason": "导入报告保留的筛选结果"}
        if fountain and preserve_selection and p.get("scope") and "整机" in p["scope"]:
            p["classification"] = {"status": "candidate", "type": p["scope"], "reason": "保留导入快照已复核整机范围"}
        if p["classification"]["status"] != "candidate":
            excluded.append({"country": p["country"], "asin": asin, "title": p.get("title", ""), "reason": p["classification"]["type"]})
            continue
        if fountain and p.get("scope") and "整机" in p["scope"]:
            p["classification"]["type"] = p["scope"]
        for field in ("price", "units", "revenue", "growth", "rating"):
            p[field] = number(p.get(field))
        p["source_period"] = str(p.get("source_period") or p.get("sales_period") or "")
        key = (p["country"], asin)
        previous = unique.get(key)
        if previous is None or (p["bsr_rank"] or float("inf")) < (previous["bsr_rank"] or float("inf")):
            unique[key] = p
    selected = []
    summaries = []
    for country in countries:
        pool = sorted([p for p in unique.values() if p["country"] == country], key=lambda p: (p["bsr_rank"] is None, p["bsr_rank"] or 0))
        group = pool[:100]
        selected.extend(group)
        for p in pool[100:]:
            excluded.append({"country": country, "asin": p["asin"], "title": p.get("title", ""), "reason": "候选超出每国100个上限"})
        prices = [p["price"] for p in group if p["price"] is not None and p.get("currency") == CURRENCIES[country]]
        periods = sorted({p["source_period"] for p in group if p["source_period"] and (p["units"] is not None or p["revenue"] is not None)})
        # Never sum mixed/unknown periods or call a selected sample the total market.
        sales = [p for p in group if source_period and p["source_period"] == source_period]
        units = [p["units"] for p in sales if p["units"] is not None]
        revenues = [p["revenue"] for p in sales if p["revenue"] is not None and p.get("currency") == CURRENCIES[country]]
        summaries.append({"country": country, "label": COUNTRY_LABELS[country], "sample_count": len(group),
                          "bsr_count": sum(p["bsr_rank"] is not None for p in group), "price_count": len(prices),
                          "median_price": median(prices) if prices else None, "currency": CURRENCIES[country],
                          "types": dict(Counter(p["classification"]["type"] for p in group)),
                          "units_count": len(units), "revenue_count": len(revenues), "source_period": source_period,
                          "sample_units": sum(units) if units else None, "sample_revenue": sum(revenues) if revenues else None,
                          "observed_sales_periods": periods, "sales_unperiodized": sum((p["units"] is not None or p["revenue"] is not None) and not p["source_period"] for p in group)})
    product_keys = {(p["country"], p["asin"]) for p in selected}
    review_map = {}
    for raw in reviews:
        if not str(raw.get("review_id") or "").strip():
            continue
        sites = set(raw.get("sites") or []) | {raw.get("country")}
        excluded_evidence = isinstance(coding.get(str(raw.get('review_id')or'')),dict) and coding[str(raw.get('review_id')or'')].get('exclude')
        if not any((site, str(raw.get("asin") or "").upper()) in product_keys for site in sites) and not excluded_evidence:
            continue
        r = normalize_review(raw, coding)
        old = review_map.get(r["review_id"])
        if old:
            old["sites"] = list(dict.fromkeys(old["sites"] + r["sites"]))
            if old["origin"] != r["origin"]:
                old["origin"] = "未确认"
                old["exclude"] = "跨站同ID评价来源国家不一致，需复核"
            if old["body"] != r["body"]:
                old["exclude"] = "跨站同ID正文不一致，需复核后再统计"
            continue
        review_map[r["review_id"]] = r
    review_rows = list(review_map.values())
    rankings = []
    for country in countries:
        pool = [r for r in review_rows if r["origin"] == country and is_analyzed_review(r)]
        for direction, field in (("好评", "good"), ("不足/约束", "bad")):
            topics = defaultdict(list)
            for r in pool:
                for theme in r[field]:
                    topics[theme].append(r["review_id"])
            for theme, ids in sorted(topics.items(), key=lambda t: (-len(t[1]), t[0])):
                rankings.append({"country": country, "direction": direction, "theme": theme,
                                 "rank": 1 + sum(len(other) > len(ids) for other in topics.values()),
                                 "count": len(ids), "denominator": len(pool), "share": len(ids) / len(pool), "review_ids": ids})
    segments = []
    for summary in summaries:
        country = summary["country"]
        for kind in summary["types"]:
            group = [p for p in selected if p["country"] == country and p["classification"]["type"] == kind]
            prices = [p["price"] for p in group if p["price"] is not None and p.get("currency") == CURRENCIES[country]]
            segments.append({"country": country, "type": kind, "count": len(group), "price_count": len(prices), "currency": CURRENCIES[country], "min_price": min(prices) if prices else None, "median_price": median(prices) if prices else None, "max_price": max(prices) if prices else None})
    gaps = ["每国BSR优先、再补充至最多100个；候选和标题宣称不是实物验证，父子变体尚未完全归并。",
            "没有本地配送与税费核验的报价只作展示参考；高售价不等于高利润。",
            "销量仅按明确来源周期汇总样本值；不从BSR推算销量，不混币种，不将样本销售额叫市场容量。",
            "评论按ID全局去重；评价来源国家不等于采集站点。无来源国保留未确认，不分配到站点国家。",
            "好评/不足排序只纳入逐条分析原文的记录；AI分析需保留原文摘句并单独标识，不伪称人工；星级不决定具体褒贬。",
            "不足包含约束和愿望，不全是硬件缺陷；商品页可见评论不等于BSR100历史全评论。"]
    gaps.extend(str(x) for x in (limitations or []))
    feature_checks = []
    if fountain or crate:
        for country in countries:
            group = [p for p in selected if p["country"] == country]
            for feature, pattern in (CRATE_FEATURES if crate else FOUNTAIN_FEATURES).items():
                evidence = [p["asin"] for p in group if re.search(pattern, str(p.get("title") or ""), re.I)]
                feature_checks.append({"country": country, "feature": feature, "mentioned": len(evidence), "sample": len(group), "unverified": len(group) - len(evidence), "asins": evidence, "basis": "仅标题宣称；未提及留待核验，不代表没有"})
    return {"schema_version": 1, "title": title or category_path + " 产品分析", "category_path": category_path,
            "countries": countries, "created_at": datetime.now(timezone.utc).isoformat(), "source_period": source_period,
            "summaries": summaries, "segments": segments, "feature_checks": feature_checks, "products": selected, "excluded": excluded,
            "reviews": review_rows, "rankings": rankings, "development": crate_directions(review_rows, selected) if crate else fountain_directions(review_rows, bool(selected)) if fountain else [],
            "pet_differences": [
                {"dimension": "接受与出水", "cat": "小体型/侧向接近、低延迟感应、可选恒流、渐进适应", "dog": "按口鼻尺寸和饮水姿态验证深度与高度", "basis": "开发验证方向，非物种对照实验结论"},
                {"dimension": "结构与负荷", "cat": "防拆盘、防拨翻，清洗死角与滤芯黏液", "dog": "宽深盘、防溅、毛发/口水负荷、满水搬运", "basis": "容量需实际日补水测试，不能按宠数机械放大"},
                {"dimension": "智能边界", "cat": "多猫未识别个体时不能报单猫饮水量", "dog": "猫狗混养同样不能分摊总消耗量", "basis": "出现次数不等于饮水体积；需量测与识别验证"},
            ] if fountain and selected else [], "limitations": list(dict.fromkeys(gaps)),
            "review_coverage": {"unique": len(review_rows), "coded": sum(is_analyzed_review(r) for r in review_rows), "human_coded": sum(r['coding_status']=='人工编码' and not r['exclude'] for r in review_rows), "ai_analyzed": sum(r['coding_status']=='AI逐条原文分析' and not r['exclude'] for r in review_rows), "pending": sum(r["coding_status"] == "待复核" for r in review_rows), "excluded": sum(bool(r["exclude"]) for r in review_rows), "query_asins": len({r["asin"] for r in review_rows})}}
