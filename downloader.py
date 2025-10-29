import csv
import time
from pathlib import Path
import requests

INPUT_FILE = "sa2_links.csv"
URL_COLUMN = "Download"
OUT_DIR = Path("downloads")
HTML_DIR = OUT_DIR / "_html_responses"
LOG_FILE = OUT_DIR / "download_log.csv"

OUT_DIR.mkdir(exist_ok=True)
HTML_DIR.mkdir(exist_ok=True)

def requests_session_with_retries(retries=3, backoff=0.5):
    s = requests.Session()
    s.retries = retries
    s.backoff = backoff
    return s

def is_csv_content(content_type: str) -> bool:
    if not content_type:
        return False
    ct = content_type.lower()
    return ("text/csv" in ct) or ("application/csv" in ct) or ("application/octet-stream" in ct)

def main():
    s = requests_session_with_retries()

    with open(INPUT_FILE, newline="", encoding="utf-8") as f_in, \
         open(LOG_FILE, "w", newline="", encoding="utf-8") as f_log:

        reader = csv.DictReader(f_in)
        logger = csv.DictWriter(f_log, fieldnames=["url", "status", "http_status", "content_type", "filename", "note"])
        logger.writeheader()

        for row in reader:
            url = row.get(URL_COLUMN, "")
            print(f"Processing URL: {url} {row}")
            if not url or not url.startswith("http"):
                logger.writerow({"url": url, "status": "skip", "note": "not a valid http url"})
                continue

            http_status = None
            content_type = None
            filename = url.split("/")[-1] or "download.csv"

            try:
                head = s.head(url, allow_redirects=True, timeout=15)
                http_status = head.status_code
                content_type = head.headers.get("Content-Type", "")

                # If head blocked, try GET anyway
                do_get = True
                if http_status and 200 <= http_status < 300 and is_csv_content(content_type):
                    do_get = True  # content looks like CSV
                elif http_status and 400 <= http_status < 600:
                    logger.writerow({"url": url, "status": "error", "http_status": http_status, "content_type": content_type, "filename": "", "note": "HEAD not OK"})
                    continue

                # GET the file download
                r = s.get(url, stream=True, timeout=30)
                http_status = r.status_code
                content_type = r.headers.get("Content-Type", "")

                if 200 <= r.status_code < 300 and is_csv_content(content_type):
                    path = OUT_DIR / filename
                    with open(path, "wb") as fout:
                        for chunk in r.iter_content(chunk_size=8192):
                            if chunk:
                                fout.write(chunk)
                    logger.writerow({"url": url, "status": "downloaded", "http_status": http_status, "content_type": content_type, "filename": filename, "note": ""})
                else:
                    html_path = HTML_DIR / (filename.replace(".csv", "") + ".html")
                    try:
                        body = r.content
                        html_path.write_bytes(body)
                    except Exception:
                        pass
                    note = "non-csv response" if r.ok else "http error"
                    logger.writerow({"url": url, "status": "skipped", "http_status": http_status, "content_type": content_type, "filename": str(html_path), "note": note})
            except Exception as e:
                logger.writerow({"url": url, "status": "error", "http_status": http_status, "content_type": content_type, "filename": "", "note": str(e)})

            # be a good netizen :)
            time.sleep(0.2)

if __name__ == "__main__":
    main()