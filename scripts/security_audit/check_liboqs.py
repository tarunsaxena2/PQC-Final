# Run from the repository root: python scripts\security_audit\check_liboqs.py   (needs liboqs; ml_steganalysis.py also needs scikit-learn)
import sys, tempfile, collections, hashlib, os
sys.path.insert(0,'code')
import warnings; warnings.filterwarnings('ignore')
import oqs
print("liboqs", oqs.oqs_version(), "| python wrapper", getattr(oqs,'oqs_python_version',lambda:'?')())
print("ML-KEM enabled:", [m for m in oqs.get_enabled_kem_mechanisms() if m.startswith('ML-KEM')])
print("ML-DSA enabled:", [m for m in oqs.get_enabled_sig_mechanisms() if m.startswith('ML-DSA')])
# 1) real KEM sizes vs FIPS 203 table
fips={512:(800,1632,768,32),768:(1184,2400,1088,32),1024:(1568,3168,1568,32)}
for lvl,(pk,sk,ct,ss) in fips.items():
    with oqs.KeyEncapsulation(f"ML-KEM-{lvl}") as k:
        d=k.details
        ok=(d['length_public_key'],d['length_secret_key'],d['length_ciphertext'],d['length_shared_secret'])==(pk,sk,ct,ss)
        print(f"ML-KEM-{lvl}: liboqs sizes {ok and 'match FIPS 203' or 'MISMATCH'} {ok and '' or d}  claimed_nist_level={d['claimed_nist_level']} ind_cca={d['is_ind_cca']}")
with oqs.Signature("ML-DSA-65") as s:
    d=s.details; print("ML-DSA-65 sizes pk/sk/sig", d['length_public_key'],d['length_secret_key'],d['length_signature'],"(FIPS 204: 1952/4032/3309)")
# 2) count real liboqs calls inside the tool
calls=collections.Counter()
oK,oS=oqs.KeyEncapsulation,oqs.Signature
class K(oK):
    def __init__(s,alg,*a,**k): calls['KEM '+alg]+=0; super().__init__(alg,*a,**k); s._a=alg
    def generate_keypair(s): calls['KEM keygen '+s._a]+=1; return super().generate_keypair()
    def encap_secret(s,*a): calls['KEM encaps '+s._a]+=1; return super().encap_secret(*a)
    def decap_secret(s,*a): calls['KEM decaps '+s._a]+=1; return super().decap_secret(*a)
class S(oS):
    def __init__(s,alg,*a,**k): super().__init__(alg,*a,**k); s._a=alg
    def generate_keypair(s): calls['SIG keygen '+s._a]+=1; return super().generate_keypair()
    def sign(s,*a): calls['SIG sign '+s._a]+=1; return super().sign(*a)
    def verify(s,*a): calls['SIG verify '+s._a]+=1; return super().verify(*a)
oqs.KeyEncapsulation,oqs.Signature=K,S
import facade_cv2 as F2
from pathlib import Path
car=Path('audio/carriers/speech1.wav')
for mode,lvl in (("pqc",768),("hybrid-x25519",768),("pqc",1024)):
    calls.clear()
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); (d/'m.txt').write_text("secret")
        ek,dk=F2.keygen(lvl,d,"passphrase-123","auto",mode=="hybrid-x25519")
        info=F2.sign_keygen_info(d,"sign-pass-123","a"); F2.pin_add(d/'p.json',"a",info['vk_path'],info['fingerprint'])
        h=F2.hide(car,d/'m.txt',ek,lvl,mode,out=d/'s.wav',sign_key=info['sk_path'],sign_passphrase="sign-pass-123")
        e=F2.extract(h.stego,dk,"passphrase-123",out=d/'o.txt',ek=ek,verify=True,pin_store=d/'p.json',sender="a")
        print(f"\n[{mode} ML-KEM-{lvl}] backend banner: {F2.backend_banner('auto')}\n  recovered={((d/'o.txt').read_text()=='secret')} signature={e.signature}")
        for k,v in sorted(calls.items()):
            if v: print("   real liboqs call:",k,"x",v)
oqs.KeyEncapsulation,oqs.Signature=oK,oS
# 3) cross-implementation: liboqs vs pure-python vs openssl interop
from key_layer import selector as SEL
b=SEL.available_backends(); print("\nbackends here:",list(b))
for lvl in (512,768,1024):
    L=b['liboqs']
    for other in [n for n in b if n!='liboqs']:
        O=b[other]
        if lvl not in O.levels: continue
        try:
            ek,dk=L.keygen(lvl); ct,ss=O.encaps(ek); ss2=L.decaps(dk,ct)
            fwd=(ss==ss2)
        except Exception as ex: fwd=f"error {type(ex).__name__}"
        try:
            ek,dk=O.keygen(lvl); ct,ss=L.encaps(ek); ss2=O.decaps(dk,ct); back=(ss==ss2)
        except Exception as ex: back=f"error {type(ex).__name__}"
        print(f"  ML-KEM-{lvl}: {other} encaps -> liboqs decaps equal: {fwd} | liboqs encaps -> {other} decaps equal: {back}")
