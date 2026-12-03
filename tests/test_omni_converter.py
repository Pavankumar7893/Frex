import csv
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from app.omni_converter import OmniConverter


class OmniConverterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="frex-omni-test-")
        self.root = Path(self.temp.name)
        self.converter = OmniConverter()

    def tearDown(self):
        self.temp.cleanup()

    def test_capability_catalog_has_builtin_data_and_archive_formats(self):
        caps = self.converter.capabilities()
        names = {group["name"] for group in caps["groups"]}
        self.assertIn("Data", names)
        self.assertIn("Archives", names)
        data = next(group for group in caps["groups"] if group["name"] == "Data")
        self.assertIn("json", {item["ext"] for item in data["formats"]})

    def test_json_csv_json_conversion(self):
        source = self.root / "source.json"
        csv_file = self.root / "converted.csv"
        result = self.root / "roundtrip.json"
        source.write_text(json.dumps([
            {"name": "Ada", "age": 37, "city": "London"},
            {"name": "Linus", "age": 55, "city": "Helsinki"},
        ]), encoding="utf-8")
        self.converter._convert_data(source, csv_file, ".json", "csv")
        self.converter._convert_data(csv_file, result, ".csv", "json")
        rows = json.loads(result.read_text(encoding="utf-8"))
        self.assertEqual(rows[0]["name"], "Ada")
        self.assertEqual(rows[1]["city"], "Helsinki")

    def test_xml_json_conversion(self):
        source = self.root / "source.xml"
        output = self.root / "converted.json"
        source.write_text("<people><person><name>Ada</name></person></people>", encoding="utf-8")
        self.converter._convert_data(source, output, ".xml", "json")
        data = json.loads(output.read_text(encoding="utf-8"))
        self.assertIn("people", data)
        self.assertEqual(data["people"]["person"]["name"], "Ada")

    def test_zip_to_tar_gz_roundtrip(self):
        source = self.root / "input.zip"
        with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("folder/hello.txt", "Frex Omni Converter")
        output = self.root / "output.tar.gz"
        self.converter._convert_archive(source, output, "tar.gz")
        import tarfile
        with tarfile.open(output, "r:gz") as archive:
            stream = archive.extractfile("folder/hello.txt")
            self.assertEqual(stream.read().decode("utf-8"), "Frex Omni Converter")

    def test_archive_path_traversal_is_rejected(self):
        with self.assertRaises(RuntimeError):
            self.converter._safe_target(self.root, "../outside.txt")

    def test_image_png_to_webp(self):
        try:
            from PIL import Image
            Image.init()
            if "WEBP" not in Image.SAVE:
                self.skipTest("Pillow build has no WebP encoder")
        except ImportError:
            self.skipTest("Pillow is not installed")
        source = self.root / "sample.png"
        output = self.root / "sample.webp"
        Image.new("RGB", (24, 18), (30, 140, 220)).save(source)
        self.converter._convert_image(source, output, "webp", {"quality": 88})
        with Image.open(output) as converted:
            self.assertEqual(converted.size, (24, 18))
            self.assertEqual(converted.format, "WEBP")

    def test_json_records_to_xlsx_when_openpyxl_is_available(self):
        if not self.converter.openpyxl:
            self.skipTest("openpyxl is not installed")
        source = self.root / "records.json"
        output = self.root / "records.xlsx"
        source.write_text(json.dumps([
            {"name": "Ada", "score": 99},
            {"name": "Linus", "score": 98},
        ]), encoding="utf-8")
        self.converter._convert_spreadsheet(source, output, ".json", "xlsx")
        import openpyxl
        workbook = openpyxl.load_workbook(output, read_only=True, data_only=True)
        rows = list(workbook.active.iter_rows(values_only=True))
        workbook.close()
        self.assertEqual(rows[0], ("name", "score"))
        self.assertEqual(rows[1], ("Ada", 99))

    def test_csv_to_xlsx_and_back_when_openpyxl_is_available(self):
        if not self.converter.openpyxl:
            self.skipTest("openpyxl is not installed")
        source = self.root / "input.csv"
        workbook = self.root / "converted.xlsx"
        result = self.root / "roundtrip.csv"
        source.write_text("name,score\nAda,99\nLinus,98\n", encoding="utf-8")
        self.converter._convert_spreadsheet(source, workbook, ".csv", "xlsx")
        self.converter._convert_spreadsheet(workbook, result, ".xlsx", "csv")
        with result.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        self.assertEqual(rows[1], ["Ada", "99"])
        self.assertEqual(rows[2], ["Linus", "98"])


if __name__ == "__main__":
    unittest.main()
