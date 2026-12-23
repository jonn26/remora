"""Offline measurement of stored energy from calibrated cap terminal voltages.
Input CSV columns t_s,cap_V. Use only matched no-excitation records for --dark.
"""
import csv,math,sys,argparse,json

def analyze(samples,c):
    if not math.isfinite(c) or c<=0:raise ValueError("C must be finite and positive")
    if len(samples)<2:raise ValueError("need at least two samples")
    t,v=zip(*samples)
    if not all(math.isfinite(x) for x in (*t,*v)) or min(v)<0 or max(v)>4.5:
        raise ValueError("expected finite timestamps and calibrated CAP volts in the 0 to 4.5 V study range")
    if not all(b>a for a,b in zip(t,t[1:])):raise ValueError("timestamps must strictly increase")
    dt=t[-1]-t[0]
    e=[c*x*x/2 for x in v]
    tbar=math.fsum(t)/len(t)
    ebar=math.fsum(e)/len(e)
    # Use net endpoints for energy accounting. Compare against the fitted slope for nonlinearity.
    fit=math.fsum((x-tbar)*(y-ebar) for x,y in zip(t,e))/math.fsum((x-tbar)**2 for x in t)
    # Integral of V^2 given piecewise linear V between samples.
    v2=math.fsum((y-x)*(a*a+a*b+b*b)/3 for (x,a),(y,b) in zip(samples,samples[1:]))/dt
    return dict(seconds=dt,samples=len(t),C_F=c,start_V=v[0],end_V=v[-1],rms_V=math.sqrt(v2),
                delta_J=e[-1]-e[0],net_storage_uW=1e6*(e[-1]-e[0])/dt,
                slope_fit_uW=1e6*fit,divider_uW=v2*1e6/990000)

def report(on,c,dark=None):
    r=analyze(on,c)
    if dark is not None:
        d=analyze(dark,c)
        if abs(r['rms_V']-d['rms_V'])>0.05:raise ValueError("match dark-run RMS voltage within 50 mV for this screen")
        if d['net_storage_uW']>0:raise ValueError("positive dark slope, check source or dielectric recovery")
        r['dark_net_uW']=d['net_storage_uW']
        r['estimated_added_DC_uW']=r['net_storage_uW']-d['net_storage_uW']
    return r

def load(path):
    with open(path,encoding='utf-8-sig') as f:return [(float(a['t_s']),float(a['cap_V'])) for a in csv.DictReader(f)]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace')
    p.add_argument('--farads',type=float,required=True,help='measured effective capacitance')
    p.add_argument('--dark')
    opt=p.parse_args()
    try:print(json.dumps(report(load(opt.trace),opt.farads,load(opt.dark) if opt.dark else None),indent=2))
    except (ValueError,KeyError,OSError) as exc:sys.exit(str(exc))
