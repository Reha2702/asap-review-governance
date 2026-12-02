import json
from pathlib import Path

import pandas as pd

from governance import ASPECT_NAMES


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data" / "processed" / "reviews_enriched.csv"
DESTINATION = ROOT / "docs" / "data.json"


def main() -> None:
    frame = pd.read_csv(SOURCE)
    aspects = []
    for column, label in ASPECT_NAMES.items():
        if column in frame:
            aspects.append({"name": label, "value": int((frame[column] != -2).sum())})
    aspects.sort(key=lambda item: item["value"], reverse=True)

    risk_counts = frame["risk_level"].value_counts()
    quality_counts = frame["quality_level"].value_counts()
    action_counts = frame["audit_action"].value_counts()
    distributions = [
        {"name": f"风险 · {name}", "value": int(value)}
        for name, value in risk_counts.items()
    ] + [
        {"name": f"质量 · {name}", "value": int(value)}
        for name, value in quality_counts.items()
    ]

    sampled = (
        frame.groupby(["risk_level", "quality_level"], group_keys=False)
        .apply(lambda group: group.sample(min(len(group), 100), random_state=2026))
        .reset_index(drop=True)
    )
    reviews = sampled[
        ["review_text", "star", "quality_score", "quality_level", "risk_level", "audit_action"]
    ].fillna("").to_dict(orient="records")

    payload = {
        "total": int(len(frame)),
        "sample_size": len(reviews),
        "metrics": {
            "excellent_rate": f"{(frame['quality_level'].eq('优质').mean()):.1%}",
            "risk_rate": f"{(frame['risk_level'].ne('正常').mean()):.1%}",
            "review_required": int(frame["audit_action"].str.contains("人工复核").sum()),
        },
        "aspects": aspects,
        "distributions": distributions,
        "audit_actions": [{"name": str(k), "value": int(v)} for k, v in action_counts.items()],
        "options": {
            "risks": sorted(frame["risk_level"].dropna().unique().tolist()),
            "qualities": sorted(frame["quality_level"].dropna().unique().tolist()),
        },
        "reviews": reviews,
    }
    DESTINATION.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"导出完成：{DESTINATION}，全量 {len(frame):,} 条，检索样本 {len(reviews):,} 条")


if __name__ == "__main__":
    main()
