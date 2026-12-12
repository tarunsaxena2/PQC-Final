r"""
facade_real_template.py - TEMPLATE for the real facade (integration day). NOT FUNCTIONAL YET.

Copy to code\facade_real.py, fill every TODO and run:
    $env:FACADE = "facade_real"; python code\e2e_all_modes.py        (PowerShell)
    set FACADE=facade_real && python code\e2e_all_modes.py           (cmd)

Same public names as facade_mock (interface v2), so tool_cli.py and gui_tabs.py only change their import line:
    import facade_real as facade

Key layer (Vaibhav, branch dev-vaibhav; names from his message, check them against notes/vaibhav/week2/day1_selector_and_keygen.md):
  in memory:   b = select_backend(name="auto", level=768)   # "auto" / "liboqs" / "openssl" / "pure-python"
               b.keygen(level) -> (ek, dk); b.encaps(ek) -> (ct, ss 32 B); b.decaps(dk, ct) -> ss
               derive_keys(ss, k_qkd=None) -> 64 B; split_keys(okm) -> (K_AES 16, K_perm 16, K_MAC 32)
               derive_for_mode(mode, ss, qkd_keyfile=None) -> 64 B
  file based:  generate_receiver_keys(level, out_dir, passphrase, backend="auto", basename="receiver",
                                      restrict=False, overwrite=False) -> dict(level, ek_path, dk_path, ...)
               encapsulate_to_file_key(ek_path, backend="auto") -> (ct, ss, Backend, level)      # hide
               decapsulate_from_file(dk_path, ct, passphrase, backend="auto") -> (ss bytearray, Backend)   # extract
               zeroise_all(ss); backend_banner(b); active_backend_info(b)
  Only liboqs is a headline result. The benchmark script says "pure", the key layer says "pure-python":
  normalize_backend() below maps one to the other.

hide():    ct, ss, b, lv = encapsulate_to_file_key(ek)  ->  keys = derive_for_mode(mode, ss, qkd_key_file)
           -> container: header_encode(level code, mode byte, ct, payload length); pack(file, keys, header)
           -> check capacity BEFORE writing anything -> audio: embed_header, embed_body (keyed by K_perm) -> write the WAV
extract(): audio: extract_header -> header_decode -> ct
           ss, b = decapsulate_from_file(dk, ct, passphrase)   (wrong passphrase must raise WrongPassphraseError)
           try: keys = derive_for_mode(mode, ss, qkd_key_file); extract_body(K_perm); unpack (MAC before decryption)
           finally: zeroise_all(ss)
Errors:    map every layer error to a FacadeError subclass; never leave a partial output file.
Level:     key layer uses 512 / 768 / 1024, the container header uses 1 / 2 / 3. Convert ONLY in header_level().
Open:      hybrid-x25519 ciphertext is 1120 B (1088 + 32). Header option A (+32 B) or B (separate file) is Uday's decision.
"""
from pathlib import Path

# TODO: replace with the real module names
# from key_layer.selector import select_backend
# from key_layer import (generate_receiver_keys, encapsulate_to_file_key, decapsulate_from_file,
#                        derive_for_mode, zeroise_all, backend_banner, active_backend_info)
# import audio_layer, container_layer

MODES = {"pqc": 0, "hybrid-x25519": 1, "hybrid-qkdsim": 2}
LEVELS = (512, 768, 1024)
LEVEL_TO_HEADER = {512: 1, 768: 2, 1024: 3}          # the ONLY place where this conversion lives
HEADER_TO_LEVEL = {v: k for k, v in LEVEL_TO_HEADER.items()}
MIN_PASSPHRASE = 8
BACKENDS = ("auto", "liboqs", "openssl", "pure-python")


class FacadeError(Exception):
    pass


class PayloadTooLargeError(FacadeError):
    pass


class KeyMismatchError(FacadeError):
    pass


class MissingQkdKeyFileError(FacadeError):
    pass


class BadStegoFileError(FacadeError):
    pass


class WeakPassphraseError(FacadeError):
    pass


class WrongPassphraseError(FacadeError):
    pass


def header_level(level):
    if level not in LEVEL_TO_HEADER:
        raise FacadeError("level must be one of %s" % (LEVELS,))
    return LEVEL_TO_HEADER[level]


def normalize_backend(name):
    n = {"pure": "pure-python"}.get(name, name)
    if n not in BACKENDS:
        raise FacadeError("backend must be one of %s" % (BACKENDS,))
    return n


def check_passphrase(passphrase):
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        raise WeakPassphraseError("The passphrase must be at least %d characters." % MIN_PASSPHRASE)


def backend_banner(backend="auto"):
    raise NotImplementedError("TODO: key layer backend_banner(select_backend(backend))")


def active_backend_info(backend="auto"):
    raise NotImplementedError("TODO: key layer active_backend_info(select_backend(backend))")


def capacity(carrier):
    raise NotImplementedError("TODO: audio_layer.capacity(clip)")


def keygen(level, out_dir, passphrase, backend="auto"):
    check_passphrase(passphrase)
    raise NotImplementedError("TODO: generate_receiver_keys(level, out_dir, passphrase, backend=normalize_backend(backend)) "
                              "-> (info['ek_path'], info['dk_path'])")


def hide(carrier, file, ek, level, mode, qkd_key_file=None, out=None, backend="auto"):
    raise NotImplementedError("TODO: see the hide() flow in the module docstring")


def extract(stego, dk, passphrase, qkd_key_file=None, out=None, backend="auto"):
    raise NotImplementedError("TODO: see the extract() flow in the module docstring")
