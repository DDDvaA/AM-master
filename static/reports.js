let currentReport = null;
const marketName = (code) => COUNTRIES.find(([id]) => id === code)?.[1] || code;
const reportValue = (value) => value == null ? "未取得" : esc(value);
const referenceCurrency = (p) => p.reference_currency || ({UK:"GBP",US:"USD",CA:"CAD"}[p.country] || "EUR");

function reportNotice(message, error = false) {
  const node = $("reportNotice");
  node.classList.remove("hidden");
  node.classList.toggle("error", error);
  node.textContent = message;
}

function reportTable(headers, rows) {
  return `<div class="table-wrap"><table><thead><tr>${headers.map(h => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.length ? rows.map(row => `<tr>${row.map(cell => `<td>${cell}</td>`).join("")}</tr>`).join("") : `<tr><td colspan="${headers.length}" class="empty-cell">暂无符合口径的证据</td></tr>`}</tbody></table></div>`;
}

function renderReportProducts() {
  if (!currentReport) return;
  const country = $("reportProductCountry").value;
  const rows = currentReport.products.filter(p => !country || p.country === country);
  $("reportProductTable").innerHTML = reportTable(["商品 / 图片", "国家", "分型", "BSR", "Amazon展示价", "子体销量 / 月份", "父体销量（不可逐行累加）", "月度参考价", "选样来源 / 价格口径"], rows.map(p => [productCell(p), esc(marketName(p.country)), esc(p.classification.type), reportValue(p.bsr_rank), esc(formatPrice(p)), `${p.units != null ? reportValue(p.units) : esc(p.child_units_raw || "未取得")} / ${esc(p.source_period || "未明")}`, `${reportValue(p.parent_units)}<small>${esc(p.parent_asin || "父体未确认")}</small>`, `${reportValue(p.reference_price)} ${esc(referenceCurrency(p))}<small>${esc(p.reference_price_period || "")}</small>`, `${esc(p.sample_source)}<small>${esc(p.price_status || "配送与税费待核")}</small>`]));
}

function renderVoiceReport(report) {
  const voice=report.voice_analysis;
  if(!voice)return '';
  const countryRows=voice.countries.map(c=>[esc(c.label),String(c.reviewed),String(c.query_asins),esc(c.bad.filter(r=>r.rank<=3).map(r=>`${r.theme} ${r.count}/${r.denominator}`).join('；')),esc(c.good.filter(r=>r.rank<=3).map(r=>`${r.theme} ${r.count}/${r.denominator}`).join('；'))]);
  const ids=new Set(voice.reviewed_ids);
  const proofs=report.reviews.filter(r=>ids.has(r.review_id));
  return `<section class="query-panel" id="voice-core-pains"><h2>真实原文分析：产品核心痛点</h2><p>${esc(voice.scope)}</p><p>${esc(voice.analysis_method)}</p>${reportTable(['排序','主题','提及 / 已分析','涉及查询ASIN','工程优先级','开发任务'],voice.bad.map(r=>[String(r.rank),esc(r.theme),`${r.count} / ${r.denominator}`,String(r.query_asins),esc(r.priority),esc(r.task)]))}<h3>六国好评与不足</h3>${reportTable(['来源国','已分析','查询ASIN数','不足前三位（含并列）','好评前三位（含并列）'],countryRows)}<h3>猫犬明确使用样本</h3>${reportTable(['原文明示宠物','已分析','不足前三位（含并列）'],voice.pets.map(g=>[esc(g.pet),String(g.reviewed),esc(g.bad.filter(r=>r.rank<=3).map(r=>`${r.theme} ${r.count}/${r.denominator}`).join('；'))]))}<details><summary>查看 ${proofs.length} 条已分析原文及证据摘句</summary>${reportTable(['来源国 / ID','明确宠物 / 星级','原文摘句','中文归因','好评 / 不足','完整正文 / 原始来源'],proofs.map(r=>[`${esc(marketName(r.origin))}<small>${esc(r.review_id)}</small>`,`${esc(r.pet)} / ${reportValue(r.rating)}`,esc(r.evidence_quote||''),esc(r.summary),`${esc(r.good.join('、'))}<small>${esc(r.bad.join('、'))}</small>`,`<details><summary>展开原文</summary><p>${esc(r.body)}</p><p>${esc(r.url)}</p><small>${esc(r.provenance_status)} · ${esc(r.analyzed_at)}</small></details>`]))}</details></section>`;
}

function renderReport(report) {
  currentReport = report;
  $("reportExportBtn").disabled = false;
  $("reportBriefExportBtn").disabled = false;
  $("reportCategory").value = report.category_path;
  $("reportPeriod").value = report.source_period || "";
  $("reportCountryChecks").querySelectorAll("input").forEach(input => { input.checked = report.countries.includes(input.value); });
  const coverage = report.review_coverage;
  const supplements = Object.fromEntries((report.supplement_summary || []).map(s => [s.country,s]));
  const summaries = (countries) => reportTable(["国家", "商品 / BSR", "展示价覆盖 / 中位数", "授权匹配 / 有数值销量", "无冲突父体数 / 去重销量", "子体精确值覆盖", "月度参考价覆盖", "销量月份"], report.summaries.filter(s => countries.includes(s.country)).map(s => {
    const extra = supplements[s.country];
    return [esc(s.label), `${s.sample_count} / ${s.bsr_count}`, `${s.price_count} / ${esc(formatPrice({price:s.median_price,currency:s.currency}))}`, extra ? `${extra.matched_count} / ${extra.sales_coverage}` : '未取得', extra ? `${extra.parent_count} / ${reportValue(extra.parent_units_deduplicated)}<small>可能含耗材，非整机合计；冲突父体已排除</small>` : '未取得', String(s.units_count), extra ? String(extra.reference_price_count) : '未取得', esc(s.source_period || "未指定，不汇总")];
  }));
  $("reportResults").innerHTML = `
    <section class="report-combined"><h2>产品分析汇报 · 黑橙标准版</h2><p>首页汇总全部Sheet的数据发现、产品判断、行动和限制；逐页展开可复核原始依据。</p><nav class="report-chapter-nav">${(report.presentation?.sections || []).map(s => `<a href="#report-section-${esc(s.key)}">${esc(s.title)}</a>`).join("")}</nav>${(report.presentation?.sections || []).map((s,index) => `<section class="report-chapter" id="report-section-${esc(s.key)}"><h3>${esc(s.conclusion)}</h3><p class="report-chapter-note">${esc(s.note)}</p>${s.data_conclusion ? `<div class="report-data-conclusion"><b>数据结论</b><p>${esc(s.data_conclusion.finding)}</p><p><b>判断：</b>${esc(s.data_conclusion.judgement)}</p><p><b>动作：</b>${esc(s.data_conclusion.action)}</p><small>${esc(s.data_conclusion.limits)}</small></div>` : ""}<details ${index === 0 || index === 2 ? "open" : ""}><summary>${esc(s.title)} · ${s.rows.length} 项</summary>${reportTable(s.headers,s.rows.map(row => row.map(value => value == null ? '<span class="report-missing">未取得</span>' : esc(value))))}</details></section>`).join("")}</section>
    ${renderVoiceReport(report)}
    <h2>完整证据与交互分析</h2>
    <section class="query-panel report-intro"><h2>${esc(report.title)}</h2><p>生成于 ${esc(new Date(report.created_at).toLocaleString())} · ${esc(report.mode)} · 输入数据日期 ${esc(report.data_as_of || "见逐条来源")}</p><p><b>${report.products.length}</b> 个整机候选 · <b>${coverage.unique}</b> 条去重原文 · <b>${coverage.coded}</b> 条纳入分析（AI ${coverage.ai_analyzed || 0} / 人工 ${coverage.human_coded || 0}） · ${coverage.pending} 条待分析 · ${coverage.excluded} 条排除 · 涉及 ${coverage.query_asins} 个查询 ASIN</p><p class="fineprint">查询ASIN不保证是实际评论子体；抓取数量不等于已分析数量。AI逐条分析保留原话并明确标识；本地软件聚合已有编码，不调用云端模型。</p></section>
    <h2>欧洲五国</h2>${summaries(["UK","DE","FR","IT","ES"])}
    <h2>美国 / 加拿大单独补充</h2>${summaries(["US","CA"])}
    <h2>产品分型与报价</h2>${reportTable(["国家","分型","商品 / 报价数","最低 / 中位 / 最高","币种"], report.segments.map(s => [esc(marketName(s.country)), esc(s.type), `${s.count} / ${s.price_count}`, [s.min_price,s.median_price,s.max_price].map(reportValue).join(" / "), esc(s.currency)]))}
    <details class="query-panel"><summary>各国功能宣称核验（标题未提及不代表没有）</summary>${reportTable(["国家","功能","标题提及 / 样本","未核验","证据ASIN"], (report.feature_checks || []).map(r => [esc(marketName(r.country)),esc(r.feature),`${r.mentioned} / ${r.sample}`,String(r.unverified),esc(r.asins.join(", "))]))}</details>
    <h2>产品开发方向</h2><p class="fineprint">以下是风险优先的验证顺序；评论频次排序见下一表。</p><div class="report-development">${report.development.map(d => `<article class="query-panel"><span class="tag">${esc(d.priority)}</span><h3>${esc(d.title)}</h3><p>${esc(d.pet)} · ${esc(d.task)}</p><small>${esc(d.basis)}</small><details><summary>支持评论 ${d.review_ids.length} 条</summary><p>${esc(d.review_ids.join(", ") || "暂无对应已编码评论")}</p></details></article>`).join("") || '<p class="fineprint">当前品类未配置专项开发规则；保留原始证据供分析。</p>'}</div>
    <h2>猫与狗的产品差异</h2>${reportTable(["维度","猫方向","犬方向","判断边界"], report.pet_differences.map(d => [esc(d.dimension),esc(d.cat),esc(d.dog),esc(d.basis)]))}
    <h2>各国真实评论主题排序</h2><p class="fineprint">按评价来源国和逐条原文分析统计，同频并列；分母为该国纳入分析的原文数量，比例不是市场发生率。</p>${reportTable(["来源国","方向","排序","主题","提及数 / 分母","样本提及比例","评论ID"], report.rankings.map(r => [esc(marketName(r.country)),esc(r.direction),String(r.rank),esc(r.theme),`${r.count} / ${r.denominator}`,`${(r.share*100).toFixed(1)}%`,esc(r.review_ids.join(", "))]))}
    <h2>评论原文与证据</h2>${reportTable(["来源国 / 采集站点","查询ASIN / 变体","状态 / 解读","好评 / 不足","原文与来源"], report.reviews.map(r => [ `${esc(marketName(r.origin))}<small>${esc(r.sites.join(" / "))}</small>`, `${esc(r.asin)}<small>${esc(r.variant)}</small>`, `${esc(r.exclude || r.coding_status)}<small>${esc(r.summary)}</small>`, `${esc(r.good.join("、") || "未编码")}<small>${esc(r.bad.join("、") || "未编码")}</small>${r.coding_status === "待复核" ? `<small>待复核关键词：${esc(r.neutral_themes.join("、"))}</small>` : ""}`, `<details><summary>${esc(r.review_id)} · ${reportValue(r.rating)} 星</summary><p class="report-original">${esc(r.body)}</p><a href="${esc(safeUrl(r.url))}" target="_blank" rel="noopener">在线来源</a><small>${esc(r.raw_file)}</small></details>`]))}
    <div class="section-heading"><div><h2>整机竞品与图片</h2><p>BSR优先，每国最多100个；报价与缺失状态逐条保留。</p></div><select id="reportProductCountry" aria-label="筛选报告商品国家">${report.countries.map(c => `<option value="${esc(c)}">${esc(marketName(c))}</option>`).join("")}</select></div><div id="reportProductTable"></div>
    <details class="query-panel report-excluded"><summary>排除及待核候选 ${report.excluded.length} 个</summary>${reportTable(["国家","ASIN","标题","原因"], report.excluded.map(p => [esc(marketName(p.country)),esc(p.asin),esc(p.title),esc(p.reason)]))}</details>
    <section class="query-panel"><h2>证据缺口与适用边界</h2><ul>${report.limitations.map(t => `<li>${esc(t)}</li>`).join("")}</ul></section>`;
  $("reportProductCountry").addEventListener("change", renderReportProducts);
  renderReportProducts();
}

async function openReport(id) {
  if (!id) return;
  renderReport(await api(`/api/research-report?id=${encodeURIComponent(id)}`));
}

async function refreshReports(selectedId) {
  const {items: reports} = await api("/api/research-reports");
  $("reportHistory").innerHTML = '<option value="">选择历史报告</option>' + reports.map(r => `<option value="${esc(r.id)}">${esc(r.title)} · ${esc(new Date(r.created_at).toLocaleString())}</option>`).join("");
  const id = selectedId || reports[0]?.id;
  if (id) { $("reportHistory").value = id; await openReport(id); }
}

async function generateReport() {
  const button = $("reportGenerateBtn"); button.disabled = true;
  reportNotice("正在读取本机数据、筛选商品并保存分析记录…");
  try {
    const result = await api("/api/research/generate", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({category_path:$("reportCategory").value.trim(),countries:selectedCountries("reportCountryChecks"),source_period:$("reportPeriod").value})});
    await refreshReports(result.id);
    reportNotice(`报告已保存：${result.products.length} 个商品、${result.review_coverage.unique} 条评论。缺失数据见报告，历史记录可随时重开。`);
  } catch (err) { reportNotice(err.message, true); }
  finally { button.disabled = false; }
}

async function importReport(file) {
  if (!file) return;
  reportNotice("正在导入分析快照与人工评论编码…");
  try {
    const payload = JSON.parse(await file.text());
    payload.category_path ||= $("reportCategory").value.trim();
    const result = await api("/api/research/import", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    await refreshReports(result.id);
    reportNotice("快照已保存，可以查看原文、开发建议并导出 Excel。");
  } catch (err) { reportNotice(`导入失败：${err.message}`, true); }
  finally { $("reportImportFile").value = ""; }
}

countryControls("reportCountryChecks");
$("reportGenerateBtn").addEventListener("click", generateReport);
$("reportHistory").addEventListener("change", e => openReport(e.target.value).catch(err => reportNotice(err.message, true)));
$("reportImportFile").addEventListener("change", e => importReport(e.target.files[0]));
$("reportExportBtn").addEventListener("click", () => { if (currentReport) window.location.href = `/api/research-export.xlsx?id=${encodeURIComponent(currentReport.id)}&view=full`; });
$("reportBriefExportBtn").addEventListener("click", () => { if (currentReport) window.location.href = `/api/research-export.xlsx?id=${encodeURIComponent(currentReport.id)}&view=brief`; });
refreshReports().catch(err => reportNotice(`报告服务未就绪：${err.message}。更新后请重新启动 AM master。`, true));
if (window.location.hash === "#reports") document.querySelector('[data-view="reports"]').click();
