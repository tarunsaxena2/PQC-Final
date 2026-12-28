# Run from the repository root: python scripts\security_audit\fuzz_tamper.py   (needs liboqs; ml_steganalysis.py also needs scikit-learn)
import sys, tempfile, random, warnings, shutil
warnings.filterwarnings('ignore'); sys.path.insert(0,'code')
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import facade_cv2 as F2
random.seed(7)
car=Path('audio/carriers/speech1.wav'); msg=bytes(random.randrange(256) for _ in range(600))
res={"refused":0,"identical":0,"WRONG_DATA":0}; why={}
with tempfile.TemporaryDirectory() as d:
    d=Path(d); (d/'m.bin').write_bytes(msg)
    for ecc in (False,True):
        d=d.parent/('r%d'%ecc); d.mkdir(); (d/'m.bin').write_bytes(msg)
        ek,dk=F2.keygen(768,d,"passphrase-123","auto",False)
        info=F2.sign_keygen_info(d,"sign-pass-123","a"); F2.pin_add(d/'p.json',"a",info['vk_path'],info['fingerprint'])
        h=F2.hide(car,d/'m.bin',ek,768,"pqc",out=d/'s.wav',ct_file=d/'ct.bin',sign_key=info['sk_path'],sign_passphrase="sign-pass-123",ecc=ecc)
        rate,x=wavfile.read(str(h.stego)); n=len(x)
        ctb=(d/'ct.bin').read_bytes()
        def trial(label,stego,ct):
            try:
                e=F2.extract(stego,dk,"passphrase-123",out=d/'o.bin',ek=ek,ct_file=ct,verify=True,pin_store=d/'p.json',sender="a",ecc=ecc)
                ok=(d/'o.bin').read_bytes()==msg
                res["identical" if ok else "WRONG_DATA"]+=1
                if not ok: why[label]=why.get(label,0)+1
            except Exception as ex:
                res["refused"]+=1
        for i in range(60):
            kind=random.choice(["bits","burst","trunc","hdr","ct"])
            y=x.copy(); ct=d/'ct.bin'
            if kind=="bits":
                for _ in range(random.randrange(1,2000)): y[random.randrange(n)]^=1<<random.randrange(0,3)
            elif kind=="burst":
                s=random.randrange(n-5000); y[s:s+random.randrange(10,5000)]+=np.int16(random.randrange(-40,40))
            elif kind=="trunc": y=y[:random.randrange(n//4,n-1)]
            elif kind=="hdr": pass
            elif kind=="ct":
                b=bytearray(ctb); b[random.randrange(len(b))]^=1<<random.randrange(8); (d/'ct2.bin').write_bytes(bytes(b)); ct=d/'ct2.bin'
            wavfile.write(str(d/'t.wav'),rate,y)
            if kind=="hdr":   # corrupt the WAV file header bytes
                raw=bytearray((d/'t.wav').read_bytes()); raw[random.randrange(4,40)]^=0xFF; (d/'t.wav').write_bytes(bytes(raw))
            trial(kind,d/'t.wav',ct)
        print("ecc" if ecc else "no-ecc", dict(res), why); res={"refused":0,"identical":0,"WRONG_DATA":0}
