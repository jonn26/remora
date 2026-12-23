import csv
from compare import base, build, st, math, ThreadPoolExecutor


def ring(args):
    bias, emf, port, i1, step, rs = args
    loss = 0
    d = build(mode="direct", bias=bias, i1=i1)
    d = [
        s.replace(" .40614", " " + str(0.40614 + loss))
        if s.startswith("Rwire")
        else s.replace("rs=.12 ", f"rs={rs} ")
        for s in d
    ]
    if port != "removed":
        with (base / "Coupling.csv").open() as file:
            row = next(
                r
                for r in csv.DictReader(file)
                if r["model"] == "P1"
                and (float(r["D_mm"]), float(r["foil_um"]), float(r["z_mm"]))
                == (76, 70, 37.5)
            )
        lp, mp, eddy, rp, c, dl = [
            float(row[k])
            for k in (
                "L_nH",
                "Mcorr_nH",
                "main_open_mOhm",
                "R_mOhm",
                "overlap_pF",
                "dL_main_nH",
            )
        ]
        lm = 2860.154375 + dl
        d = [
            f"Lcoil HOT rw {lm}n"
            if s.startswith("Lcoil ")
            else f"Rwire rw 0 {0.40614 + eddy * 0.001}"
            if s.startswith("Rwire ")
            else s
            for s in d
        ]
        d += [
            f"Lp1 p_one lp {lp}n",
            f"Rp1 lp 0 {rp}m",
            f"Kp1 Lcoil Lp1 {mp / math.sqrt(lm * lp)}",
            f"Cover p_one 0 {c / 4}p",
            f"Rover p_one 0 {1 / (2 * math.pi * 6.78e6 * c * 1e-12 / 4 * 0.02)}",
        ]
        if port == "50ohm":
            d += ["Cport p_one linkport 99p", "Rport linkport 0 50"]
    a = st.run(d)
    f = a["peak_Hz"]
    for i, s in enumerate(d):
        if s.startswith("Iin "):
            d[i] = f"Bin 0 HOT I=time<8u ? 0.1u*sin({2 * math.pi * f}*time+0.7) : 0"
        if s.startswith(("Vmodd ", "Vsrc ")):
            d[i] = " ".join(s.split()[:3]) + f" sin(0 {emf} {2 * f})"
    d += [
        ".options reltol=1e-5 abstol=0.01p method=trap plotwinsize=0",
        ".save v(hot) v(vc)",
        f".tran {step}n 66u 0 {step}n",
        ".meas tran vp pp v(vc) from=10u to=15u",
    ]
    ts = range(12, 63, 10)
    for t in ts:
        d += [f".meas tran a{t} pp v(hot) from={t}u to={t + 3}u"]
    z = st.run(d, False)
    amps = [z[f"a{t}"] / 2 * 1000 for t in ts]
    return (
        args,
        f,
        a["Q"],
        z["vp"],
        [round(x, 6) for x in amps],
        round(math.log(amps[4] / amps[2]) / 20e-6),
    )


if __name__ == "__main__":
    jobs = [(20.5, 5, p, False, 0.5, 0.12) for p in ("removed", "open", "50ohm")] + [
        (20.5, 5, "removed", True, 0.5, 0.12),
        (10, 5, "50ohm", True, 0.5, 0.12),
        (10, 5, "50ohm", False, 0.5, 0.12),
    ]
    with ThreadPoolExecutor(3) as ex:
        for x in ex.map(ring, jobs):
            print(*x, flush=True)
