"""Optional maintainer utility. Run from project root as python -m tools.rebuild_uk08.
Only reads the two pinned public synthetic files. No workspace or user files.
"""
import concurrent.futures
import csv
from hashlib import sha256
import io
from pathlib import Path
import random
import tempfile
import urllib.request

import duckdb

from ledgersense.baseline import freeze, SOURCE, SAMPLE
from ledgersense.uk_source import FROZEN, EXCLUDED

URL = "https://huggingface.co/datasets/JALAPENO11/megathon-green-insights-synthetic/resolve/b63103d333a49fd2b4f9976e355abb89b2d623d4/"
SIZES = {"transactions":431139736, "transaction_labels":229764106}
N = 1_000_000


def download(folder, name):
    size = SIZES[name]
    target = folder / (name + ".parquet")
    # Only the first row group and footer are accessed. Never publish a partial file.
    with target.open("xb") as out:
        for lo, hi in ((0,9999999),(10000000,19999999),(size-524288,size-1)):
            req = urllib.request.Request(URL+"data/"+target.name, headers={"Range":f"bytes={lo}-{hi}"})
            with urllib.request.urlopen(req, timeout=120) as response:
                if response.status != 206 or response.headers.get("Content-Range") != f"bytes {lo}-{hi}/{size}":
                    raise ValueError("Unexpected public file range")
                data = response.read(hi-lo+2)
                if len(data) != hi-lo+1:
                    raise ValueError("Incomplete range")
                out.seek(lo)
                out.write(data)
    return target


def select(db, path, fields, chosen):
    cur = db.execute(f"SELECT transaction_id,{fields} FROM read_parquet(?) LIMIT {N}", [str(path)])
    result = {}
    for begin in range(0, N, 10000):
        data = cur.fetchmany(10000)
        if len(data) != 10000:
            raise ValueError("Unexpected source size")
        for i,(key,*values) in enumerate(data,begin+1):
            if key != f"T{i:010d}":
                raise ValueError("Unexpected ID ordering")
            if i in chosen:
                result[i] = values
    return result


def rebuild(folder):
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        tx, labels = pool.map(lambda name: download(folder,name), SIZES)
    chosen = set(random.Random(42).sample(range(1,N+1),20000))
    with duckdb.connect(config={"threads":1}) as db:
        a = select(db, tx, "customer_id,merchant_description,debit_credit", chosen)
        b = select(db, labels, "category,merchant_key,merchant_brand", chosen)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow("ordinal customer text side category key brand".split())
    for i in sorted(chosen):
        writer.writerow([i,*a[i],*b[i]])
    rows, excluded = freeze(buf.getvalue().encode(), source=SOURCE)
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    result = out.getvalue().encode()
    if excluded != EXCLUDED or sha256(result).hexdigest() != FROZEN:
        raise ValueError("Rebuilt sample differs from pinned audit")
    if SAMPLE.exists():
        if SAMPLE.read_bytes().replace(b"\r\n",b"\n") != result:
            raise ValueError("Local fixture changed")
    else:
        with SAMPLE.open("xb") as f:
            f.write(result)
    print("Verified", len(rows), FROZEN)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        rebuild(Path(tmp))
