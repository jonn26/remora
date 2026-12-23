"""CR160 reduced model. Use one process, one numerical thread. Units SI unless labeled."""
import os
for _key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'BLIS_NUM_THREADS',
             'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_key] = '1'

import math
from functools import lru_cache
from itertools import product
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

WORLDS = dict(T=(1205,200,10,0,2), H1=(1205,190,10,0,2), H2=(1205,200,50,1,2),
              H3=(1205,180,1,1,2), H4=(1205.1,200,10,0,3))
L, r, CF, CS, R4, VD = 153e-6, .322, 470e-12, 10e-9, 1e5, 1.
LOW = 1 / (1/54.9e3 + 1/1e7)
RB = 5.4e6 + LOW
DIV = RB/LOW
T = np.array([.5,1,2,4,8,16,32,64])
WT = (np.r_[np.diff(T),0]+np.r_[0,np.diff(T)])*.5
OBS = T[:,None] + np.array([-.01,0.,.01])
CHECK = [650.,675.,700.]
RAD = dict(u=.0002,V=.001)
MODES = dict(primary=(1,True,.02), exact=(0,False,.02), double_radius=(2,True,.02),
             double_guard=(1,True,.04))
GOOD, BAD, MAYBE = 'pass','defeat','unresolved'


def combine(labels):
    labels = list(labels)
    return BAD if BAD in labels else GOOD if labels and all(x == GOOD for x in labels) else MAYBE


def need(test, msg):
    if not test:
        raise ArithmeticError(msg)


def clean(x):
    if isinstance(x, (complex,np.complexfloating)):
        return [float(x.real),float(x.imag)]
    if isinstance(x,dict):
        return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple,np.ndarray)):
        return [clean(v) for v in x]
    return x.item() if isinstance(x,np.generic) else x


# Interval subdivision bounds the signs of the first two derivatives of E^2/2.
# Widen the smooth library power by 1e-13 relative. Float constants of the model
# are held fixed. This is a numerical sign audit, not a proof about libm.
class Box:
    def __init__(self, lo, hi):
        self.a = math.nextafter(lo, -math.inf)
        self.b = math.nextafter(hi, math.inf)

    def __add__(self, y):
        return Box(self.a+y.a,self.b+y.b) if isinstance(y,Box) else Box(self.a+y,self.b+y)

    __radd__ = __add__

    def __neg__(self):
        return Box(-self.b,-self.a)

    def __sub__(self,y):
        return self+(-y)

    def __rsub__(self,y):
        return y+(-self)

    def __mul__(self,y):
        vals = ([self.a*y.a,self.b*y.b,self.a*y.b,self.b*y.a]
                if isinstance(y,Box) else [self.a*y,self.b*y])
        return Box(min(vals), max(vals))

    __rmul__ = __mul__

    def inverse(self):
        need(self.a>0, 'ambiguous denominator')
        return Box(1/self.b,1/self.a)

    def __truediv__(self,y):
        return self * (y.inverse() if isinstance(y,Box) else Box(1/y,1/y))

    def __rtruediv__(self,y):
        return y*self.inverse()

    def __pow__(self,y):
        need(y<0 and self.a>0,'power interval')
        return Box(self.b**y*(1-1e-13),self.a**y*(1+1e-13))

    def definite(self):
        return self.a>0 or self.b<0


def network(u, derivatives=False):
    n = .628092
    y = 189.73512*(1+u/2.35455)**(-n)
    t = 15/(15+5.87088+y)
    C = (102.9+1+15*(1-t)+.06)*1e-12
    g = 1.25e-6*t*t + r*r/44e6
    if not derivatives:
        return g,C
    m = n*y/(15+5.87088+y)
    tp = t*m/(2.35455+u)
    tpp = tp*(2*m-n-1)/(2.35455+u)
    return g,C,2.5e-6*t*tp,-15e-12*tp,2.5e-6*(tp*tp+t*tpp),-15e-12*tpp


def eigensystem(J):
    ev = sorted(np.linalg.eigvals(J),key=lambda z:z.real,reverse=True)
    slow = ev[0].real
    tag = ('marginal' if abs(slow)<1e-6 else
           'stable' if slow<0 else 'saddle' if ev[1].real<0 else 'unstable')
    return dict(J_per_s=J, lambda_per_s=[complex(x) for x in ev], kind=tag,
                tau_ms=-1000/slow if tag=='stable' else None)


def flags(E,u):
    return [key for key,v in [('E_gt_1',E>1),('u_lt_25',u<25),('u_outside_fit',u<10 or u>200)] if v]


class Receiver:
    def __init__(self,world,fine):
        f,Q,rd,b,h = world
        self.w = 2*math.pi*f*1000
        self.R = 2*math.pi*1.2e6*L/Q
        self.Z = complex(self.R,self.w*L)
        self.z = abs(self.Z)
        self.y = 1/self.Z
        self.rd = rd*1000.
        self.rb = 1/(1/RB+b/44e6)
        self.ap = (1+(R4+self.rd)/self.rb)/r
        self.k = 2*r*r/self.rd
        self.fine = fine
        self.xtol = 2e-13 if fine else 1e-10

    def curve(self,u):
        g,C,g1,c1,g2,c2 = network(u,True)
        H,B = g+self.y.real,self.w*C+self.y.imag
        A = VD/r+self.ap*u
        p,q = H*A+2*r*u/self.rb,B*A
        p1,q1 = H*self.ap+g1*A+2*r/self.rb,B*self.ap+self.w*c1*A
        p2,q2 = 2*self.ap*g1+g2*A,self.w*(2*self.ap*c1+c2*A)
        a = (p*p1+q*q1)*(self.z**2)
        b = (p1*p1+p*p2+q1*q1+q*q2)*(self.z**2)
        if isinstance(u,Box):
            return a,b
        E = math.hypot(p,q)*self.z
        slope = a/E
        return E,slope,(b-slope*slope)/E

    def locate(self):
        roots,brackets = [],[]
        counts = dict(slope=0,curvature=0)
        step = 1 if self.fine else 3
        stack = [(x,x+step) for x in range(1,100,step)]
        while stack:
            l,h = stack.pop()
            a,b = self.curve(Box(l,h))
            if a.definite():
                counts['slope']+=1
            elif b.definite():
                counts['curvature']+=1
                if self.curve(l)[1]*self.curve(h)[1]<=0:
                    root = brentq(lambda u:self.curve(u)[1],l,h,xtol=self.xtol)
                    if all(abs(root-x)>1e-9 for x in roots):
                        roots.append(root)
                        brackets.append([l,h,b.a,b.b])
            else:
                need(h-l>1e-8,'undecided derivative')
                mid = (l+h)*.5
                stack.extend([(l,mid),(mid,h)])
        self.edges = [1.]+sorted(roots)+[100.]
        flanks = [self.state((l+h)*.5) for l,h in zip(self.edges,self.edges[1:])]
        folds = [self.state(u) for u in sorted(roots)]
        for fold in folds:
            need(abs(fold['slope'])<1e-9 and abs(fold['curvature_per_V'])>1e-8 and
                 fold['kind']=='marginal' and fold['lambda_per_s'][1].real<0,'ambiguous fold')
        for x in flanks:
            need(x['kind']==('stable' if x['slope']>0 else 'saddle'),'ambiguous flank')
        return dict(folds=folds,flanks=flanks,segments=counts,
                    brackets_u_and_half_E2_second=sorted(brackets),
                    endpoint_E_V=[self.curve(u)[0] for u in (1.,100.)])

    def equilibria(self,E):
        out=[]
        for i,(l,h) in enumerate(zip(self.edges,self.edges[1:])):
            residual = lambda u:self.curve(u)[0]-E
            if residual(l)*residual(h)<=0:
                u=brentq(residual,l,h,xtol=self.xtol)
                if not out or abs(u-out[-1]['u_V'])>1e-8:
                    x=self.state(u,E)
                    x['segment']=i
                    out.append(x)
        return out

    def flow(self,E,v,u):
        # |E/Z|^2 = (H A + 2rI)^2 + (B A)^2. Strictly increasing for A>0.
        g,C = network(u)
        H,B = self.y.real+g,self.y.imag+self.w*C
        norm = math.hypot(H,B)
        src = E/self.z
        a0 = (v+VD)/r
        excess = src-a0*norm
        if excess<=0:
            A,I = src/norm,0.
        else:
            inc = excess*(src+a0*norm)
            m = a0*(H*(H+self.k)+B*B)
            n = (H+self.k)**2+B*B
            x = inc/(m+math.sqrt(m*m+n*inc))
            A,I = a0+x,r*x/self.rd
        link = (v-u)/R4
        return (I-link)/CF,(link-u/self.rb)/CS,A,I,g,C,r*excess/norm

    def jacobian(self,u,A=None,I=None):
        iv,iu=0.,0.
        if A is not None:
            g,C,g1,c1,_,_ = network(u,True)
            H,B = self.y.real+g,self.y.imag+self.w*C
            p = H*A+2*r*I
            den = p*(H+self.k)+B**2*A
            av = (2*r/self.rd)*p/den
            au = -A*(p*g1+B*self.w*c1*A)/den
            iv,iu = (r*av-1)/self.rd,r*au/self.rd
        return [[(iv-1/R4)/CF,(iu+1/R4)/CF],[1/R4/CS,-(1/R4+1/self.rb)/CS]]

    def point(self,E,v,u):
        dv,du,A,I,g,C,gap=self.flow(E,v,u)
        Y = complex(g+2*r*I/A,self.w*C)
        V = E/(1+self.Z*Y)
        i = Y*V
        need(A>0 and abs(A-abs(V))<1e-9 and
             abs(I-max(r*abs(V)-VD-v,0.)/self.rd)<1e-12,'load residual')
        src = .5*E*i.real
        coil = .5*self.R*abs(i)**2
        shunt = .5*g*A*A
        det = r*A*I
        loss = VD*I+self.rd*I**2+(v-u)**2/R4+u*u/self.rb
        store = CF*v*dv+CS*u*du
        rferr = abs(src-coil-shunt-det)
        dcerr = abs(det-loss-store)
        totalerr = abs(src-coil-shunt-loss-store)
        frac = max(max(rferr,totalerr)/(1e-11+1e-7*abs(src)),dcerr/(1e-11+1e-7*abs(det)))
        need(frac<=1,'power balance')
        return dict(v_V=v,u_V=u,V_peak_V=V,A_V=A,I_A=I,unloaded_gap_V=gap,
                    slow_J=.5*(CF*v**2+CS*u**2),rf_frozen_J=.25*(L*abs(i)**2+C*A*A),
                    power_W=[src,coil,shunt,det,loss,store],
                    power_abs_W=[rferr,dcerr,totalerr],power_fraction=frac)

    def state(self,u,E=None):
        Ec,s,c = self.curve(u)
        E = Ec if E is None else E
        v = (1+R4/self.rb)*u
        x = self.point(E,v,u)
        I,A=x['I_A'],x['A_V']
        need(abs(E-Ec)<1e-10 and abs(I-u/self.rb)<1e-13 and
             min(I*self.rd,x['unloaded_gap_V'])>1e-7,'equilibrium or kink')
        return dict(**x,E_V=E,slope=s,curvature_per_V=c,flags=flags(E,u),
                    **eigensystem(self.jacobian(u,A,I)))

    def off(self):
        return eigensystem(self.jacobian(0))


# Each row is one nominal time, each column one slip on an individual reading.
def pairs(plus,minus):
    data={}
    for ch in RAD:
        p,m = plus[ch],minus[ch]
        D = .5*np.abs(p[:,:,None]-m[:,None,:])
        data[ch]=dict(D_V=D[:,1,1],slip_low_V=D.min(axis=(1,2)),
                      slip_high_V=D.max(axis=(1,2)),half_difference_V=.5*(p[:,1]-m[:,1]))
    return data


def pole(gains,tau):
    # The common equilibrium cancels. Gains may be signed or complex.
    plus={ch:x*np.exp(-(OBS-.5)/tau) for ch,x in gains.items()}
    return pairs(plus,{ch:-x for ch,x in plus.items()})


def scores(data,scale,slip,guard):
    out={}
    for ch,radius in RAD.items():
        x = data[ch]
        a = x['D_V']
        lo = np.maximum(0.,(x['slip_low_V'] if slip else a)-radius*scale)
        hi = (x['slip_high_V'] if slip else a)+radius*scale
        def area(numer,denom):
            return WT[0]+np.dot(WT[1:],numer[1:])/denom[0] if denom[0]>0 else None
        out[ch]=dict(D_bounds_V=[lo,hi], W_ms=area(a,a),
                     W_bounds_ms=[area(lo,hi),area(hi,lo)] if lo[0]>0 else None)
    return out


def contrast(old,new,guard):
    out={}
    for ch in RAD:
        a,b=old[ch],new[ch]
        l,h=a['W_bounds_ms'],b['W_bounds_ms']
        M = None if None in [a['W_ms'],b['W_ms']] else b['W_ms']-1.5*a['W_ms']-.5
        bounds,sign=None,'?'
        if l is not None and h is not None:
            bounds=[h[0]-1.5*l[1]-.5,h[1]-1.5*l[0]-.5]
            sign='+' if bounds[0]>guard else '-' if bounds[1]<-guard else '?'
        out[ch]=dict(M_ms=M,M_bounds_ms=bounds,sign=sign)
    def call(signs):
        return 'silent' if '-' in signs else 'warn' if set(signs)=={'+'} else '?'
    out['pair']=call([out[ch]['sign'] for ch in RAD])
    out['bias_only']=call([out['u']['sign']])
    return out


def comparisons(records,mode):
    sc=[scores(d,*mode) for d in records]
    return [contrast(a,b,mode[2]) for a,b in zip(sc,sc[1:])]


def calls_decision(calls,base):
    def test(x,target):
        return MAYBE if x=='?' else GOOD if x==target else BAD
    checks = [test(c['pair'],target) for c,target in zip(calls+base,['silent','warn','silent','silent'])]
    need(len(checks)==4,'missing comparison')
    return combine(checks)


def shared_fit(score):
    # For each positive lower i and upper j,
    # log Li + t_i k <= log Uj + t_j k, k=1/tau, in 1/ms.
    low,high=.001,10.
    left,right='domain','domain'
    for ch in RAD:
        lo,hi=score[ch]['D_bounds_V']
        if min(hi)<=0:
            return dict(fit=False,reason='zero upper bound',channel=ch)
        for i,j in product(range(len(T)),repeat=2):
            if lo[i]<=0 or i==j:
                continue
            k=(math.log(hi[j])-math.log(lo[i]))/(T[i]-T[j])
            if i<j and k>low:
                low,left=k,[ch,i,j]
            if i>j and k<high:
                high,right=k,[ch,i,j]
    out=dict(fit=low<=high,k_bounds_per_ms=[low,high],constraints=[left,right],
             signed_width_per_ms=high-low)
    if low<=high:
        k=(low+high)*.5
        gains,slack={},{}
        for ch in RAD:
            lo,hi=score[ch]['D_bounds_V']
            L0=max([math.log(z)+(t-.5)*k for z,t in zip(lo,T) if z>0],default=-math.inf)
            U0=min(math.log(z)+(t-.5)*k for z,t in zip(hi,T))
            gains[ch]=math.exp((L0+U0)*.5 if math.isfinite(L0) else U0-1.)
            d=gains[ch]*np.exp(-k*(T-.5))
            slack[ch]=min(min(d-lo),min(hi-d))
            need(slack[ch]>=-1e-14,'invalid single-pole witness')
        out.update(tau_ms=1/k,gains_V=gains,min_slack_V=slack)
    return out


@lru_cache(None)
def controls():
    c=Receiver(WORLDS['T'],True)
    shape=c.locate()
    states=c.equilibria(1.)
    need([s['kind'] for s in states]==['stable','saddle','stable'] and
         all(abs(s['u_V']-v)<=.01 for s,v in zip(states,[21.432,33.780,59.778])),
         'T reference')
    off=[c.off(),Receiver(WORLDS['H2'],True).off()]
    need(all(abs(o['tau_ms']-t)<=.15 for o,t in zip(off,[57.11,50.82])),'off reference')
    traces=[pole({'u':.05,'V':.12+.16j},tau) for tau in [2,2,8,2]]
    checks=comparisons(traces,MODES['primary'])
    need([x['pair'] for x in checks]==['silent','warn','silent'] and
         all([x[ch]['sign'] for x in checks]==['-','+','-'] for ch in RAD),'synthetic calls')
    return clean(dict(T_1V=states,off=off,synthetic_tau_ms=[2,2,8,2],
                      synthetic=[scores(x,*MODES['primary']) for x in traces],
                      comparisons=checks,passed=True))


def integrate(c,E,start,du,targets,d=0,small=False):
    """Time in ms. Integrate RF input and loss terms as quadratures in microjoules."""
    def rhs(t,y):
        v,u = float(y[0]),float(y[1])
        fv,fu,A,I,g,C,_=c.flow(E,v,u)
        Y = complex(g+2*r*I/A,c.w*C)
        i = E*Y/(1+c.Z*Y)
        return [fv*.001,fu*.001,500*E*i.real,500*c.R*abs(i)**2,500*g*A*A,
                1000*r*A*I,1000*VD*I,1000*c.rd*I**2,1000*(v-u)**2/R4,1000*u*u/c.rb]

    def cutoff(t,y):
        return c.flow(E,float(y[0]),float(y[1]))[-1]

    v0,u0 = start['v_V'],start['u_V']+du
    init = c.point(E,v0,u0)
    scale = 1. if c.fine else 100.
    times = np.array([start['tau_ms'],2*start['tau_ms']]) if small else np.r_[OBS.ravel(),CHECK]
    end=float(times[-1])
    sol = solve_ivp(rhs,(0.,end),[v0,u0]+[0.]*8,method='Radau',dense_output=True,
                    events=cutoff,rtol=2e-11*scale,atol=np.array([1e-13]*2+[1e-11]*8)*scale,
                    max_step=12.5 if c.fine else 25.)
    need(sol.success and sol.status==0 and sol.t[0]==0. and sol.t[-1]==end and
         np.all(np.diff(sol.t)>0) and np.all(np.isfinite(sol.y)) and
         np.all(np.isfinite(sol.t)) and np.all(np.diff(times)>0), 'solver status or grid '+sol.message)
    records = sol.sol(times)
    need(records.shape==(10,len(times)) and np.isfinite(records).all() and
         np.max(abs(records[:2,-1]-sol.y[:2,-1]))<1e-9,'incomplete interpolation')
    t_all=np.r_[sol.t,times]
    y_all=np.column_stack((sol.y,records))
    points=[c.point(E,float(v),float(u)) for v,u in y_all[:2].T]
    power_errors=np.array([x['power_abs_W'] for x in points])
    src,coil,shunt,det,diode,rd,link,bleed=y_all[2:]*1e-6
    change=np.array([x['slow_J']-init['slow_J'] for x in points])
    rf=src-coil-shunt-det
    slow=det-diode-rd-link-bleed-change
    den=np.maximum.reduce([det,diode,rd,link,bleed,abs(change)])
    ratio=abs(slow)/(1e-11+1e-4*den)
    need(np.all(ratio<=1),'integrated slow energy')
    events=sol.t_events[0]
    breaks=np.r_[0.,events,end]
    windows=[[l,h] for l,h in zip(breaks,breaks[1:]) if h>l and
             cutoff(.5*(l+h),sol.sol(.5*(l+h)))<=0.]
    summary=dict(success=sol.success,status=sol.status,nfev=sol.nfev,nodes=len(sol.t),
                 span_ms=[sol.t[0],sol.t[-1]],max_step_ms=max(np.diff(sol.t)),
                 cutoff_windows_ms=windows,off_nodes=sum(x['I_A']==0 for x in points),
                 max_power_fraction=max(x['power_fraction'] for x in points),
                 max_power_abs_W=power_errors.max(axis=0),max_rf_residual_J=max(abs(rf)),
                 max_slow_residual_J=max(abs(slow)),max_slow_fraction=max(ratio),
                 worst_slow_ms=t_all[np.argmax(ratio)],final_integrals_J=records[2:,-1]*1e-6,
                 range_u_V=[min(y_all[1]),max(y_all[1])],
                 range_A_V=[min(x['A_V'] for x in points),max(x['A_V'] for x in points)],
                 range_rf_frozen_J=[min(x['rf_frozen_J'] for x in points),max(x['rf_frozen_J'] for x in points)])
    summary['flags']=sorted(set(sum((flags(E,u) for u in summary['range_u_V']),[])))
    if small:
        return dict(stats=summary,t_ms=times,u_V=records[1],du_V=du)
    # Compare independently to every stable equilibrium at the post-step field.
    costs=[]
    for target in targets:
        a=np.array([target['v_V'],target['u_V']])
        costs.append(np.max(abs(records[:2,-3:].T-a)))
    matched=[i for i,value in enumerate(costs) if value<=.001]
    sign_ok=(d*(targets[0]['u_V']-start['u_V'])>=1 and
             min(d*(records[1,-3:]-start['u_V']))>=1) if d else True
    if not sign_ok and d and (abs(d*(targets[0]['u_V']-start['u_V'])-1)<.001):
        decision=MAYBE
    else:
        decision=(MAYBE if len(matched)!=1 else GOOD if matched==[0] and sign_ok else BAD)
    full=points[-len(times):]
    samples=dict(u=records[1,:-3].reshape(8,3),
                 V=np.array([p['V_peak_V'] for p in full[:-3]]).reshape(8,3))
    history=[dict(ms=t,**p) for t,p in zip(times,full)]
    def changes(x):
        return {key:x[key]-start[key] for key in ('v_V','u_V','V_peak_V','A_V','slow_J','rf_frozen_J')}
    return dict(E_V=E,du_V=du,initial=init,initial_delta=changes(init),stats=summary,
                readings=samples,history=history,settle_delta=[changes(p) for p in full[-3:]],
                max_error_V=costs,settled_at_index=matched,decision=decision)


def small_signal(c,state):
    a,b=[integrate(c,state['E_V'],state,z,[state],small=True) for z in (1e-4,-1e-4)]
    sig=(a['u_V']-b['u_V'])*.5
    tau=(a['t_ms'][1]-a['t_ms'][0])/math.log(sig[0]/sig[1])
    err=abs(tau/state['tau_ms']-1)
    return dict(paths=[a,b],tau_ms=tau,relative_error=err,consistent=err<1e-3)


def loss_brackets(records):
    # W intervals only widen, so a resolved sign can only be lost.
    def calls(scale):
        q=comparisons(records,(scale,True,.02))
        return [{**{ch:x[ch]['sign'] for ch in RAD}, 'pair':x['pair']} for x in q]
    samples=[calls(x) for x in [0.,1.,2.,4.]]
    out=[]
    for i in range(2):
        row={}
        for ch in ['u','V','pair']:
            if samples[0][i][ch]=='?':
                row[ch]='unresolved at zero radius'
            elif samples[-1][i][ch]!='?':
                row[ch]='resolved through 4'
            else:
                l,h=0.,4.
                for j in range(10):
                    k=.5*(l+h)
                    if calls(k)[i][ch]=='?':
                        h=k
                    else:
                        l=k
                row[ch]=[l,h]
        out.append(row)
    return dict(at_0_1_2_4=samples,first_unresolved=out)


def station(c,E,s,branch):
    states=c.equilibria(E)
    chosen=[x for x in states if x['segment']==branch and x['kind']=='stable']
    need(len(chosen)==1,'ambiguous branch')
    a=chosen[0]
    others=[x for x in states if x['kind']=='stable' and x!=a]
    paths=[integrate(c,E,a,z,[a]+others) for z in (.05,-.05)]
    data=pairs(*[x['readings'] for x in paths])
    base=pole({ch:data[ch]['half_difference_V'][0] for ch in RAD},c.off()['tau_ms'])
    def record(x):
        return dict(raw=x,**{key:scores(x,*mode) for key,mode in MODES.items()})
    return dict(s_mV=s,state=a,equilibria=states,paths=paths,real=record(data),
                passive=record(base),target_order_u_V=[x['u_V'] for x in [a]+others])


def approach(c,d,pair_index,shape,h,is_T):
    idx=pair_index+(d<0)
    F=shape['folds'][idx]['E_V']
    branch=pair_index+2*(d<0)
    opposite=pair_index+2*(d>0)
    drive=[F-d*s*.001 for s in (h+40,h+20,h,-2)]
    ans=dict(d=d,F_V=F,drive_V=drive)
    if any(not .1<=v<=1.4 for v in drive+[F]):
        return dict(**ans,decision=BAD,reason='drive out of protocol')
    stations=[station(c,E,s,branch) for E,s in zip(drive,[h+40,h+20,h])]
    near=stations[-1]
    tgt=c.equilibria(drive[-1])
    desired=[x for x in tgt if x['segment']==opposite and x['kind']=='stable']
    need(len(desired)==1,'jump destination')
    others=[x for x in tgt if x['kind']=='stable' and x!=desired[0]]
    jump=integrate(c,drive[-1],near['state'],0.,desired+others,d)
    jump.update(target=desired[0],target_order_u_V=[x['u_V'] for x in desired+others],equilibria=tgt)
    physical=combine([jump['decision']]+[p['decision'] for st in stations for p in st['paths']])
    taus=[x['state']['tau_ms'] for x in stations]
    ans.update(stations=stations,jump=jump,physical=physical,tau_ms=taus,
               tau_steps_ms=np.diff(taus),near_over_middle=taus[2]/taus[1])
    ans['calls']={}
    for key,mode in MODES.items():
        real,base=[comparisons([st[law]['raw'] for st in stations],mode) for law in ['real','passive']]
        decision=combine([physical,calls_decision(real,base)])
        ans['calls'][key]=dict(real=real,passive=base,decision=decision)
    ans['decision']=ans['calls']['primary']['decision']
    ans['rival']={key:shared_fit(near['real'][key]) for key in MODES}
    ans['reverse']=comparisons([st['real']['raw'] for st in stations[::-1]],MODES['primary'])
    if is_T:
        ans['resolution']={law:loss_brackets([st[law]['raw'] for st in stations])
                           for law in ['real','passive']}
        ans['small_signal']=[small_signal(c,st['state']) for st in stations]
        if not all(x['consistent'] for x in ans['small_signal']):
            ans['decision']=MAYBE
    return ans


def simulate(world,fine):
    c=Receiver(world,fine)
    shape=c.locate()
    folds,flanks=shape['folds'],shape['flanks']
    choices=[i for i in range(len(folds)-1)
             if folds[i]['curvature_per_V']<0<folds[i+1]['curvature_per_V']
             and flanks[i]['kind']==flanks[i+2]['kind']=='stable']
    if not choices:
        return dict(curve=shape,decision=BAD,reason='no stable max/min pair',directions={})
    dirs={key:approach(c,d,choices[0],shape,world[-1],world==WORLDS['T'])
          for key,d in [('up',1),('down',-1)]}
    return dict(curve=shape,directions=dirs,decision=combine(x['decision'] for x in dirs.values()))


def agreement(a,b):
    errs=dict(fold_drive_V=0.,fold_u_V=0.,fold_curvature=0.,state_u_V=0.,tau_ms=0.,
              D_V=0.,W_ms=0.,W_bound_ms=0.,settle_V=0.,M_bound_ms=0.)
    issues=[]
    def delta(key,x,y):
        if x is None or y is None:
            if x is not y:
                issues.append(key+' definition')
        else:
            errs[key]=max(errs[key],float(np.max(np.abs(np.asarray(x)-np.asarray(y)))))
    def same(x,y,label):
        if x!=y:
            issues.append(label)
    af,bf=a['curve']['folds'],b['curve']['folds']
    same(len(af),len(bf),'fold count')
    for x,y in zip(af,bf):
        delta('fold_drive_V',x['E_V'],y['E_V'])
        delta('fold_u_V',x['u_V'],y['u_V'])
        delta('fold_curvature',x['curvature_per_V'],y['curvature_per_V'])
    same(a['decision'],b['decision'],'world')
    same(list(a['directions']),list(b['directions']),'directions')
    for k in a['directions'].keys() & b['directions'].keys():
        x,y=a['directions'][k],b['directions'][k]
        same(x['decision'],y['decision'],k)
        same(x.get('reason'),y.get('reason'),k+' scope')
        if 'stations' not in x or 'stations' not in y:
            continue
        delta('tau_ms',x['tau_ms'],y['tau_ms'])
        for p,q in zip(x['stations'],y['stations']):
            delta('state_u_V',p['state']['u_V'],q['state']['u_V'])
            same([s['kind'] for s in p['equilibria']],[s['kind'] for s in q['equilibria']],k+' roots')
            for law in ['real','passive']:
                for ch in RAD:
                    for z in ['D_V','slip_low_V','slip_high_V']:
                        delta('D_V',p[law]['raw'][ch][z],q[law]['raw'][ch][z])
                    for key in MODES:
                        r1,r2=p[law][key][ch],q[law][key][ch]
                        delta('D_V',r1['D_bounds_V'],r2['D_bounds_V'])
                        delta('W_ms',r1['W_ms'],r2['W_ms'])
                        delta('W_bound_ms',r1['W_bounds_ms'],r2['W_bounds_ms'])
            for ch in RAD:
                def nine(st):
                    plus,minus=[z['readings'][ch] for z in st['paths']]
                    return .5*abs(plus[:,:,None]-minus[:,None,:])
                delta('D_V',nine(p),nine(q))
        def paths(u):
            return [v for st in u['stations'] for v in st['paths']]+[u['jump']]
        for p,q in zip(paths(x),paths(y)):
            delta('settle_V',p['max_error_V'],q['max_error_V'])
            same(p['decision'],q['decision'],k+' settle')
        for key in MODES:
            for law in ['real','passive']:
                for p,q in zip(x['calls'][key][law],y['calls'][key][law]):
                    for ch in RAD:
                        same(p[ch]['sign'],q[ch]['sign'],k+' '+key+' '+law+' '+ch)
                        delta('M_bound_ms',p[ch]['M_bounds_ms'],q[ch]['M_bounds_ms'])
    for key,bound in [('fold_drive_V',1e-6),('D_V',5e-6),('W_ms',.005),('W_bound_ms',.005)]:
        if errs[key]>bound:
            issues.append(key+' tolerance')
    return dict(max_difference=errs,issues=sorted(issues),passed=not issues)


def evaluate(world):
    """Return JSON-ready evidence for (f_kHz, Q, Rd_kohm, bleed_bit, h_mV)."""
    controls()
    world=tuple(world)
    f,Q,rd,b,h = world
    if not (1204.9<=f<=1205.1 and 180<=Q<=200 and 1<=rd<=50 and b in [0,1] and 1<=h<=3):
        raise ValueError('outside CR160')
    c=Receiver(world,True)
    ans=dict(world=world,R_ohm=c.R,Rb_ohm=c.rb,rf_us=2e6*L/c.R,rd_cf_us=c.rd*CF*1e6,
             off=c.off(),divider=DIV,monitor_radius_uV=RAD['u']*1e6/DIV)
    for key in ('coarse','fine'):
        try:
            ans[key]=simulate(world,key=='fine')
        except ArithmeticError as exc:
            return clean(dict(**ans,decision=MAYBE,missing=key+' '+str(exc)))
    check=agreement(ans['coarse'],ans['fine'])
    ans.update(agreement=check,decision=ans['fine']['decision'] if check['passed'] else MAYBE)
    return clean(ans)
