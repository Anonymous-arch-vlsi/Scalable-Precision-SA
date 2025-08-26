# genus_report_parser.py
from pathlib import Path
from typing import Optional, Dict

QOR_RPT   = "<file name>"
POWER_RPT = "<file name>"
TIME_RPT  = "<file name>"

def parse_area(qor_rpt: str = QOR_RPT) -> Optional[float]:

    p = Path(qor_rpt)
    if not p.exists():
        return None
    with p.open("r", errors="ignore") as f:
        for line in f:
            if "Total Area (Cell+Physical+Net)" in line:
                parts = line.split()
                try:
                    return float(parts[-1])
                except ValueError:
                    return None
    return None

def parse_power(power_rpt: str = POWER_RPT) -> Optional[float]:

    p = Path(power_rpt)
    if not p.exists():
        return None
    with p.open("r", errors="ignore") as f:
        for line in f:
            if "Subtotal" in line:
                parts = line.split()
                try:
                    return float(parts[-2])
                except ValueError:
                    return None
    return None

def parse_delay(time_rpt: str = TIME_RPT) -> Optional[float]:
    p = Path(time_rpt)
    if not p.exists():
        return None
    lines = p.read_text(errors="ignore").splitlines()
    for line in lines:
        if "Data Path:-" in line:
            try:
                return float(line.strip().split()[-1])
            except ValueError:
                return None
    return None

def parse_genus_reports(
    qor_rpt: str = QOR_RPT,
    power_rpt: str = POWER_RPT,
    time_rpt: str = TIME_RPT
) -> Dict[str, Optional[float]]:
    """
    Convenience wrapper returning a dict with 'area', 'power', 'delay'.
    """
    return {
        "area":  parse_area(qor_rpt),
        "power": parse_power(power_rpt),
        "delay": parse_delay(time_rpt),
    }
