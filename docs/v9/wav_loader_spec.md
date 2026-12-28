# F-02 Safe WAV loader: audio_io.load_wav() (Yatharth, Week 6 D1)

## Goal
A damaged or hostile WAV gives one clean error: no crash, hang, huge allocation or partial output.
One loader is used everywhere a WAV is read (CLI, GUI, dashboard, tests). Nobody calls scipy.io.wavfile directly.

## Interface
    load_wav(path, max_bytes=MAX_FILE_BYTES) -> (samples: int16 1-D array, rate: int)
    raises WavFormatError(message)      # only exception type, subclass of ValueError

## Order of checks (cheap first; nothing is read into memory before the size checks pass)
1. Path exists and is a regular file.
2. File size <= MAX_FILE_BYTES (proposal 50 MB; a 60 s mono 16-bit 44.1 kHz clip is about 5.3 MB).
3. File size >= 44 bytes; bytes 0-3 "RIFF", bytes 8-11 "WAVE".
4. RIFF size field must not exceed file size - 8.
5. Walk chunks with struct: each chunk_size <= bytes remaining, otherwise reject. Pad odd sizes. Max 64 chunks.
6. "fmt " before "data". Require PCM tag 1, 1 channel, 16 bit, 44100 Hz. Reject float (3), extensible (0xFFFE),
   stereo, 8/24/32 bit and other rates, each with its own message.
7. "data" chunk: size > 0, even, <= remaining bytes. If it claims more than exists, REJECT (never truncate silently).
8. Duration: at least 1 frame (1024 samples), at most 120 s.
9. Only then np.frombuffer(..., "<i2"). Never allocate from an unchecked header value.

## Messages (Tarun maps each to an exit code)
- file too large (x MB, limit y MB)
- not a WAV file (missing RIFF/WAVE)
- damaged WAV: chunk size larger than the file
- only mono is supported (got N). Convert: ffmpeg -i in.wav -ac 1 out.wav
- only 16-bit PCM is supported (got ...). Convert: ffmpeg -i in.wav -sample_fmt s16 out.wav
- only 44100 Hz is supported (got ...). Convert: ffmpeg -i in.wav -ar 44100 out.wav
- no audio data in file
The conversion hints cover F-09.

## Output
write_wav_atomic(path, samples, rate): temp file in the same folder, then os.replace; no partial file on error.

## Open points with Tarun
- 44.1 kHz only (proposal)? audio_v2.py does not check the rate today.
- Exit code for WavFormatError.
- Same MAX_FILE_BYTES for the dashboard upload cap (Uday, F-12)?
