"""Exploratory static-grid forecast using the companion reduced model."""
from pathlib import Path
import csv, hashlib, itertools, sys
import numpy as np
import scipy
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
SRC = HERE
assert hashlib.sha256((SRC/'model.py').read_bytes()).hexdigest() == '0711c56b1ba523238212e553d3d6f3a0a2b4f62ce8b1653df5e44c0300768428'
sys.path.insert(0, str(SRC))
import model
WORLDS = dict(model.WORLDS, V1=(1204.9,195,25,1,1), V2=(1205.05,185,3,0,3),
              V3=(1204.95,200,50,0,1), V4=(1205.1,182,5,1,3))
STEP = 5.0  # mV, drive coordinate
WINDOWS = [2,4,8]
TIMES = np.array([t+j for t in [.5]+WINDOWS for j in [-.01,0,.01]])  # ms
RADIUS = .0002  # bias volts
def sample(m, E, u, method='LSODA'):
    v = u*(1 + model.R4/m.rb)
    def rhs(t,x):
        a,b,*_ = m.flow(E,x[0],x[1])
        return [a/1000,b/1000]
    def path(sign):
        sol = solve_ivp(rhs,(0,TIMES[-1]),(v,u+sign*.050),t_eval=TIMES,method=method,
                        rtol=2e-12,atol=2e-13)
        assert sol.success and sol.y.shape==(2,len(TIMES))
        return sol.y[1]-u
    a,b = path(1),path(-1)
    def D(j):
        return (a[j]-b[j])/2
    def bounds(j):
        return ((min(a[j:j+3])-max(b[j:j+3]))/2-RADIUS,
                (max(a[j:j+3])-min(b[j:j+3]))/2+RADIUS)
    readings=[]
    L0,H0=bounds(0)
    for j,end in enumerate(WINDOWS,1):
        k=3*j
        L1,H1=bounds(k)
        assert D(1)>D(k+1)>0 and L0>H1>0
        rate=np.log(D(1)/D(k+1))/(end-.5)
        assert abs(D(1)*np.exp(-rate*(end-.5))-D(k+1)) < 1e-14
        readings.append(dict(end_ms=end,rate=rate,lo=np.log(L0/H1)/(end-.5),
            hi=np.log(H0/L1)/(end-.5) if L1>0 else np.inf,
            midpoint8_uV=(a[-2]+b[-2])*5e5, d05=D(1), d_end=D(k+1)))
    return readings

def ahead(rates, power=2):
    # Fit the three latest points at -2 step, -step, 0. No future data or threshold.
    if not all(np.isfinite(r) for r in rates): return np.inf
    a,b,c=[r**power for r in rates]
    if not a>b>c>0: return np.inf
    return STEP*(2*(a+b+c)/(3*(a-c))-1)

def forecasts(seq, power=2):
    for i in range(2,len(seq)):
        w=seq[i-2:i+1]
        dist=ahead([q['rate'] for q in w],power)
        if 0<dist<=2*STEP:
            yield i,dist

def run():
    print('Versions',sys.version.split()[0],np.__version__,scipy.__version__)
    # Analytic controls and known nominal reference
    assert abs(ahead(np.sqrt([17,12,7]))-7)<1e-12
    assert not list(forecasts([{'rate':.1}]*4))
    # A smooth, strictly positive rate. The single state always has a unique stable equilibrium.
    x=np.arange(850,1101,5)
    gap=1000-x
    rates=.03*np.sqrt(.2+.5*(gap+np.sqrt(gap**2+1.)))
    ix,d=next(forecasts([dict(rate=r) for r in rates]))
    assert min(rates)>0
    print('No-jump control: alert at',x[ix],'predicts',x[ix]+d,'mV. Minimum rate',min(rates))
    samples=[]; outcomes=[]; disagreement=[]
    for name,world in WORLDS.items():
        m=model.Receiver(world,True)
        folds=m.locate()['folds']
        assert len(folds)==2
        for direction,fold,bracket in [(1,folds[0],m.edges[:2]),(-1,folds[1],m.edges[-2:])]:
            F=fold['E_V']*1000
            if name=='T':
                u=brentq(lambda x:m.curve(x)[0]-(F-direction*2)/1000,*bracket)
                z=sample(m,(F-direction*2)/1000,u)[0]
                print('CR160 midpoint at 8ms',direction,z['midpoint8_uV'])
                assert abs(z['midpoint8_uV']-(151 if direction==1 else -204))<1
            for shift in [0,2.5]:
                by_window={end:[] for end in WINDOWS}
                for e in np.arange(850+shift,1100.1,STEP)[::direction]:
                    # Ground-truth simulator stops at branch loss. Forecaster never sees F.
                    if direction*(F-e)<=0: break
                    u=brentq(lambda x:m.curve(x)[0]-e/1000,*bracket)
                    paths=sample(m,e/1000,u)
                    for z in paths:
                        rec=dict(world=name,direction=direction,shift=shift,E_mV=e,u_V=u,**z)
                        by_window[z["end_ms"]].append(rec); samples.append(rec)
                    if name=='T' and direction*(F-e)<23:
                        alt=sample(m,e/1000,u,'Radau')
                        disagreement.extend(abs(a['rate']-b['rate']) for a,b in zip(paths,alt))
                for end,seq in by_window.items():
                    for power in ([2,1] if end==2 else [2]):
                        result=dict(world=name,direction=direction,shift=shift,end_ms=end,
                                    power=power,fold_mV=F,first_mV=None,lead_mV=None,
                                    predicted_mV=None,error_mV=None,robust_at_first=False,
                                    earlier_possible=False,first_certain_mV=None,certain_lead_mV=None)
                        for j in range(2,len(seq)):
                            e=seq[j]['E_mV']
                            window=seq[j-2:j+1]
                            d=ahead([s['rate'] for s in window],power)
                            corners=[ahead(r,power) for r in itertools.product(*[(s['lo'],s['hi']) for s in window])]
                            # Finite, ordered corners imply a strictly ordered box.
                            # The zero estimate is fractional-linear in the powered rates.
                            sure=all(0<c<=2*STEP for c in corners)
                            if sure and result['first_certain_mV'] is None:
                                result.update(first_certain_mV=e,certain_lead_mV=direction*(F-e))
                            if result['first_mV'] is None:
                                if 0<d<=2*STEP:
                                    result.update(first_mV=e,lead_mV=direction*(F-e),
                                                  predicted_mV=e+direction*d,error_mV=e+direction*d-F,
                                                  robust_at_first=sure)
                                elif any(0<c<=2*STEP for c in corners):
                                    result['earlier_possible']=True
                        outcomes.append(result)
    print('stations',len(samples)//len(WINDOWS),'max nominal LSODA/Radau difference per ms',max(disagreement))
    assert max(disagreement)<1e-6
    for label,rows in [('stations',samples),('forecasts',outcomes)]:
        with (HERE/f'{label}.csv').open('w') as out:
            writer=csv.DictWriter(out,fieldnames=rows[0])
            writer.writeheader();writer.writerows(rows)
    for p in [2,1]:
        for direction in [1,-1]:
            selected=[r for r in outcomes if r['power']==p and r['direction']==direction and r['end_ms']==2]
            alerted=[r for r in selected if r['first_mV'] is not None]
            print(p,direction,'alerts',len(alerted),'of',len(selected))
            if alerted:
                err=[abs(r['error_mV']) for r in alerted]
                print('median and max absolute error mV',np.median(err),max(err),'within 2 mV',sum(a<=2 for a in err),
                      'robust at first',sum(r['robust_at_first'] for r in alerted))
if __name__=='__main__': run()
