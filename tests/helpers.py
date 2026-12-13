import os
import container as c


def make_header(n, gcm=False, level=2, mode=c.MODE_PQC):
    return c.Header(level=level, mode=mode, kem_ct=os.urandom(c.ct_len(level, mode)),
                    body_len=c.body_length(n, gcm), gcm=gcm)