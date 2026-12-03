"""Import an existing research snapshot without changing live collection data."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--coding", type=Path)
    parser.add_argument("--category", required=True)
    parser.add_argument("--title", default="")
    parser.add_argument("--limitation", action="append", default=[])
    args = parser.parse_args()
    payload = json.loads(args.snapshot.read_text(encoding="utf-8-sig"))
    if args.coding:
        payload["coding"] = json.loads(args.coding.read_text(encoding="utf-8-sig"))
    payload["category_path"] = args.category
    payload["title"] = args.title or payload.get("title", "")
    payload.setdefault("countries", list(dict.fromkeys(p["country"] for p in payload.get("products", []))))
    payload.setdefault("preserve_selection", all(isinstance(p.get("selected"), bool) for p in payload.get("products", [])))
    # Prior analysis files preserve excluded candidates too; retain them for audit.
    payload.setdefault("limitations", ["历史快照导入；重新采集的评论需重新复核编码，不把旧结论自动套给新商品。"])
    payload["limitations"].extend(args.limitation)
    from app import save_research_report
    report = save_research_report(payload, imported=True)
    print(json.dumps({"id": report["id"], "products": len(report["products"]), "reviews": report["review_coverage"], "title": report["title"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
