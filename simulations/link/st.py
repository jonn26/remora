"""R2 topology experiment. No instrument I/O. Only the sibling R1 decks are read."""
from pathlib import Path
import math,subprocess,tempfile,re
R1 = Path(__file__).resolve().parent / 'inputs'

def read(name):
    return (R1/(name+'.cir')).read_text().split('.options')[0].splitlines()[1:]
# Ohm, nH, open contact pF, shunt at a pole common pF, harness equivalent pF at HOT, open ohm
bounds={'light':(.025,4,.15,.15,.10,1e11),'middle':(.05,10,.5,.5,.50,1e10),
        'heavy':(.15,25,1.5,1.5,2.,1e9)}
# 0 is reset. Cold transitions only. R1 is a comparison. S has 3 relays, S+ has 6, U has 7.
modes={'reference':(0,0,0,0),'passive':(0,1,0,0),'assisted':(0,1,0,1),
       'frozen':(0,1,1,0),'direct':(1,0,0,0)}
def setting(arch,mode,load=0,led=0,cal=0):
    assert arch in ['S','S+','U'] and (mode!='direct' or arch=='U')
    assert not (arch=='S' and (load or led or cal))
    assert all(i in (0,1) for i in [load,led,cal])
    return modes[mode]+(load,led,cal)
def deck(arch,mode,corner='middle',fit=4,bias=0,c7=39,ref=120,load=0,led=0,cal=0,tran=False,drive=1,pump=0,cap=6.8,override=None,auxV=3,old=False):
    source=f'Iin 0 HOT sin(0 {drive}m 6.78meg)' if tran else 'Iin 0 HOT DC 0 AC 1'
    if arch=='R1':
        raw=read({'passive':'start_47k_0','assisted':'start_47k_1'}.get(mode,mode))
        replace={'Iin':source,'Cinstalled':f'Cinstalled HOT 0 {fit}p','Vdc':f'Vdc BIAS REF {bias}',
                 'Vfreeze':f'Vfreeze HOLD 0 {bias}','Vmod':f'Vmod src REF sin(0 {pump} 13.56meg)'}
        return ['R1 comparison '+mode]+[replace.get(t.split()[0],t) for t in raw]
    bits=setting(arch,mode,load,led,cal)
    ron,ln,cf,cc,ch,roff=override or bounds[corner]
    line=['R2 study  '+arch+' '+mode+' '+str(bits),'* 0 is local COLD. Control parasitics are scenarios.',
          f'* On {ron} ohm + {ln} nH. Open {cf} pF || {roff}. Common {cc} pF to return.']
    def pair(k,x,y,on):
        if on: line.extend([f'Rk{k} {x} x{k} {ron}',f'Lk{k} x{k} {y} {ln}n'])
        else: line.extend([f'Rk{k} {x} {y} {roff}',f'Ck{k} {x} {y} {cf}p'])
    def pole(k,x,nc,no):
        if x!='0':line.append(f'Cs{k} {x} 0 {cc}p')
        if nc: pair(k+'r',x,nc,not bits[int(k[0])])
        if no: pair(k+'s',x,no,bits[int(k[0])])
    p='PB' if arch=='U' else 'HOT'
    for s in read('fixed'):
        key=s.split()[0]
        if key=='Iin':s=source
        if key=='Cinstalled':s=f'Cinstalled HOT 0 {fit}p'
        if key in ('Rlamp','Rload') and arch!='S':continue
        if key in ('C51','C61','C71'):s=s.replace('HOT',p)
        if key in ('C71','C72','C73'):s=s.replace('39p',f'{c7}p')
        line.append(s)
    line+= [f'Charness HOT 0 {ch}p',f'Cpad {p} TAP {cap}p',f'Cref MATCH 0 {ref}p','Rmatch MATCH 0 1e12']
    # K1 selects a passive cap or the tuning pair and admits the DIV sample.
    pole('1a','TAP','MATCH','A')
    pole('1b','DIV',None,'SAMPLE')
    pole('2a','SAMPLE','DETIN',None)
    pole('2b','HOLD','AXSEL','EXT')
    pole('3a','AXSEL',None,'AUXDC')
    pole('3b','AXRET',None,'0')
    line += [s for s in read('start_47k_0') if s.split()[0] in
             'R11 D1 D2 CfloorD1 CfloorD2 R1 R2 R6 C4 R9 D31'.split()]
    line+=['R8 DETIN LIMIT 4.42k', 'Vfreeze EXT 0 '+str(bias if mode=='frozen' else 0),
           'Erev1 va1 0 MID A 1','Erev2 va2 0 MID B 1','Raxbleed AUXDC AXRET 1e12']
    # AUX present but unexcited unless assisted, both leads opened with K3.
    for s in read('start_47k_1'):
        key=s.split()[0]
        if key.startswith(('Caux','Daux','Raux','Laux','Vaux')):
            if key=='Vaux':s=f'Vaux av AXRET sin(0 {auxV if mode=="assisted" else 0} 6.78meg)'
            else:s=s.replace(' 0 ',' AXRET ')
            line.append(s.replace('aux_AUX_DC','AUXDC'))
    if arch!='S':
        if old:pole('4a','LOAD',None,'0')
        else:
            line[line.index('R40 HOT L1 1k')]='R40 LOADHI L1 1k'
            line[line.index('R42 L2 LOAD 1k')]='R42 L2 0 1k'
            pole('4a','LOADHI','0','HOT')
        pole('5a','LAMP',None,'PLUS')
        pole('6a','CAL',None,'0')
        line.append('Cblind HOT CAL 1p')
    if arch=='U':
        # Select ONE complete branch, park inactive one. No shared varactor or return network.
        pole('0a','HOT','PB','DB')
        pole('0b','0','DB','PB')
        namemap={x:'D_'+x for x in ['A','B','MID','REF','PUMP','BLOCK','BIAS','src']}
        namemap['HOT']='DB'
        for s in read('direct'):
            key,*tail=s.split()
            if key not in 'R10 R11 D1 D2 CfloorD1 CfloorD2 R1 R2 C1 C2 R3 C3 R4 R5 Vdc Vmod Rgen'.split():continue
            if key=='Vdc':tail[-1]=str(bias if mode=='direct' else 0)
            if key=='Vmod':tail='src REF sin(0 {} 13.56meg)'.format(pump if mode=='direct' else 0).split()
            line.append(key+'d '+' '.join(namemap.get(x,x) for x in tail))
        line+=['Ectrl vc 0 D_MID D_REF 1','Eda vda 0 D_MID D_A 1','Edb vdb 0 D_MID D_B 1']
    keys=[s.split()[0].lower() for s in line[1:] if not s.startswith(('*','.'))]
    assert len(keys)==len(set(keys))
    assert all(k in keys for k in ('dabs','r20','d21','d22','d23','d24','r21','c20'))
    return line
def run(raw,ac=True):
    with tempfile.TemporaryDirectory() as t:
        d=Path(t);s='\n'.join(raw)+'\n'
        if ac is True:s+='.control\nac lin 25001 5.2meg 7.7meg\nwrdata curve.txt vm(hot)\nquit\n.endc\n'
        s+='.end\n'
        (d/'model.cir').write_text(s)
        r=subprocess.run(['ngspice','-b','model.cir'],cwd=d,capture_output=True,text=True)
        log=r.stderr+r.stdout
        if r.returncode or re.search(r'singular matrix|timestep too small|simulation interrupted|error:|failed!',log,re.I):
            raise ValueError(log[:1700]+'\n'+log[-560:])
        if not ac:return dict((k,float(x)) for k,x in re.findall(r'^([\w()]+)\s*=\s+([-+.e0-9]+)',r.stdout,re.M))
        a=[tuple(map(float,v.split())) for v in (d/'curve.txt').read_text().splitlines()]
    i=max(range(len(a)),key=lambda j:a[j][1])
    f,v=a[i];cut=v/math.sqrt(2)
    def edge(step):
        j=i
        while a[j][1]>=cut:
            j+=step;assert 0<=j<len(a)
        x,y=a[j];u,w=a[j-step]
        return x+(u-x)*(cut-y)/(w-y)
    bw=edge(1)-edge(-1)
    # First-order trim estimate, only accurate near target.
    return dict(peak_Hz=int(f),Q=round(f/bw,2),BW_Hz=round(bw),ohms=round(v,2),
                add_pF=round(192.66*(1-(6780000/f)**2),3))
