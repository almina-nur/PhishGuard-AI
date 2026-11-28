"""Run an offline, domain-grouped evaluation of a phishing URL classifier."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

from .url_features import canonical_url, extract_features, parse_url


SEED = 42
CSV_NAME = "PhiUSIIL_Phishing_URL_Dataset.csv"


def read_rows(path):
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive, archive.open(CSV_NAME) as stream:
            yield from parse_rows(io.TextIOWrapper(stream, encoding="utf-8-sig", newline=""))
    else:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield from parse_rows(stream)


def parse_rows(stream):
    reader = csv.DictReader(stream)
    if not {"URL", "label"} <= set(reader.fieldnames or ()):
        raise ValueError("Expected the UCI CSV columns URL and label.")
    for row in reader:
        label = row["label"]
        if label not in {"0", "1"}:
            raise ValueError(f"Invalid label on CSV line {reader.line_num}.")
        yield row["URL"] or "", int(label == "0")


def prepare(rows, domain_key):
    unique = {}
    conflicts = set()
    rejected = 0
    duplicates = 0
    for url, label in rows:
        try:
            parsed = parse_url(url)
        except ValueError:
            rejected += 1
            continue
        key = canonical_url(parsed)
        if key in unique:
            duplicates += 1
            if unique[key][1] != label:
                conflicts.add(key)
            continue
        unique[key] = (parsed, label)
    for key in conflicts:
        del unique[key]
    features, labels, groups = [], [], []
    for parsed, label in unique.values():
        features.append(extract_features(parsed))
        labels.append(label)
        groups.append(domain_key(parsed.hostname.rstrip(".")))
    return features, labels, groups, {
        "invalid_url_rows": rejected,
        "duplicate_rows": duplicates,
        "conflicting_unique_urls_removed": len(conflicts),
    }


def split_domains(labels, groups):
    from sklearn.model_selection import StratifiedGroupKFold

    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    inner = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED + 1)
    development, test = next(outer.split(labels, labels, groups))
    train, validation = next(inner.split(labels[development], labels[development], groups[development]))
    return development[train], development[validation], test


def select_threshold(labels, scores, max_fpr):
    """Maximize validation F1 subject to a false-positive-rate limit."""
    from sklearn.metrics import roc_curve

    false_rates, true_rates, thresholds = roc_curve(
        labels, scores, drop_intermediate=False
    )
    positives = int(sum(labels))
    negatives = len(labels) - positives
    best = (0.0, 0.0, 1.0000000000000002)
    for false_rate, true_rate, threshold in zip(false_rates, true_rates, thresholds):
        if false_rate > max_fpr or threshold > 1:
            continue
        true_positive = true_rate * positives
        false_positive = false_rate * negatives
        score = 2 * true_positive / (positives + true_positive + false_positive)
        best = max(best, (float(score), -float(false_rate), float(threshold)))
    return best[2]


def threshold_metrics(labels, scores, threshold):
    from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score

    predicted = scores >= threshold
    tn, fp, fn, tp = map(int, confusion_matrix(labels, predicted, labels=[0, 1]).ravel())
    return {
        "threshold": threshold,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "true_positives": tp,
        "false_positive_rate": fp / (tn + fp),
        "precision": float(precision_score(labels, predicted, zero_division=0)),
        "recall": float(recall_score(labels, predicted, zero_division=0)),
        "f1": float(f1_score(labels, predicted, zero_division=0)),
    }


def file_sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def evaluate_external(path, domain_key, primary_domains, model, threshold):
    """Measure a frozen model and threshold on non-overlapping external domains."""
    import numpy as np
    from sklearn.metrics import average_precision_score, roc_auc_score

    features, labels, groups, cleaning = prepare(read_rows(path), domain_key)
    keep = [index for index, domain in enumerate(groups) if domain not in primary_domains]
    selected_labels = np.asarray([labels[index] for index in keep])
    if set(selected_labels) != {0, 1}:
        raise ValueError("External CSV must contain both classes after excluding primary domains.")
    external_scores = model.predict_proba([features[index] for index in keep])[:, 1]
    return {
        "dataset_sha256": file_sha256(path),
        "rows_scored": len(keep),
        "domains_scored": len({groups[index] for index in keep}),
        "overlapping_domain_rows_removed": len(labels) - len(keep),
        "cleaning": cleaning,
        "roc_auc": float(roc_auc_score(selected_labels, external_scores)),
        "average_precision": float(average_precision_score(selected_labels, external_scores)),
        "default": threshold_metrics(selected_labels, external_scores, 0.5),
        "selected": threshold_metrics(selected_labels, external_scores, threshold),
    }


def evaluate(path, max_fpr, external_path=None):
    import numpy as np
    import sklearn
    import tldextract
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import average_precision_score, roc_auc_score

    suffixes = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)

    def domain_key(host):
        return suffixes(host).top_domain_under_public_suffix or host

    features, labels, groups, cleaning = prepare(read_rows(path), domain_key)
    features, labels, groups = map(np.asarray, (features, labels, groups))
    if len(set(groups)) < 5 or len(set(labels)) != 2:
        raise ValueError("Evaluation requires both labels and at least five domain groups.")
    partitions = dict(zip(("train", "validation", "test"), split_domains(labels, groups)))
    group_sets = {name: set(groups[index]) for name, index in partitions.items()}
    if sum(map(len, group_sets.values())) != len(set(groups)):
        raise RuntimeError("A domain appears in multiple partitions.")
    if any(len(set(labels[index])) != 2 for index in partitions.values()):
        raise ValueError("Each partition must contain both classes.")
    train, validation, test = partitions.values()
    model = HistGradientBoostingClassifier(random_state=SEED)
    model.fit(features[train], labels[train])
    validation_scores = model.predict_proba(features[validation])[:, 1]
    threshold = select_threshold(labels[validation], validation_scores, max_fpr)
    test_scores = model.predict_proba(features[test])[:, 1]

    report = {
        "dataset_sha256": file_sha256(path),
        "seed": SEED,
        "scikit_learn_version": sklearn.__version__,
        "cleaning": cleaning,
        "splits": {
            name: {
                "rows": len(index),
                "domains": len(group_sets[name]),
                "phishing_rows": int(sum(labels[index])),
            }
            for name, index in partitions.items()
        },
        "validation_max_fpr": max_fpr,
        "validation": threshold_metrics(labels[validation], validation_scores, threshold),
        "test": {
            "roc_auc": float(roc_auc_score(labels[test], test_scores)),
            "average_precision": float(average_precision_score(labels[test], test_scores)),
            "default": threshold_metrics(labels[test], test_scores, 0.5),
            "selected": threshold_metrics(labels[test], test_scores, threshold),
        },
    }
    if external_path is not None:
        report["external"] = evaluate_external(
            external_path, domain_key, set(groups), model, threshold
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="UCI CSV or its original ZIP")
    parser.add_argument(
        "--external-csv",
        type=Path,
        help="Independent CSV with URL and UCI-style label columns (0 phishing, 1 legitimate)",
    )
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-validation-fpr", type=float, default=0.01)
    args = parser.parse_args()
    if not 0 <= args.max_validation_fpr <= 1:
        parser.error("--max-validation-fpr must be between 0 and 1")
    result = evaluate(args.dataset, args.max_validation_fpr, args.external_csv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
