from pathlib import Path
import math
from concurrent.futures import ThreadPoolExecutor

base = Path(__file__).resolve().parent / "inputs"
import st


def build(
    c=6.8,
    bias=0,
    mode="frozen",
    trim=0,
    corner="middle",
    i1=False,
    rret=0,
    cm=0,
    conn="cold",
    **kw,
):
    d = st.deck("U", mode, corner, 4, bias, c7=8.2, cap=c, **kw)
    if trim:
        d.append(f"C8 PB 0 {trim}p")
    if i1:
        i1file = (
            (base / "I1.cir")
            .read_text()
            .split("Rrx3")[0]
            .splitlines()[1:]
        )
        d = [s for s in d if not s.startswith(("Vmodd", "Rgend"))]
        for s in i1file:
            if s[0] in "RCL":
                s = s[0] + "i1_" + s[1:]
            if s.startswith("Vsrc"):
                s = "Vsrc src 0 DC 0 AC 5"
            d.append(
                " ".join(
                    {"pump": "D_PUMP", "dr": "D_REF", "tap": "itap"}.get(w, w)
                    for w in s.split()
                )
            )
    if cm:
        d.append(f"Ccm {'D_REF' if conn == 'cold' else 'NEGBAT'} 0 {cm}p")
    if rret or conn != "cold":
        d = [s.replace("D_REF", "NEGBAT") if s.startswith("Vdcd ") else s for s in d]
        d.append(f"Rret NEGBAT D_REF {rret or 0.001}")
    return d
