from __future__ import annotations

import csv
from typing import IO, Iterator


def stream_csv_rows(stream: IO[str], *, encoding: str = "utf-8") -> Iterator[dict[str, str]]:
    reader = csv.DictReader(stream)
    for row in reader:
        yield row
