from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


ROOM_LABELS = {
    1: "一房",
    2: "兩房",
    3: "三房",
}


@dataclass
class Transaction:
    city: str
    room_type: str
    total_price: int
    roc_date: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a compact housing template snapshot from MOI real-price CSV files.")
    parser.add_argument("csv_files", nargs="+", type=Path)
    parser.add_argument("--city", required=True, help="City name for these CSV files, e.g. 新北市")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--down-payment-rate", default=0.2, type=float)
    parser.add_argument("--source-url", default="https://data.gov.tw/dataset/25119")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    transactions: list[Transaction] = []
    for csv_file in args.csv_files:
      transactions.extend(read_transactions(csv_file, args.city))

    grouped: dict[tuple[str, str], list[Transaction]] = defaultdict(list)
    for transaction in transactions:
        grouped[(transaction.city, transaction.room_type)].append(transaction)

    templates = []
    for (city, room_type), rows in sorted(grouped.items()):
        prices = sorted(row.total_price for row in rows)
        median_total_price = int(statistics.median(prices))
        template_id = slugify(city, room_type)
        dates = [row.roc_date for row in rows if row.roc_date]
        period_label = format_period(dates)
        templates.append(
            {
                "id": template_id,
                "city": city,
                "roomType": room_type,
                "medianTotalPrice": median_total_price,
                "downPaymentRate": args.down_payment_rate,
                "targetDownPayment": round(median_total_price * args.down_payment_rate),
                "sampleCount": len(rows),
                "periodLabel": period_label,
                "sourceUrl": args.source_url,
            }
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(templates, ensure_ascii=False, indent=2), encoding="utf-8")


def read_transactions(csv_file: Path, city: str) -> list[Transaction]:
    rows: list[Transaction] = []
    with csv_file.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            transaction = parse_transaction(raw, city)
            if transaction:
                rows.append(transaction)
    return rows


def parse_transaction(row: dict[str, str], city: str) -> Transaction | None:
    target = row.get("交易標的", "")
    purpose = row.get("主要用途", "")
    rooms = parse_int(row.get("建物現況格局-房", ""))
    total_price = parse_int(row.get("總價元", ""))

    if "房地" not in target:
        return None
    if purpose and "住家" not in purpose:
        return None
    if rooms <= 0 or rooms > 3:
        return None
    if total_price <= 0:
        return None

    return Transaction(
        city=city,
        room_type=ROOM_LABELS.get(rooms, "三房"),
        total_price=total_price,
        roc_date=row.get("交易年月日", ""),
    )


def parse_int(value: str) -> int:
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    return int(digits) if digits else 0


def slugify(city: str, room_type: str) -> str:
    city_map = {
        "台北市": "taipei",
        "新北市": "new-taipei",
        "桃園市": "taoyuan",
        "台中市": "taichung",
        "高雄市": "kaohsiung",
    }
    room_map = {
        "一房": "1r",
        "兩房": "2r",
        "三房": "3r",
    }
    return f"{city_map.get(city, city)}-{room_map.get(room_type, room_type)}"


def format_period(dates: list[str]) -> str:
    if not dates:
        return "實價登錄公開資料快照"
    return f"實價登錄 {min(dates)} 至 {max(dates)}"


if __name__ == "__main__":
    main()
