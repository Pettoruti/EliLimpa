import numpy as np, wave, sys, os
SR=44100
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
rng=np.random.default_rng(7)
def t(d): return np.arange(int(SR*d))/SR
def lp(x,a):  # one-pole lowpass
    y=np.empty_like(x); s=0.
    for i,v in enumerate(x): s+=a*(v-s); y[i]=s
    return y
def bp(x,f,q):  # biquad bandpass
    w=2*np.pi*f/SR; al=np.sin(w)/(2*q)
    b0,b2=al,-al; a0,a1,a2=1+al,-2*np.cos(w),1-al
    y=np.zeros_like(x); x1=x2=y1=y2=0.
    for i,v in enumerate(x):
        o=(b0*v+b2*x2-a1*y1-a2*y2)/a0; x2,x1=x1,v; y2,y1=y1,o; y[i]=o
    return y
def save(name,x):
    x=x-np.mean(x); x/=np.max(np.abs(x))+1e-9; x*=0.95
    f=np.ones_like(x); n=int(0.01*SR); f[-n:]=np.linspace(1,0,n); x*=f
    w=wave.open(os.path.join(out,name),'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x*32767).astype('<i2').tobytes()); w.close()

# METAL: machado contra metal, "tim" agudo e brilhante
for k,base in enumerate([1180,1320,1050]):
    d=1.6; tt=t(d); x=np.zeros_like(tt)
    ratios=[1,2.32,2.76,4.07,5.43,6.8,8.21]
    for i,r in enumerate(ratios):
        f=base*r*(1+rng.uniform(-.01,.01)); dec=2.2+i*1.6
        beat=1+0.15*np.sin(2*np.pi*rng.uniform(3,7)*tt)
        x+=np.sin(2*np.pi*f*tt+rng.uniform(0,6))*np.exp(-dec*tt)*beat/(1+i*0.5)
    click=rng.standard_normal(len(tt))*np.exp(-tt*140)
    x+=bp(click,4500,1.2)*1.2
    save(f'metal_{k+1}.wav',x)

# MADEIRA: machado cravando na madeira, "toc" seco
for k,base in enumerate([190,230,165]):
    d=0.55; tt=t(d); x=np.zeros_like(tt)
    for i,(r,dec,a) in enumerate([(1,28,1),(2.6,40,.6),(4.1,55,.35),(6.3,70,.2)]):
        f=base*r*(1+rng.uniform(-.03,.03))
        x+=a*np.sin(2*np.pi*f*tt)*np.exp(-dec*tt)
    thump=np.sin(2*np.pi*(90*tt+ -40*tt**2))*np.exp(-tt*35)*1.3
    n=rng.standard_normal(len(tt))
    crack=bp(n,1800,0.8)*np.exp(-tt*60)*1.4 + bp(n,3500,1.5)*np.exp(-tt*25)*0.35
    split=np.zeros_like(tt); s=int(rng.uniform(.02,.05)*SR)  # lascas
    split[s:]=bp(rng.standard_normal(len(tt)-s),2600,2)*np.exp(-tt[:len(tt)-s]*45)*0.6
    save(f'madeira_{k+1}.wav',x+thump+crack+split)

# GUERRA: machado pesado contra escudo, "clang" grave
for k,base in enumerate([420,380,460]):
    d=2.2; tt=t(d); x=np.zeros_like(tt)
    ratios=[1,1.51,2.13,2.94,3.6,4.72,5.9,7.33]
    for i,r in enumerate(ratios):
        f=base*r*(1+rng.uniform(-.015,.015)); dec=1.3+i*0.9
        x+=np.sin(2*np.pi*f*tt+rng.uniform(0,6))*np.exp(-dec*tt)*(1+0.25*np.sin(2*np.pi*rng.uniform(2,5)*tt))/(1+i*0.35)
    n=rng.standard_normal(len(tt))
    x+=bp(n,2200,0.7)*np.exp(-tt*50)*2 + lp(n,0.05)*np.exp(-tt*30)*3
    x+=np.sin(2*np.pi*70*tt)*np.exp(-tt*18)*1.2
    save(f'guerra_{k+1}.wav',x)

# WHOOSH: balanço no ar
for k,(d,fc) in enumerate([(0.38,900),(0.32,1100)]):
    tt=t(d); n=rng.standard_normal(len(tt))
    env=np.sin(np.pi*tt/d)**2
    y=bp(n*env,fc,0.9)+0.5*bp(n*env,fc*2.2,1.2)
    save(f'whoosh_{k+1}.wav',y)
