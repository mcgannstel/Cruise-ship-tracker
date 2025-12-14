# schedule_parser.py
import pdfplumber
from datetime import datetime
import re


def parse_dt(date_str: str, time_str: str):
    """
    date_str: '26/10/2025'
    time_str: '08:00'
    returns Python datetime or None
    """
    if not date_str or not time_str:
        return None
    date_str = date_str.strip()
    time_str = time_str.strip().replace("\n", " ")
    try:
        return datetime.strptime(f"{date_str} {time_str}", "%d/%m/%Y %H:%M")
    except ValueError:
        return None


def extract_schedule_rows(pdf_path: str, source_file: str):
    rows_out = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for r in table:
                    if not r or len(r) < 8:
                        continue

                    # r looks like:
                    # ['1','Carnival Splendor','AQ5','26/10/2025','08:00','26/10/2025','18:00','3012']

                    first = (r[0] or "").strip()

                    # Keep only data lines that start with a number
                    if not re.fullmatch(r"\d+", first):
                        continue

                    vessel = (r[1] or "").strip()
                    berth = (r[2] or "").strip()
                    date_in = (r[3] or "").strip()
                    time_in = (r[4] or "").strip()
                    date_out = (r[5] or "").strip()
                    time_out = (r[6] or "").strip()
                    pax = (r[7] or "").strip()

                    arrival_dt = parse_dt(date_in, time_in)
                    departure_dt = parse_dt(date_out, time_out)

                    pax_max = None
                    if pax and pax.isdigit():
                        pax_max = int(pax)

                    if vessel:  # must have vessel name
                        rows_out.append(
                            {
                                "vessel_name": vessel,
                                "berth": berth or None,
                                "arrival_dt": arrival_dt,
                                "departure_dt": departure_dt,
                                "pax_max": pax_max,
                                "source_file": source_file,
                            }
                        )

    return rows_out
