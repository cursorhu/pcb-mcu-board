import argparse
import concurrent.futures
import hashlib
import html
import json
import re
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def fetch_document(entry, directory):
    record = dict(entry)
    record["retrieved_at"] = datetime.now(timezone.utc).isoformat()
    try:
        source_url = entry["url"]
        if entry.get("catalog_page"):
            with urllib.request.urlopen(source_url, timeout=40) as response:
                page_text = response.read().decode("utf-8")
            page_path = directory / (entry["id"] + "-catalog.html")
            page_path.write_text(page_text, encoding="utf-8")
            matches = re.findall(r'https://atta\.szlcsc\.com/[^"<>\s]+\.pdf', html.unescape(page_text))
            if not matches:
                raise ValueError("Catalog page contains no PDF URL")
            source_url = matches[0]
        record["document_url"] = source_url
        target = directory / (entry["id"] + ".pdf")
        partial = directory / (entry["id"] + ".download")
        subprocess.run([
            "curl", "-fSL", "--retry", "2", "--connect-timeout", "20", "--max-time", "180",
            source_url, "-o", str(partial),
        ], check=True, capture_output=True)
        if partial.read_bytes()[:5] != b"%PDF-":
            raise ValueError("Response is missing the PDF signature")
        metadata = subprocess.run(["pdfinfo", str(partial)], check=True, capture_output=True, text=True).stdout
        partial.replace(target)
        text_path = target.with_suffix(".txt")
        subprocess.run(["pdftotext", "-layout", str(target), str(text_path)], check=True, capture_output=True)
        metadata_path = target.with_suffix(".pdfinfo.txt")
        metadata_path.write_text(metadata, encoding="utf-8")
        record.update({
            "status": "downloaded-and-pdf-validated",
            "path": str(target),
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "bytes": target.stat().st_size,
        })
    except Exception as error:
        record.update({"status": "failed", "error": str(error)})
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--directory", type=Path, default=Path("docs/evidence"))
    arguments = parser.parse_args()
    arguments.directory.mkdir(parents=True, exist_ok=True)
    entries = json.loads(arguments.manifest.read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        records = list(executor.map(lambda entry: fetch_document(entry, arguments.directory), entries))
    report = arguments.directory / (arguments.manifest.stem + "-results.json")
    report.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for record in records:
        print(record["id"], record["status"], record.get("error", record.get("sha256", "")))
    return 1 if any(record["status"] == "failed" for record in records) else 0


if __name__ == "__main__":
    raise SystemExit(main())
