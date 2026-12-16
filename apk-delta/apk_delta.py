"""Compare compressed file sizes in two APKs without extracting them."""
import argparse
import json
import zipfile
from pathlib import Path


def inspect_archive(path):
    with zipfile.ZipFile(path) as archive:
        entries = {}
        for item in archive.infolist():
            if item.is_dir():
                continue
            if item.filename in entries:
                raise ValueError(f"duplicate entry {item.filename!r} in {path}")
            entries[item.filename] = item.compress_size
        return path.stat().st_size, entries


def compare(before, after):
    old_size, old = inspect_archive(before)
    new_size, new = inspect_archive(after)
    changes = []
    for name in old.keys() | new.keys():
        delta = new.get(name, 0) - old.get(name, 0)
        if delta or name not in old or name not in new:
            status = "added" if name not in old else "removed" if name not in new else "resized"
            changes.append(dict(name=name, status=status, delta=delta))
    changes.sort(key=lambda entry: (-abs(entry["delta"]), entry["name"]))
    total = new_size - old_size
    return dict(before=old_size, after=new_size, delta=total,
                overhead_delta=total - sum(e["delta"] for e in changes),
                changes=changes)


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    parser.add_argument("--max-growth", type=int, metavar="BYTES",
                        help="exit 1 if total growth exceeds this many bytes")
    options = parser.parse_args(args)
    try:
        report = compare(options.before, options.after)
    except (OSError, ValueError, zipfile.BadZipFile, NotImplementedError) as exc:
        parser.error(str(exc))
    if options.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"APK {report['before']:,} → {report['after']:,} bytes ({report['delta']:+,})")
        print(f"Archive overhead {report['overhead_delta']:+,} bytes")
        for item in report["changes"]:
            print(f"{item['delta']:+12,}  {item['status']:8} {ascii(item['name'])}")
    return int(options.max_growth is not None and report["delta"] > options.max_growth)


if __name__ == "__main__":
    raise SystemExit(main())
