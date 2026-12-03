"""Category boundaries and engineering tasks; reusable evidence pipeline is shared."""
import re

CRATE_NODES={'UK':'13154160031','DE':'13358015031','FR':'2036790031','IT':'13370418031','ES':'13442354031'}
CRATE_ACTIONS={
 '安全与夹伤':('P0','锐边、夹爪、夹颈等风险','核验焊点/毛刺、门缝/栏距、折叠铰链、托盘边缘与犬体型，记录风险情境并制定实测阈值。'),
 '结构与抗变形':('P0','框架、焊点或网丝强度不足','区分安静训练犬与冲撞/啃咬场景；按犬体重和力学工况测试门、网片与连接件。'),
 '门锁与逃脱':('P0','门栓难锁、易拨开或门体错位','复核多点门锁、防误开、开关阻力和多次折叠后的对位；不宣传未经验证的防逃脱。'),
 '尺寸与适配':('P1','标称外尺寸不等于犬可用空间','同时标内部净尺寸、门口尺寸及折叠尺寸，按犬站立/转身/躺卧姿态选码，不能仅按体重。'),
 '折叠与组装':('P1','展开卡手、难组装或收纳体积大','新手计时展开/折叠，验证卡扣防误装、夹手和运输后变形。'),
 '托盘与清洁':('P1','托盘薄、开裂、漏液或抽拉困难','核验托盘承载、尿液接触、抽拉止挡及边缘密封；验证拆洗与配件可得。'),
 '噪声与晃动':('P1','金属碰撞、门体晃动影响居住','测试犬转身/站起的撞击声，采用可拆耐咬缓冲，不能用易吞小件降噪。'),
 '耐久与表面':('P1','掉漆、生锈或咬损','复核涂层附着、耐腐蚀和焊点表面处理；严重啃咬犬适用性单独声明。'),
 '运输与包装':('P1','到货变形、破件或缺件','满重包装跌落/角冲击验证，核对SKU尺寸和五金件，建立替换托盘与门锁售后。'),
 '宠物接受':('P1','犬焦虑、拒入或对笼具不适应','验证入笼引导、通风、视野与安静休息场景；不能把分离焦虑当产品可单独治愈的问题。'),
 '家具与空间':('P2','家具外观、占地和使用便利冲突','验证家具款通风、清洁、桌面载荷与进门搬运尺寸；外观溢价必须覆盖物流与售后。'),
 '携带与旅行':('P1','重量、提手、车载或航空边界','按实际使用场景核对搬运与车厢尺寸；未通过对应标准测试不承诺碰撞防护或航空合规。'),
 '维修与售后':('P1','坏件、退货与替换件不可得','提供托盘、锁具和连接件单售与售后处理入口，核算大件退货处置成本。'),
 '价格价值':('P2','价差缺少可验证的结构价值','把同内尺寸、材质、门数与配件放在同组比较，运费和退货成本计入利润。'),
}
CRATE_FEATURES={
 '金属网笼':r'metal|wire|stahl|métal|metall|metallo|alambre|金属',
 '双门':r'double.?door|2.?door|2.?tür|deux portes|2 portes|due porte|dos puertas|双门',
 '可折叠':r'fold|collaps|falt|pliab|pieghev|plegab|折叠',
 '可抽拉托盘':r'tray|wanne|plateau|vassoio|bandeja|托盘',
 '幼犬隔板':r'divider|partition|trennwand|separatore|divisor|隔板',
 '脚轮':r'wheel|rollen|roulette|ruote|ruedas|脚轮',
 '家具外观':r'furniture|wood|möbel|meuble|mobili|madera|家具',
 '重型':r'heavy.?duty|robust|indestruct|重型',
 '软包布笼':r'soft|fabric|stoff|tissu|tessuto|tela|布笼',
}

def is_crate_category(category):
 return bool(re.search(r'狗笼|犬笼|dog.?crate|basic.?crate|hundebox|gabbiette|cajones basicas',category,re.I))

def classify_crate(title):
 text=str(title or '')
 if re.search(r'^replacement|^cover for|^crate cover|^dog crate cover|^crate pad|^dog crate mat|^ersatz|^housse|^telo|^funda|^ricambio|替换|狗笼罩|笼垫',text,re.I):
  return {'status':'excluded','type':'配件/笼罩/托盘','reason':'非笼体'}
 if re.search(r'playpen|exercise pen|puppy pen|laufstall|freilaufgehege|enclos|recinto|parque para|围栏',text,re.I) and not re.search(r'crate|cage|hundebox|jaula|gabbia|笼',text,re.I):
  return {'status':'excluded','type':'围栏','reason':'不是当前Basic Crates节点笼体'}
 if not re.search(r'crate|cage|käfig|kaefig|hundebox|gabbia|gabbiette|jaula|transportbox|faltbox|笼',text,re.I):
  return {'status':'unconfirmed','type':'待核','reason':'标题未确认笼体'}
 if re.search(r'furniture|wood|möbel|meuble|mobili|madera|家具',text,re.I):kind='家具式狗笼'
 elif re.search(r'soft|fabric|stoff|weich|tissu|tessuto|tela|软包',text,re.I):kind='软包便携笼'
 elif re.search(r'heavy.?duty|indestruct|escape.?proof|重型',text,re.I):kind='重型金属笼'
 elif re.search(r'plastic|kunststoff|plastique|plastica|plástico',text,re.I) and not re.search(r'metal|wire|stahl|métal|alambre',text,re.I):kind='硬壳运输笼'
 else:kind='基础折叠金属笼'
 return {'status':'candidate','type':kind,'reason':'标题分型；强度与犬适配须实测'}

def crate_directions(reviews,products):
 from research_reports import is_analyzed_review
 out=[]
 for theme in ['安全与夹伤','门锁与逃脱','结构与抗变形','尺寸与适配','托盘与清洁','运输与包装','家具与空间']:
  priority,title,task=CRATE_ACTIONS[theme]
  ids=[r['review_id']for r in reviews if is_analyzed_review(r)and theme in r['bad']]
  out.append({'priority':priority,'pet':'犬/按体型与行为分组','title':title,'task':task,'review_ids':ids,'basis':'真实评论支持'if ids else'工程验证建议，当前尚无已分析评论支持'})
 return out if products else []
