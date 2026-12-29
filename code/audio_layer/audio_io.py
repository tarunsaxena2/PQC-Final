"""F-02 safe WAV loader. One loader for CLI, GUI, dashboard and tests.
Nothing is read into memory before the size checks pass. The only error type is WavFormatError."""
import os
import struct
import wave
from pathlib import Path

import numpy as np

MAX_FILE_BYTES = 50 * 1024 * 1024
EXPECTED_RATE = 44100
MIN_SAMPLES = 1024
MAX_SECONDS = 120
MAX_CHUNKS = 64


class WavFormatError(ValueError):
    """The file is not a usable mono 16-bit 44.1 kHz PCM WAV."""


def load_wav(path, max_bytes=MAX_FILE_BYTES):
    p = Path(path)
    try:
        if not p.is_file():
            raise WavFormatError("file not found or not a regular file")
        size = p.stat().st_size
    except OSError as exc:
        raise WavFormatError("cannot read file: %s" % exc) from exc
    if size > max_bytes:
        raise WavFormatError("file too large (%.1f MB, limit %.1f MB)" % (size / 2**20, max_bytes / 2**20))
    if size < 44:
        raise WavFormatError("not a WAV file (too small)")
    try:
        data = p.read_bytes()
    except OSError as exc:
        raise WavFormatError("cannot read file: %s" % exc) from exc
    size = len(data)
    if data[0:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise WavFormatError("not a WAV file (missing RIFF/WAVE)")
    if struct.unpack_from("<I", data, 4)[0] > size - 8:
        raise WavFormatError("damaged WAV: RIFF size larger than the file")

    pos, fmt, pcm, seen = 12, None, None, 0
    while pos + 8 <= size and seen < MAX_CHUNKS:
        cid = data[pos:pos + 4]
        csz = struct.unpack_from("<I", data, pos + 4)[0]
        body = pos + 8
        seen += 1
        if csz > size - body:
            raise WavFormatError("damaged WAV: chunk size larger than the file")
        if cid == b"fmt ":
            if csz < 16:
                raise WavFormatError("damaged WAV: fmt chunk too small")
            fmt = struct.unpack_from("<HHIIHH", data, body)
        elif cid == b"data":
            if fmt is None:
                raise WavFormatError("damaged WAV: data chunk before fmt chunk")
            pcm = (body, csz)
            break
        pos = body + csz + (csz & 1)
    if fmt is None:
        raise WavFormatError("damaged WAV: no fmt chunk")
    if pcm is None:
        raise WavFormatError("no audio data in file")

    tag, ch, rate, _, _, bits = fmt
    if tag == 3:
        raise WavFormatError("float WAV is not supported. Convert: ffmpeg -i in.wav -sample_fmt s16 out.wav")
    if tag == 0xFFFE:
        raise WavFormatError("extensible WAV is not supported. Convert: ffmpeg -i in.wav -sample_fmt s16 out.wav")
    if tag != 1:
        raise WavFormatError("only PCM WAV is supported (format tag %d)" % tag)
    if ch != 1:
        raise WavFormatError("only mono is supported (got %d channels). Convert: ffmpeg -i in.wav -ac 1 out.wav" % ch)
    if bits != 16:
        raise WavFormatError("only 16-bit PCM is supported (got %d-bit). Convert: ffmpeg -i in.wav -sample_fmt s16 out.wav" % bits)
    if rate != EXPECTED_RATE:
        raise WavFormatError("only %d Hz is supported (got %d Hz). Convert: ffmpeg -i in.wav -ar %d out.wav" % (EXPECTED_RATE, rate, EXPECTED_RATE))

    body, csz = pcm
    if csz == 0:
        raise WavFormatError("no audio data in file")
    if csz % 2:
        raise WavFormatError("damaged WAV: odd data size")
    n = csz // 2
    if n < MIN_SAMPLES:
        raise WavFormatError("audio too short (%d samples, minimum %d)" % (n, MIN_SAMPLES))
    if n > MAX_SECONDS * rate:
        raise WavFormatError("audio too long (limit %d s)" % MAX_SECONDS)
    return np.frombuffer(data, dtype="<i2", count=n, offset=body).astype(np.int16), rate


def write_wav_atomic(path, samples, rate=EXPECTED_RATE):
    """Temp file in the same folder, then os.replace. A failure leaves no partial output."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with wave.open(str(tmp), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(np.asarray(samples).astype("<i2").tobytes())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
