"""Shared helpers for the BIDS iEEG conversion scripts: TSV/JSON writers, BrainVision float32 writer, restricted unpickler,
envelope (signal) test. No network access."""
import csv, io, json, os, pickle, pickletools
import numpy as np


def wtsv(p, cols, rows):
    with open(p, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow(["n/a" if (v is None or v == "") else v for v in r])


def _jd(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def wjson(p, o):
    with open(p, "w") as f:
        json.dump(o, f, indent=2, ensure_ascii=False, default=_jd)
        f.write("\n")


def write_brainvision(d, base, x, sfreq, ch_names, ep_len, n_ep, unit="n/a", comment="", tool="convert_weeklong"):
    """x: (n_ch, n_times) -> multiplexed IEEE float32 LE; New Segment marker at each epoch start (epoch i at i*ep_len)."""
    x32 = np.ascontiguousarray(x.T.astype("<f4"))
    x32.tofile(os.path.join(d, base + ".eeg"))
    chl = "\n".join(f"Ch{i + 1}={n},,1,{unit}" for i, n in enumerate(ch_names))
    with open(os.path.join(d, base + ".vhdr"), "w", encoding="utf-8") as f:
        f.write("Brain Vision Data Exchange Header File Version 1.0\n; written by " + tool + "\n\n[Common Infos]\n"
                f"Codepage=UTF-8\nDataFile={base}.eeg\nMarkerFile={base}.vmrk\nDataFormat=BINARY\nDataOrientation=MULTIPLEXED\n"
                f"NumberOfChannels={len(ch_names)}\nSamplingInterval={1e6 / sfreq:g}\n\n[Binary Infos]\nBinaryFormat=IEEE_FLOAT_32\n\n[Channel Infos]\n"
                "; Ch<n>=<Name>,<Reference>,<Resolution>,<Unit>\n" + chl + "\n\n[Comment]\n" + comment + "\n")
    with open(os.path.join(d, base + ".vmrk"), "w", encoding="utf-8") as f:
        f.write(f"Brain Vision Data Exchange Marker File Version 1.0\n\n[Common Infos]\nCodepage=UTF-8\nDataFile={base}.eeg\n\n[Marker Infos]\n"
                "; Mk<n>=<Type>,<Description>,<Position in data points>,<Size in data points>,<Channel number (0 = all)>\n")
        for i in range(n_ep):
            f.write(f"Mk{i + 1}=New Segment,,{i * ep_len + 1},1,0\n")
    back = np.fromfile(os.path.join(d, base + ".eeg"), dtype="<f4").reshape(-1, len(ch_names)).T
    return back


ALLOWED_GLOBALS = {("numpy.core.multiarray", "_reconstruct"), ("numpy._core.multiarray", "_reconstruct"),
                   ("numpy", "ndarray"), ("numpy", "dtype")}


def pickle_globals(raw):
    """List GLOBAL / STACK_GLOBAL imports without executing anything."""
    g = set(); strs = []
    for op, arg, pos in pickletools.genops(raw):
        if op.name in ("SHORT_BINUNICODE", "BINUNICODE", "UNICODE", "BINUNICODE8"):
            strs = (strs + [arg])[-2:]
        elif op.name == "GLOBAL":
            g.add(tuple(arg.split(" ", 1)))
        elif op.name == "STACK_GLOBAL":
            g.add(tuple(strs) if len(strs) == 2 else ("?", "?"))
    return g


class NumpyOnly(pickle.Unpickler):
    def find_class(self, mod, name):
        if (mod, name) in ALLOWED_GLOBALS:
            return super().find_class(mod, name)
        raise pickle.UnpicklingError(f"blocked {mod}.{name}")


def load_numpy_pickle(path):
    raw = open(path, "rb").read()
    g = pickle_globals(raw)
    bad = g - ALLOWED_GLOBALS
    if bad:
        raise pickle.UnpicklingError(f"refusing {path}: imports {sorted(bad)}")
    return NumpyOnly(io.BytesIO(raw)).load()


def signal_test(a2d, fs):
    """a2d: (n_series, n_time). Envelope test: mean ~0, ~50 % positive, skew ~0 for voltage; envelopes are positive/skewed."""
    a = np.asarray(a2d, dtype=float)
    x = a - a.mean(1, keepdims=True); sd = x.std(1) + 1e-12
    f = np.fft.rfftfreq(a.shape[1], 1 / fs); pw = (np.abs(np.fft.rfft(x, axis=1)) ** 2).mean(0); t = pw[f > 0.5].sum() + 1e-30
    return dict(n_series=int(a.shape[0]), n_time=int(a.shape[1]), mean=float(a.mean()), std=float(a.std()),
                frac_pos=round(float((a > 0).mean()), 4), median_skew=round(float(np.median((x ** 3).mean(1) / sd ** 3)), 4),
                min=float(a.min()), max=float(a.max()),
                p1_30=round(float(pw[(f >= 1) & (f <= 30)].sum() / t), 4), p70_200=round(float(pw[(f >= 70) & (f <= 200)].sum() / t), 4))


def is_voltage_like(s):
    return abs(s["frac_pos"] - 0.5) < 0.1 and abs(s["median_skew"]) < 0.5 and abs(s["mean"]) < 0.2 * s["std"]
