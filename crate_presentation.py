"""Dog-crate report; keeps unrelated category conclusions out of the UI."""
from collections import Counter
from statistics import median
from research_reports import COUNTRY_LABELS,CURRENCIES
from category_profiles import CRATE_ACTIONS


def presentation(report):
 context=report.get('category_context',{});voice=report.get('voice_analysis',{});sections=[]
 products=report['products'];countries=report['countries'];coverage=report['review_coverage']
 def add(key,title,conclusion,note,headers,rows,widths):
  sections.append({'key':key,'title':title,'conclusion':conclusion,'note':note,'headers':headers,'rows':rows,'widths':widths})
 verdict='谨慎做：先验证门锁、强度、净尺寸与大件履约，避免仅靠同质低价入场'
 add('home','汇报首页',verdict,'当前商品销量周期'+(report.get('source_period')or'未明')+'；数据日期与采集时间逐项披露。',['决策项','数据发现','产品判断','行动与验收','范围限制'],[
  ['开品判断',context.get('verdict_evidence','节点与产品样本尚待核验'),verdict,'同尺寸同结构核算到岸成本、退货与可验证痛点优势','不承诺净利润'],
  ['用户评论',f"原文{coverage['unique']}条；已分析{coverage['coded']}、排除{coverage['excluded']}、待分析{coverage['pending']}",'原文归因决定改进方向','优先安全、门锁、净尺寸、托盘与折叠工况','评论样本不代表故障率'],
 ],[28,90,75,80,70])
 segment_rows=[[COUNTRY_LABELS[s['country']],s['type'],s['count'],s['price_count'],s['median_price'],s['currency']]for s in report['segments']]
 add('structure','02-核心拆分总览','基础金属、重型、软包、家具与硬壳运输笼分开比较','不同结构和尺寸不可直接比价。',['国家','结构','候选数','有报价','中位价','币种'],segment_rows,[14,30,14,14,18,12])
 country_rows=context.get('country_rows',[])
 add('countries','03-国别开品结论','逐国看规模、结构与履约门槛','来源为指定节点样本，未覆盖全市场。',['国家','样本容量/周期','价格与竞争','真实评论证据','开品动作','限制'],country_rows,[14,65,65,65,80,70])
 review_map={r['review_id']:r for r in report['reviews']};pain_rows=[]
 for direction,field in [('不足/约束','bad'),('好评','good')]:
  for t in voice.get(field,[]):
   r=review_map[t['representative_id']]
   pain_rows.append(['五国来源合并',direction,t['rank'],t['theme'],t['count'],t['denominator'],t['representative_quote'],r['summary'],t['task']if field=='bad'else'保留价值并实测持续性',', '.join(t['review_ids'])])
 add('reviews','04-评论痛点与开品动作','门锁、强度、尺寸等结论只依据实际已分析原文',voice.get('scope','评论待抓取与分析'),['来源范围','方向','排序','主题','提及数','分析分母','原文摘句','中文归因','开发任务','评论ID'],pain_rows or [['未取得','','','评论待补',None,None,'','','不从标题推导用户痛点','']],[22,16,12,25,12,14,76,80,80,90])
 market=context.get('market_rows',[])
 add('market','05-市场渠道与大盘','节点Top100样本与全类目容量保持区分','只使用可追溯来源；不把历史样本充当当前全市场。',['国家','月份','样本数量','样本月销量','样本月销额','币种','统计范围','来源'],market,[14,16,16,20,22,12,65,90])
 add('supply','06-工厂供应链与路线','以安全与结构验证筛选供应商','通用工程验证建议和评论支持分别标识。',['优先级','开发方向','验收任务','证据ID','依据'],[[d['priority'],d['title'],d['task'],', '.join(d['review_ids']),d['basis']]for d in report['development']],[14,40,95,80,55])
 brand_rows=[]
 for c in countries:
  pool=[p for p in products if p['country']==c];brands=Counter(p.get('brand')for p in pool if p.get('brand'))
  for b,n in brands.most_common(10):
   prices=[p['price']for p in pool if p.get('brand')==b and p.get('price')is not None]
   brand_rows.append([COUNTRY_LABELS[c],b,n,median(prices)if prices else None,CURRENCIES[c],'商品覆盖数，非销售市占率'])
 add('brands','07-竞品品牌对标','按品牌、结构和净尺寸建立直接竞品组','同一父体变体不重复算销售额。',['国家','品牌','样本商品数','中位报价','币种','范围'],brand_rows,[14,30,18,18,12,65])
 matrix=[['P0','基础金属笼','训练/休息','锁具防误开、净尺寸、托盘和易折叠','同尺寸到岸成本与退货处置可控后试销'],['P1','重型笼','大犬/高破坏场景','框架、焊点、锁具、轮组和防夹','必须有结构试验，不能笼统承诺防逃脱'],['P1','软包笼','已适应笼具犬的出行','拉链/接缝/通风与收纳','不能宣传适用于强啃咬或碰撞防护'],['P2','家具笼','家居摆放','外观、通风、托盘维护和桌面载荷','大件物流、安装和售后成本核准后再扩']]
 add('matrix','08-产品矩阵','先做一至两项可验证的痛点改进，再扩大结构线','不同犬行为和用途分开。',['阶段','产品','场景','核心要求','进入条件'],matrix,[14,26,40,90,90])
 add('images','09-图片口径与场景','图片用于核对结构与用途，强度须实测','每国最多3个代表，完整商品与图片见证据版。',['国家','ASIN','结构','品牌','图片链接','商品链接'],[[COUNTRY_LABELS[c],p['asin'],p['classification']['type'],p.get('brand'),p.get('image_url'),p.get('product_url')]for c in countries for p in[p for p in products if p['country']==c][:3]],[14,22,30,28,80,80])
 add('trace','10-追溯数据索引','报告保留原文、来源及失败记录','历史数据、当前请求与分析日期分别保存。',['模块','日期/周期','来源','状态/范围'],context.get('trace_rows',[])+[['评论分析',report.get('review_study',{}).get('analyzed_at',''),report.get('review_study',{}).get('audit_file',''),voice.get('analysis_method','尚未逐条分析')],[ '证据边界',report['created_at'],'', '\n'.join(report['limitations'])]],[24,32,100,100])
 add('trends','24个月趋势与淡旺季','按同来源、同口径判断趋势，缺失月份保留为空','Top100样本增长不等于全类目增长；月份和样本数变化必须同时核验。',['国家','月份','月销量','月销额','币种','样本数','来源/范围'],context.get('trend_rows',[]),[14,18,20,24,12,18,100])
 conclusions=[]
 for s in sections[1:]:
  facts=[]
  if s['key']=='reviews':facts=[f"{t['theme']} {t['count']}/{t['denominator']}条，涉及{t['query_asins']}个查询ASIN"for t in voice.get('bad',[])[:8]]
  elif s['key']=='countries':facts=['；'.join(str(v)for v in row[:5])for row in s['rows']]
  elif s['key']=='structure':facts=[f"{COUNTRY_LABELS[c]}："+'、'.join(f"{x['type']}{x['count']}个"for x in report['segments']if x['country']==c)for c in countries]
  elif s['key']=='market':facts=['；'.join(str(v)for v in row[:7])for row in s['rows']]
  else:facts=[s['conclusion'],f"本Sheet保留{len(s['rows'])}条明细。"]
  item={'key':s['key'],'sheet':s['title'],'finding':'\n'.join(facts)or'无有效数据，见来源状态','judgement':s['conclusion'],'action':'复核明细证据后执行本页验收任务','limits':s['note']}
  s['data_conclusion']=item;conclusions.append(item)
  for i,fact in enumerate(item['finding'].splitlines()):sections[0]['rows'].append([s['title'],fact,item['judgement']if i==0 else'',item['action']if i==0 else'',item['limits']if i==0 else''])
 return {'template_version':'black-orange-crates-v1','headline':verdict,'sections':sections,'sheet_conclusions':conclusions}
