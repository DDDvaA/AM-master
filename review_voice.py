"""Aggregate explicit per-review judgements, never star-derived sentiment."""
from collections import Counter

from research_reports import COUNTRY_LABELS, is_analyzed_review

TASKS = {
    '供水可靠': ('P0','供水中断、堵塞或断电后不恢复','把永久失效、堵塞可恢复与掉电恢复失败分开。低水位、毛发、水垢及反复断电下验证出水；故障时保留可饮余水。'),
    '易清洗': ('P0','水嘴、泵腔、视窗等死角难清洁','水路可触达拆洗，泵叶轮可维护，附细管刷。记录首次拆洗时间与复装错位，并核验清洗后出水恢复。'),
    '水质与异味': ('P0','黏膜、异味或可见脏污导致拒饮','以毛发/口水负荷验证水路积污和清洗恢复，区分循环过滤与消毒。宠物疾病归因需独立证据。'),
    '材料及出厂洁净': ('P0','锈斑、碎屑、开箱划伤及材质预期不符','核对水接触材料与表面处理，检查锈蚀/颗粒来源及出厂清洁；不凭买家照片断言材料牌号或毒性。'),
    '静音': ('P1','落水声、低水位噪声和启动响声','同时测水泵声、落水声和启停瞬态，覆盖满水到最低工作水位；降低落差、优化导流与共振。'),
    '过滤维护': ('P1','毛堵、滤芯难买、适配不清或费用高','设计可洗毛发预滤、清晰滤芯型号与稳定供货，说明更换频率及年耗材成本，验证堵滤后的溢流路径。'),
    '宠物接受': ('P1','宠物拒饮、受惊或不愿接近水流','分别验证幼猫胡须避让、侧向接近及犬口鼻姿态；渐进启动并保留静水/低流量选择。'),
    '供电模式限制': ('P0','充电失效、电源损坏或无线边界不清','明确无线水泵与电池无线的区别，验证充电口防水、插拔耐久、低电量行为及断电恢复。'),
    '维修与售后': ('P1','退货期后无维修、泵价过高或耗材断供','整机和替换泵分开报价与供货，设置可达售后入口、故障诊断及保修处理记录。'),
    '容量及补水': ('P1','标称容量无法有效使用、满水搬运洒水','分别标总容积、可工作容量、可取用余水，测试满水搬运/加水及不同犬型的实际日补水频次。'),
    '防溅': ('P1','浅盘、低边、堵滤回流造成湿地','犬款优先验证宽深盘/高边与导流，测饮水、毛堵、标线加水与满水搬运，不只放大水箱。'),
    '饮水姿态/口径': ('P1','幼猫胡须受水、犬口鼻撞柱或高度不够','用幼猫与小中大型犬分别验证盘口可达、无碰撞与高度，避免笼统猫犬通用。'),
    '感应响应': ('P1','猫漏触发、人路过误触发或感应模式失效','正面/侧面、幼猫/成猫、多高度接近与人经过测试，保留连续供水降级。'),
    '水位提醒': ('P1','有水却要求补水、灯绿但不出水','提醒与真实流量/可用水位关联，故障灯不能冒充供水状态；对比透明视窗与提醒一致性。'),
    '宣传与配置一致性': ('P1','材质、滤芯数量及运行模式与预期不符','商品页标清整机/滤芯变体、实配数量和模式边界，核对包装BOM与实际件数。'),
    '结构稳固': ('P1','顶盖易开、部件对位难或易被宠物拆开','优化定位与防误装，验证猫拨盖、犬碰撞、满水搬运及反复拆装。'),
    '价格价值': ('P2','价格与实际容量/材质价值不匹配','先解决核心供水、清洗及实际容量，再验证消费者是否为联网与材料增配付费。'),
}


def voice_analysis(report):
    from category_profiles import CRATE_ACTIONS, is_crate_category
    actions=CRATE_ACTIONS if is_crate_category(report.get('category_path','')) else TASKS
    reviewed=[r for r in report['reviews'] if is_analyzed_review(r)]
    evidence_by_id={r['review_id']:r for r in reviewed}

    def ranking(pool, field):
        counts=Counter(theme for r in pool for theme in set(r[field]))
        out=[]
        for theme,count in sorted(counts.items(),key=lambda p:(-p[1],p[0])):
            items=[r for r in pool if theme in r[field]]
            priority,problem,task=actions.get(theme,('P2',theme,'按原文定义场景与验收'))
            representative_review=next((r for r in items if r.get('evidence_by_theme',{}).get(theme)),items[0])
            rep_quote=representative_review.get('evidence_by_theme',{}).get(theme) or representative_review.get('evidence_quote','')
            if rep_quote and ' '.join(rep_quote.split()) not in ' '.join(representative_review['body'].split()):
                raise ValueError('主题代表引文必须存在于原始评论中')
            out.append({'theme':theme,'count':count,'denominator':len(pool),
                'rank':1+sum(n>count for n in counts.values()),'share':count/len(pool) if pool else None,
                'review_ids':[r['review_id'] for r in items], 'query_asins':len({r['asin'] for r in items}),
                'countries':sorted({r['origin'] for r in items}), 'priority':priority,'problem':problem,'task':task,
                'representative_id':representative_review['review_id'],'representative_quote':rep_quote})
        return out

    countries=[]
    for country in report['countries']:
        pool=[r for r in reviewed if r['origin']==country]
        countries.append({'country':country,'label':COUNTRY_LABELS[country],'reviewed':len(pool),
            'query_asins':len({r['asin'] for r in pool}), 'bad':ranking(pool,'bad'),'good':ranking(pool,'good'),
            'stars':dict(Counter(str(r['rating']) for r in pool))})
    pets=[]
    for pet in ['猫','犬','猫犬混养','未明示']:
        pool=[r for r in reviewed if r['pet']==pet]
        pets.append({'pet':pet,'reviewed':len(pool),'bad':ranking(pool,'bad'),'good':ranking(pool,'good')})
    return {'scope':report.get('review_study',{}).get('sample_design') or '只聚合已逐条分析的明确编码，不把主题提及比例当作市场发生率。',
        'analysis_method':'AI逐条阅读原文、保留可精确回查的摘句。未经过外部人工复核。',
        'reviewed':len(reviewed),'reviewed_ids':list(evidence_by_id),
        'bad':ranking(reviewed,'bad'),'good':ranking(reviewed,'good'),'countries':countries,'pets':pets,
        'high_star_with_pain':[r['review_id'] for r in reviewed if r.get('rating') and r['rating']>=4 and r['bad']],
        'low_star_with_value':[r['review_id'] for r in reviewed if r.get('rating') and r['rating']<=2 and r['good']]}
