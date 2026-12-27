# Run from the repository root: python scripts\security_audit\ml_steganalysis.py   (needs liboqs; ml_steganalysis.py also needs scikit-learn)
import sys, tempfile, random, warnings, os
warnings.filterwarnings('ignore'); sys.path.insert(0,'code')
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.fft import dct
import facade_cv2 as F2
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
random.seed(3); np.random.seed(3)
clips=sorted(Path('audio/carriers').glob('*.wav')); print("clips:",[c.name for c in clips])
STEP,FR,LO,HI=6.0,1024,32,512
def feats(x):
    F=len(x)//FR; X=dct(x[:F*FR].reshape(F,FR).astype(float),type=2,norm='ortho',axis=1)[:,LO:HI]
    r=np.abs(X/STEP-np.rint(X/STEP))            # distance to nearest QIM lattice point, 0..0.5
    h=np.histogram(r.ravel(),bins=10,range=(0,.5))[0]/r.size
    near=(r<0.06)                                # fraction of coefficients sitting on the lattice
    q=np.rint(X/STEP).astype(int)
    par=(q%2==0)[near]
    fr=near.mean(1)                              # per-frame lattice fraction
    return np.r_[h, near.mean(), fr.std(), fr.max(), (par.mean() if par.size else .5), np.log1p(np.abs(X)).mean()]
W=4*44100; STR=2*44100
rows=[]
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    ek,dk=F2.keygen(768,d,"passphrase-123","auto",False)
    for ci,c in enumerate(clips):
        rate,x=wavfile.read(str(c)); assert rate==44100 and x.ndim==1
        for s in range(0,len(x)-W+1,STR):
            w=x[s:s+W]; wavfile.write(str(d/'w.wav'),rate,w)
            fc=feats(w); rec={'clip':ci,'cover':fc}
            for name,size in (('small',150),('large',3500)):
                (d/'m.bin').write_bytes(os.urandom(size))
                try:
                    h=F2.hide(d/'w.wav',d/'m.bin',ek,768,"pqc",out=d/'st.wav')
                    _,y=wavfile.read(str(h.stego)); rec[name]=feats(y)
                except Exception as ex: rec[name]=None
            rows.append(rec)
print("windows:",len(rows))
def evaluate(kind):
    X=[];y=[];g=[]
    for r in rows:
        if r.get(kind) is None: continue
        X+= [r['cover'],r[kind]]; y+=[0,1]; g+=[r['clip']]*2
    X,y,g=np.array(X),np.array(y),np.array(g)
    out={}
    for nm,mk in (("RandomForest",lambda:RandomForestClassifier(200,random_state=0)),("LogReg",lambda:LogisticRegression(max_iter=3000))):
        sc=[]
        for c in np.unique(g):             # leave-one-clip-out: attacker never saw this recording
            tr,te=g!=c,g==c
            m=mk().fit(X[tr],y[tr]); p=m.predict_proba(X[te])[:,1]; sc.append(roc_auc_score(y[te],p))
        out[nm]=(np.mean(sc),np.min(sc))
    # also the simplest single feature: fraction of coefficients on the lattice
    out["one number (lattice fraction)"]=(roc_auc_score(y,X[:,10]),)
    return out,len(y)//2
for kind,lab in (('small',"150 B payload"),('large',"3,500 B payload (near the 50 % limit of a 4 s window)")):
    o,n=evaluate(kind); print("\n",lab,"| windows:",n)
    for k,v in o.items(): print("   %-32s AUC %s"%(k," / worst-clip ".join("%.3f"%t for t in v)))
