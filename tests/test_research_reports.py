import copy
from contextlib import closing
import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook

import app
from research_reports import build_report, classify_fountain


CATEGORY = "Pet > Cat and Dog > Water Fountain"


def product(asin="B000000001", **overrides):
    return {"country": "DE", "asin": asin, "category_path": CATEGORY,
            "title": "Stainless steel cat water fountain with quiet pump",
            "price": 29.99, "currency": "EUR", "source": "authorized test export",
            "source_date": "2026-11-10T00:00:00Z", "brand": "", "units": None,
            "revenue": None, "growth": None, "rating": None, "reviews": None,
            "bsr_rank": 1, "image_url": "", "product_url": "https://www.amazon.de/dp/" + asin,
            **overrides}


def review(rid="R1", **overrides):
    return {"country": "DE", "asin": "B000000001", "review_id": rid,
            "review_country": "Germany", "body": "Quiet but pump stopped.", "rating": 5,
            **overrides}


def report(products=None, reviews=None, coding=None, countries=None, **kwargs):
    return build_report(products or [product()], reviews or [], coding or {}, countries or ["DE"], CATEGORY, **kwargs)


class ReportEvidenceTests(unittest.TestCase):
    def test_bsr_priority_dedup_and_country_limit(self):
        products = [product(f"B{i:09d}", bsr_rank=None) for i in range(1, 111)]
        products += [product("B000000110", bsr_rank=2), product("B000000110", bsr_rank=3)]
        result = report(products)
        self.assertEqual(100, len(result["products"]))
        self.assertEqual("B000000110", result["products"][0]["asin"])
        self.assertEqual(100, len({p["asin"] for p in result["products"]}))

    def test_accessories_excluded_included_filters_retained(self):
        result = report([product(), product("B000000002", title="Replacement pump for cat fountain"),
                          product("B000000003", title="Dog water fountain 7L with 6 replacement filters")])
        self.assertEqual(2, len(result["products"]))
        self.assertEqual("B000000002", result["excluded"][0]["asin"])
        self.assertEqual("excluded", classify_fountain("Heated pet water bowl")["status"])

    def test_prior_selection_preserved_only_when_requested(self):
        result = report([product(selected=False), product("B000000002", title="Cat feeder silent water dispenser", selected=True, scope="感应/电池整机")], preserve_selection=True)
        self.assertEqual(["B000000002"], [p["asin"] for p in result["products"]])
        self.assertEqual("保留导入快照已复核整机范围", result["products"][0]["classification"]["reason"])

    def test_review_global_dedup_and_origin_not_capture_market(self):
        result = report([product(), product(country="US", currency="USD")],
                        [review(), review(country="US")], {"R1": {"bad": ["供水可靠"]}}, ["DE", "US"])
        self.assertEqual(1, result["review_coverage"]["unique"])
        self.assertEqual(["DE", "US"], result["reviews"][0]["sites"])
        self.assertEqual(["DE"], [r["country"] for r in result["rankings"]])
        unknown = report(reviews=[review(review_country="")], coding={"R1": {"bad": ["供水可靠"]}})
        self.assertEqual("未确认", unknown["reviews"][0]["origin"])
        self.assertEqual([], unknown["rankings"])

    def test_rating_never_assigns_sentiment_and_exclusions_not_ranked(self):
        rows = [review(), review("R2", rating=1), review("R3", rating=1, body="Fast delivery"), review("R4", body="Very quiet")]
        coding = {"R1": {"bad": ["供水可靠"]}, "R3": {"exclude": "仅物流", "bad": ["物流"]}}
        result = report(reviews=rows, coding=coding)
        self.assertEqual(2, result["review_coverage"]["pending"])
        self.assertEqual(["供水可靠"], [r["theme"] for r in result["rankings"]])
        self.assertEqual(1, result["rankings"][0]["denominator"])
        self.assertEqual("不足/约束", result["rankings"][0]["direction"])

    def test_conflicting_review_body_excluded(self):
        result = report(reviews=[review(), review(body="Different text")], coding={"R1": {"bad": ["供水可靠"]}})
        self.assertEqual(1, result["review_coverage"]["excluded"])
        self.assertEqual([], result["rankings"])

    def test_sales_period_currency_and_zero_are_distinct(self):
        products = [product(units=0, revenue=0, source_period="2026-10"),
                    product("B000000002", units=100, revenue=1000, source_period="2026-09"),
                    product("B000000003", units=200, revenue=2000),
                    product("B000000004", price=500, currency="USD", units=3, revenue=300, source_period="2026-10")]
        summary = report(products, source_period="2026-10")["summaries"][0]
        self.assertEqual(3, summary["sample_units"])
        self.assertEqual(0, summary["sample_revenue"])
        self.assertEqual(3, summary["price_count"])
        self.assertEqual(1, summary["sales_unperiodized"])
        self.assertIsNone(report(products)["summaries"][0]["sample_units"])
        self.assertIsNone(report()["summaries"][0]["sample_units"])

    def test_category_isolation_and_features_are_claims(self):
        result = report([product(), product("B000000002", category_path="Pet > Feeder"), product("B000000003", country="FR")])
        self.assertEqual(1, len(result["products"]))
        steel = next(r for r in result["feature_checks"] if r["feature"] == "不锈钢")
        app_feature = next(r for r in result["feature_checks"] if r["feature"] == "APP联网")
        self.assertEqual(["B000000001"], steel["asins"])
        self.assertEqual(1, app_feature["unverified"])


class ReportPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        data = Path(self.temp.name)
        self.paths = patch.multiple(app, DATA_DIR=data, DB_PATH=data / "am_master.sqlite3")
        self.paths.start()
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.paths.stop)
        self.payload = {"category_path": CATEGORY, "countries": ["DE"], "products": [product()],
                        "reviews": [review()], "coding": {"R1": {"bad": ["供水可靠"]}}}

    def test_import_idempotent_and_does_not_change_live_data(self):
        first = app.save_research_report(self.payload, imported=True)
        second = app.save_research_report(copy.deepcopy(self.payload), imported=True)
        self.assertEqual(first["id"], second["id"])
        with closing(app.connect()) as con:
            self.assertEqual(0, con.execute("SELECT COUNT(*) FROM products").fetchone()[0])
            self.assertEqual(1, con.execute("SELECT COUNT(*) FROM analysis_runs").fetchone()[0])
        self.assertEqual(first, app.research_report(first["id"]))

    def test_live_reports_saved_separately_keep_review_pending(self):
        app.save_products([product()])
        payload = {"category_path": CATEGORY, "countries": ["DE"]}
        first = app.save_research_report(payload)
        app.save_products([product(price=99)])
        second = app.save_research_report(payload)
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(29.99, app.research_report(first["id"])["products"][0]["price"])
        self.assertEqual(99, second["products"][0]["price"])

    def test_supplement_is_new_immutable_snapshot(self):
        original = app.save_research_report(self.payload, imported=True)
        supplemented = copy.deepcopy(self.payload)
        supplemented['source_period'] = '2026-10'
        supplemented['market_trends'] = [dict(country='DE',node_id='123',node_path='Cats:Fountains',pet='猫',source='source',scope='node sample',currency='EUR',month='2026-10',units=200,revenue=6000)]
        supplemented['supplement_log'] = [{'country':'DE','result':'verified supplement'}]
        updated = app.save_research_report(supplemented, imported=True)
        self.assertNotEqual(original['id'], updated['id'])
        self.assertEqual([], app.research_report(original['id'])['market_trends'])
        self.assertEqual(200, app.research_report(updated['id'])['market_trends'][0]['units'])
        self.assertEqual('verified supplement', app.research_report(updated['id'])['supplement_log'][0]['result'])

    def test_validation_rejects_invalid_inputs(self):
        for invalid in ({"countries": []}, {"countries": [{}]}, {"source_period": "2026-13"},
                        {"products": ["invalid"]}, {"reviews": [review(sites="DE")]},
                        {"products": [product(memberships=[])]}, {"category_path": ""}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                app.save_research_report({**self.payload, **invalid}, imported=True)

    def test_excel_export_and_untrusted_text_safety(self):
        self.payload["reviews"][0]["body"] = "=HYPERLINK(\"https://example.org\")\x00"
        result = app.save_research_report(self.payload, imported=True)
        book = load_workbook(io.BytesIO(app.export_research_xlsx(result)))
        self.assertEqual(23, len(book.sheetnames))
        self.assertEqual("汇报首页", book.sheetnames[0])
        self.assertEqual("202124", book["汇报首页"]["A1"].fill.fgColor.rgb[-6:])
        self.assertEqual("F26B21", book["汇报首页"]["A5"].fill.fgColor.rgb[-6:])
        self.assertEqual(29.99, book["整机竞品"]["F6"].value)
        self.assertIsNone(book["整机竞品"]["H6"].value)
        self.assertTrue(book["评论证据"]["L6"].value.startswith("'="))
        self.assertFalse(any(cell.data_type == "f" for ws in book for row in ws for cell in row))

    def test_brief_report_has_eleven_sections_without_raw_reviews(self):
        result = app.save_research_report(self.payload, imported=True)
        book = load_workbook(io.BytesIO(app.export_research_xlsx(result, view="brief")))
        self.assertEqual(11, len(book.sheetnames))
        self.assertNotIn("评论证据", book.sheetnames)
        self.assertNotIn("整机竞品", book.sheetnames)
        self.assertEqual("24个月趋势与淡旺季", book.sheetnames[-1])
        self.assertEqual(24, book.worksheets[-1].max_row - 5)
        self.assertTrue(all(row[0] is None for row in book.worksheets[-1].iter_rows(min_row=6, min_col=3, max_col=3, values_only=True)))
        self.assertEqual(11, len(result["presentation"]["sections"]))
        self.assertIn("不作入场推荐", result["presentation"]["headline"])
        with self.assertRaises(ValueError):
            app.export_research_xlsx(result, view="invalid")

    def test_brief_preserves_selected_markets_and_source_date(self):
        self.payload["countries"] = ["US", "DE"]
        self.payload["as_of"] = "2026-11-10"
        self.payload["products"] += [product(country="US", currency="USD")]
        result = app.save_research_report(self.payload, imported=True)
        sections = {s["key"]: s for s in result["presentation"]["sections"]}
        self.assertEqual(48, len(sections["trends"]["rows"]))
        self.assertEqual("2024-11", sections["trends"]["rows"][0][1])
        self.assertEqual("2026-10", sections["trends"]["rows"][-1][1])
        self.assertEqual("北美补充", sections["countries"]["rows"][0][1])
        self.assertEqual("美国", sections["countries"]["rows"][0][0])

    def test_http_report_history_reopen_export_and_invalid_request(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), app.ExportHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            request = urllib.request.Request(base + "/api/research/import", data=json.dumps(self.payload).encode(), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request) as response:
                result = json.load(response)
            with urllib.request.urlopen(base + "/api/research-reports") as response:
                self.assertEqual(result["id"], json.load(response)["items"][0]["id"])
            with urllib.request.urlopen(base + "/api/research-report?id=" + result["id"]) as response:
                self.assertEqual(1, json.load(response)["review_coverage"]["coded"])
            with urllib.request.urlopen(base + "/api/research-export.xlsx?id=" + result["id"]) as response:
                self.assertEqual(b"PK", response.read(2))
            with urllib.request.urlopen(base + "/api/research-export.xlsx?id=" + result["id"] + "&view=brief") as response:
                book = load_workbook(io.BytesIO(response.read()))
                self.assertEqual(11, len(book.sheetnames))
            with self.assertRaises(urllib.error.HTTPError) as failure:
                urllib.request.urlopen(base + "/api/research-export.xlsx?id=" + result["id"] + "&view=unknown")
            self.assertEqual(400, failure.exception.code)
            request = urllib.request.Request(base + "/api/research/generate", data=b'{"countries":[]}', headers={"Content-Type": "application/json"})
            with self.assertRaises(urllib.error.HTTPError) as failure:
                urllib.request.urlopen(request)
            self.assertEqual(400, failure.exception.code)
            with self.assertRaises(urllib.error.HTTPError) as failure:
                urllib.request.urlopen(base + "/api/research-export.xlsx?id=missing")
            self.assertEqual(404, failure.exception.code)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
