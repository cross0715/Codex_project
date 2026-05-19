import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class HousingSnapshotTests(unittest.TestCase):
    def test_builds_city_room_templates_from_sample_csv(self):
        sample = textwrap.dedent(
            """\
            交易標的,主要用途,建物現況格局-房,總價元,交易年月日
            房地(土地+建物),住家用,2,10000000,1130101
            房地(土地+建物)+車位,住家用,2,12000000,1130201
            房地(土地+建物),住家用,1,8000000,1130205
            土地,,0,5000000,1130209
            房地(土地+建物),商業用,2,9000000,1130210
            """
        )

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "sample.csv"
            output_path = Path(tmp) / "templates.json"
            csv_path.write_text(sample, encoding="utf-8")

            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "build_housing_snapshot.py"),
                    str(csv_path),
                    "--city",
                    "新北市",
                    "--output",
                    str(output_path),
                ],
                check=True,
            )

            templates = json.loads(output_path.read_text(encoding="utf-8"))
            two_room = next(item for item in templates if item["roomType"] == "兩房")
            one_room = next(item for item in templates if item["roomType"] == "一房")

            self.assertEqual(two_room["city"], "新北市")
            self.assertEqual(two_room["medianTotalPrice"], 11000000)
            self.assertEqual(two_room["targetDownPayment"], 2200000)
            self.assertEqual(two_room["sampleCount"], 2)
            self.assertEqual(one_room["targetDownPayment"], 1600000)


if __name__ == "__main__":
    unittest.main()
