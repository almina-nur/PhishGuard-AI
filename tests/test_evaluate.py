import importlib.util
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from src.evaluate import CSV_NAME, parse_rows, prepare, read_rows, select_threshold, split_domains
from src.url_features import canonical_url, extract_features, parse_url


class UrlTests(unittest.TestCase):
    def test_bare_and_https_urls_have_identical_features(self):
        bare = parse_url("example.test/path?item=1")
        full = parse_url("https://EXAMPLE.test/path?item=1#top")
        self.assertEqual(canonical_url(bare), canonical_url(full))
        self.assertEqual(extract_features(bare), extract_features(full))

    def test_ipv6_and_malformed_port(self):
        self.assertEqual(extract_features(parse_url("https://[2001:db8::1]/"))[-1], 1)
        with self.assertRaises(ValueError):
            parse_url("https://example.test:bad/")

    def test_duplicates_conflicts_and_bad_rows(self):
        rows = [
            ("one.test/a", 0), ("https://one.test/a", 0),
            ("two.test/b", 0), ("two.test/b", 1),
            ("", 1), ("three.test/c", 1),
        ]
        features, labels, domains, counts = prepare(rows, lambda host: host)
        self.assertEqual(len(features), 2)
        self.assertEqual(labels, [0, 1])
        self.assertEqual(domains, ["one.test", "three.test"])
        self.assertEqual(counts, {
            "invalid_url_rows": 1, "duplicate_rows": 2,
            "conflicting_unique_urls_removed": 1,
        })

    def test_uci_labels_and_zip(self):
        csv_content = "URL,label\none.test,0\ntwo.test,1\n"
        expected = [("one.test", 1), ("two.test", 0)]
        self.assertEqual(list(parse_rows(io.StringIO(csv_content))), expected)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "data.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr(CSV_NAME, csv_content)
            self.assertEqual(list(read_rows(path)), expected)


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "benchmark dependencies unavailable")
class BenchmarkTests(unittest.TestCase):
    def test_groups_stay_in_one_split(self):
        import numpy as np

        labels = np.tile([0, 1], 40)
        groups = np.repeat(np.arange(40), 2)
        partitions = split_domains(labels, groups)
        domain_sets = [set(groups[index]) for index in partitions]
        self.assertEqual(sum(map(len, domain_sets)), len(set(groups)))
        self.assertEqual(set.union(*domain_sets), set(groups))

    def test_threshold_respects_validation_budget_and_ties(self):
        self.assertEqual(select_threshold([0, 0, 1, 1], [0.2, 0.7, 0.9, 0.6], 0.0), 0.9)
        self.assertEqual(select_threshold([0, 0, 1, 1], [0.2, 0.7, 0.9, 0.6], 0.5), 0.6)


    def test_external_corpus_excludes_primary_domains_and_keeps_threshold(self):
        import numpy as np
        from unittest.mock import Mock

        from src.evaluate import evaluate_external

        model = Mock()
        model.predict_proba.return_value = np.asarray([[0.4, 0.6], [0.3, 0.7]])
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "external.csv"
            csv_path.write_text(
                "URL,label\nshared.test,0\npositive.test,0\nnegative.test,1\n",
                encoding="utf-8",
            )
            report = evaluate_external(
                csv_path, lambda host: host, {"shared.test"}, model, 0.65
            )
        self.assertEqual(report["rows_scored"], 2)
        self.assertEqual(report["overlapping_domain_rows_removed"], 1)
        self.assertEqual(report["selected"]["threshold"], 0.65)
        self.assertEqual(report["selected"]["false_negatives"], 1)
        self.assertEqual(report["selected"]["false_positives"], 1)

if __name__ == "__main__":
    unittest.main()
