"""CSV audit report generation."""
import csv
from pathlib import Path
from .organizer import ActionResult


def write_report(results: list[ActionResult], report_path: Path) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["status", "category", "source", "destination"])
        for result in results:
            writer.writerow([
                result.status,
                result.category,
                str(result.source),
                str(result.destination),
            ])
