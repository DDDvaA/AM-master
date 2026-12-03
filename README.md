# AM master

软件、调研规范与真实评论分析的统一入口。原规范仓库已合入本项目的 [调研规范](docs/research-standard/README.md)，后续在此维护。[评论证据流程](docs/review-evidence-workflow.md)可跨品类复用，[仓库整合说明](docs/repository-consolidation.md)记录迁移来源。

AM master is a local-first, tokenless marketplace research workspace. It searches public Amazon listing pages across seven marketplaces, stores snapshots in local SQLite, imports authorized sales exports, identifies sample-relative opportunity candidates, compares pasted product specifications with observed listing evidence, displays product images and exports an Excel workbook.

It does not call an LLM or send pasted product specifications to a cloud model. Public listing pages generally do not expose dependable units or revenue. Those fields are never fabricated: import them from SellerSprite or another licensed source and keep the source name in the workbook.

## Start on Windows

1. Install Python 3.10 or newer.
2. Run `setup_windows.bat` once.
3. Run `start_app.bat`. The local interface opens at `http://127.0.0.1:8777`.
4. The default database and cached page snapshots are stored in `D:\AM-master-data`. Set `AM_MASTER_DATA_DIR` to choose another directory.

On macOS/Linux, create a virtual environment, install `requirements.txt`, set `AM_MASTER_DATA_DIR`, and run `python app.py`.

## Research workflow

1. Enter a three-level category path and a product name or search phrase.
2. Select one or more countries and start a search. Each marketplace continues through result pages until it has up to 100 unique products or no additional products are available. Temporary 503, empty, and verification responses are retried with backoff. If normal requests cannot recover, AM master opens a visible dedicated Edge session so the operator can complete any Amazon verification, then resumes from the failed page. Successful page and query snapshots are cached locally; SellerSprite or other authorized records from the exact same country and category can fill remaining gaps. Every cached or authorized row keeps its source label. AM master does not solve CAPTCHAs or bypass access controls.
3. Import SellerSprite or internal research exports from **Local Data**. CSV/XLSX headers are mapped by common English and Chinese labels. Include a country column using US, CA, UK, DE, FR, IT, or ES.
4. For an exact country and three-level category, records with a verified BSR rank are selected first in ascending rank order. Amazon search-page products are then deduplicated and appended only until the sample reaches 100. Without a category path, AM master cannot safely associate cached BSR records and uses search-page data only.
5. Products can be tagged as high-growth (growth >= 20%), traffic candidates (units or revenue >= the within-sample 75th percentile), or high-price candidates (price >= the within-sample 75th percentile). These are screening rules, not proof of net profit. Net margin requires cost, fees, ads, returns, and tax inputs.
6. Paste product information into **Product Fit**. The local rules detect a controlled set of features and compare them with collected listing titles. Missing title evidence is marked unverified, not treated as proof a competitor lacks the feature.
7. Export the current local dataset and recent feature comparisons to Excel.

## 国别产品报告：把采集与产品分析接起来

侧栏 **国别产品报告** 读取现有 AM master 的本机数据，也支持导入带人工评论编码的 JSON 快照。它不调用模型，不需要 token；这里的自动化是确定性筛选与统计，不是自动理解评论全文。

1. 继续使用原来的市场研究、BSR 优先选样和卖家精灵授权同步。每国按 ASIN 去重后最多选 100 个；不足时保留实际数量。
2. 在国别产品报告填写与采集时完全相同的三级类目，选择国家。只有逐条销量明确标注了来源月份，才参与所选月份汇总；缺月、缺销量、不同币种不强行拼接。
3. 点击 **生成并保存报告**，查看欧洲五国、北美补充、分型报价、标题功能宣称、评论证据、猫狗场景差异和开发验证任务。饮水机有专门筛选及开发规则；其他类目保留原始分析能力，不套用饮水机结论。
4. 每次生成保存独立的输入、结论与时间，选择历史记录即可重开。新采集不会改写旧数据。页面使用原 GitHub 调研规范和飞书参考的黑橙视觉，前置11个汇报章节；下方仍可查看国别报价、功能核验、猫狗差异和原始证据。**11页汇报版**只导出管理决策结构，**完整证据版**在这11页后附原来的12张证据表，共23页。原始数据导出入口继续可用。
5. 新评论只有待复核的中性主题，不按星级推导具体好评和不足。好评/不足排序只统计导入的逐条人工编码；按评论 ID 全局去重，按评价来源国家归属。来源国不明保持未确认，不能用采集站点代替。

可分享的最小 JSON 结构如下（示例值只展示格式，不是市场事实）：

```json
{
  "category_path": "宠物用品 > 猫狗用品 > 宠物饮水机",
  "countries": ["DE"],
  "as_of": "2026-11-10",
  "source_period": "2026-10",
  "products": [{"country":"DE","asin":"B000000001","title":"Cat water fountain","bsr_rank":1,"price":29.99,"currency":"EUR","units":null,"revenue":null}],
  "reviews": [{"country":"DE","asin":"B000000001","review_id":"EXAMPLE","review_country":"Germany","rating":5,"body":"Quiet, but hard to clean."}],
  "coding": {"EXAMPLE":{"pet":"猫","good":["静音"],"bad":["易清洗"],"summary":"样例：正负体验并存"}},
  "limitations": ["样例格式，非真实数据"]
}
```

每条商品可带 `source_period`（或 `sales_period`），不能仅通过报告的月份倒推商品销量月份。评论带 `url`/`review_url`、`source`，商品带 `product_url`、`image_url`、`captured_at`/`source_date`、`raw_file`/`source` 保留证据。`memberships` 可保存猫/狗榜单名与名次；取最小名次仅用于选样，不叫官方合并榜。`preserve_selection:true` 配合每条商品的 `selected` 和 `scope` 可复现历史报告的已复核选样；否则重新按当前规则筛选。

也可在本机导入已有的分析 JSON 与独立评论编码文件：

```powershell
.venv\Scripts\python.exe import_research.py "analysis.json" --coding "review_coding.json" --category "宠物用品 > 猫狗用品 > 宠物饮水机" --title "宠物饮水机国别产品分析"
```

快照和完整输入保存到本机 `research_reports` 表，并在 `analysis_runs` 留存结论摘要。重复导入相同快照返回原记录，不覆盖实时商品/评论表；修改数据再导入会生成新记录。本地报告地址可用 `http://127.0.0.1:8777/#reports` 直接打开。代码升级后需要重启已运行的程序。

### 两套格式的结合位置

- `research_presentation.py`：11章内容定义，是网页与Excel共用的组织结构；包含汇报首页、核心拆分、国别结论、评论动作、市场渠道、工厂路线、品牌对标、产品矩阵、图片场景、追溯索引、24个月趋势。
- `research_export.py`：黑灰标题 `#202124`、橙色表头 `#F26B21`、浅橙说明、状态色、行列尺寸与两种Excel导出。使用应用现有的openpyxl依赖，可在用户电脑脱离AI持续运行。
- `static/reports.js` / `static/reports.css`：同样的11章网页布局和两种下载按钮，保留原来可筛选的图片、评论与证据分析。
- `GET /api/research-export.xlsx?id=…&view=brief|full`：导出指定历史数据的汇报版或完整证据版。旧链接默认 `full`。

首页通过 `research_conclusions.py` 汇总其余22张表的数据发现、产品判断、行动与限制。授权补充可传 `market_trends` 与 `supplement_log`，逐条保存国家、节点、月份、币种、统计范围、来源和时间。没有节点历史时展示待填骨架；有授权逐月数据时按同国同节点计算销量同比与环比。猫犬节点可能交叉，不相加为全国整机市场。工厂与成本数据仍需另行录入。

`research_metrics.py` 将父体月销量、子体精确值、子体区间下限及月度参考价分开；父体按国家/月/父ASIN去重，冲突父体不入合计。源页“-”保存为空，不能声称该ASIN无销量。历史月度参考价不混入Amazon展示价中位数。新增真实评论先保存原文、来源国和本地快照，待人工复核后才参与好评/不足排序。补充数据生成独立报告，旧输入不变。

## SellerSprite authorized browser connector

### 评论原文归因与证据

报告导入的逐条编码可使用 `method: "AI逐条原文分析"`，同时必须提供可在原文中精确找到的 `evidence_quote`、`summary`、`good`、`bad`、`pet` 及分析日期。AI分析和人工编码单独统计；未分析、排除项不能进入主题分母。`review_study` 保存选样方式和来源核验记录，`review_voice.py` 仅聚合明确编码，生成跨国/国别/猫犬排序与开发任务，不根据星级或关键词自动决定褒贬。分层目的样本的频次不是市场故障率。新增编码生成新历史快照，旧报告保持可回查。

AM master can open a visible dedicated Edge session for SellerSprite. Enter credentials only in SellerSprite's own login page; AM master does not receive or store the password. The local browser profile is stored under the configured data directory. Paste an authorized competitor or market-results URL to read up to 100 unique visible products and save the displayed units, revenue, price, rating and review count. The connector does not click paid export actions, bypass CAPTCHAs, or continue past an access-control challenge.

## Import columns

Recognized columns include country, category path (three levels recommended), ASIN/product ID, title, brand, price, currency, monthly units, monthly revenue, growth percent, rating, review count, image URL, and product URL. Sales metrics retain the values supplied in the imported file; note the source period and measurement basis in the source file and do not combine different periods without normalizing them.

## Data sources and extensions

- **Amazon public search pages:** optional, user-triggered listing metadata only. Availability, page structure, and access rules vary. The app stores the raw response for troubleshooting and stops when the page cannot be parsed.
- **SellerSprite / licensed research exports:** use the account and export rights held by the operator. Import the downloaded CSV/XLSX locally. Automated authenticated browser export can be added as a separate opt-in connector without sharing browser profiles or credentials.
- **Amazon Selling Partner API:** an optional future adapter for accounts with the required authorization and marketplace permissions. It is not required for the local import workflow.

Potential components to evaluate for a future authorized connector: [Microsoft Playwright Python](https://github.com/microsoft/playwright-python) for browser automation, and Amazon's official [Selling Partner API documentation](https://developer-docs.amazon.com/sp-api/). Do not add CAPTCHA solving, proxy rotation intended to evade limits, credential harvesting, or access-control bypass.

## Data and privacy

The app binds only to `127.0.0.1`. Database, imported exports, and raw page snapshots stay in the configured local data directory. Do not publish that directory. A public GitHub checkout contains source code only. No analytics, telemetry, model API, or cloud sync is configured.

## Known limitations

- Search results can be blocked or change markup. Automatic retry, visible-browser recovery, and local snapshots substantially reduce incomplete runs, but a first-time query cannot be guaranteed to reach 100 if both Amazon and authorized data sources withhold the remaining results. No anti-bot bypass is attempted.
- Public listing title, price, rating, review count, and images are not a substitute for SellerSprite monthly sales estimates.
- Feature extraction is deterministic keyword matching. It is a review aid, not semantic understanding or a legal claim substantiation system.
- “Profit candidate” currently means a high price relative to the selected sample, not verified contribution margin.
- Image display is side-by-side evidence. It does not claim pixel-perfect geometric or visual similarity scoring.

## License

MIT. See `LICENSE`.
