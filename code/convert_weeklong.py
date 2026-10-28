#!/usr/bin/env python3
"""find9 lit lane: Wang, G'Sell, Castellano, Richardson & Ghuman 2026 Nat Commun (doi:10.1038/s41467-026-73347-y) "A week in
the life of the human brain" - figshare 30716378 (CC BY 4.0): EP1117_NoAnnots.tar.gz = continuous EDF files (one per day) of one participant + universalElectrodes_MNI.mat. -> private BIDS-iEEG draft (EDF kept as EDF, header de-identified:
patient/recording id fields blanked to 'X', start date set to 01.01.85; the time of day is kept). Run INSIDE a Voyager Job.
NO upload. Never prints header field contents: only which fields were non-anonymous."""
import glob, json, os, re, shutil, subprocess, sys, tarfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bv import wtsv, wjson, signal_test

R = "/voyager/ceph/groups/sdp190/bpinto/ieeg-nemar-20261005"
D = f"{R}/work/find9/lit/weeklong-ghuman"; F = f"{D}/files"; X = f"{F}/extract"; OUT = f"{D}/bids_draft"


def hdr(p):
    h = open(p, "rb").read(256)
    ns = int(h[252:256].decode().strip())
    full = open(p, "rb").read(256 + ns * 256)
    f = lambda a, b: full[a:b].decode("latin1").strip()
    sig = full[256:]
    def field(off, w):
        return [sig[off * ns + i * w: off * ns + (i + 1) * w].decode("latin1").strip() for i in range(ns)]
    labels = field(0, 16); tr = field(16, 80); dim = field(96, 8)
    pmin = field(104, 8); pmax = field(112, 8); dmin = field(120, 8); dmax = field(128, 8); pref = field(136, 80); nsr = field(216, 8)
    return dict(version=f(0, 8), patient=f(8, 88), recording=f(88, 168), startdate=f(168, 176), starttime=f(176, 184), hbytes=int(f(184, 192)),
                reserved=f(192, 236), nrec=int(f(236, 244)), recdur=float(f(244, 252)), ns=ns, labels=labels, transducer=tr, dim=dim,
                pmin=pmin, pmax=pmax, dmin=dmin, dmax=dmax, prefilter=pref, nsr=[int(v) for v in nsr])


def anon_copy(src, dst, h):
    raw = bytearray(open(src, "rb").read(h["hbytes"]))
    raw[8:88] = "X X X X".ljust(80).encode()
    raw[88:168] = "Startdate X X X X".ljust(80).encode() if h["reserved"].startswith("EDF+") else "X".ljust(80).encode()
    raw[168:176] = b"01.01.85"
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        fo.write(raw); fi.seek(h["hbytes"]); shutil.copyfileobj(fi, fo, 64 << 20)


def main():
    if os.path.exists(f"{OUT}/.nemar"): sys.exit("REFUSE: tree has .nemar")
    os.makedirs(X, exist_ok=True)
    if not glob.glob(f"{X}/*/*.EDF") and not glob.glob(f"{OUT}/sub-01/ses-*/ieeg/*.edf"):
        subprocess.run(["tar", "xzf", f"{F}/EP1117_NoAnnots.tar.gz", "-C", X], check=True)
    srcs = {re.search(r"Day(\d+)", os.path.basename(p)).group(1): p for p in glob.glob(f"{X}/*/*.EDF")}
    done = {re.search(r"ses-day(\d+)", p).group(1): p for p in glob.glob(f"{OUT}/sub-01/ses-day*/ieeg/*_ieeg.edf")}
    days = sorted(set(srcs) | set(done), key=int)
    print("DAYS", days, "to_copy", sorted(srcs), "already", sorted(set(done) - set(srcs)), flush=True)
    os.makedirs(OUT, mode=0o700, exist_ok=True)
    import mne
    rep = {"runs": [], "phi_header_fields_nonanonymous": {}}
    sub = "sub-01"
    for day in days:
        p = srcs.get(day) or done[day]
        h = hdr(p)
        size = os.path.getsize(p)
        phi = [] if day not in srcs else [k for k in ("patient", "recording") if h[k] and not re.fullmatch(r"[X ]*|Startdate[X .]*", h[k])]
        if day in srcs and h["startdate"] not in ("01.01.85", "00.00.00", ""): phi.append("startdate")
        if day not in srcs: phi = ["(source already removed; header checked and de-identified in an earlier run)"]
        rep["phi_header_fields_nonanonymous"][day] = phi
        ses = f"ses-day{day}"; d = f"{OUT}/{sub}/{ses}/ieeg"; os.makedirs(d, exist_ok=True)
        ent = f"{sub}_{ses}_task-rest_ieeg"
        if day in srcs:
            anon_copy(p, f"{d}/{ent}.edf", h)
            assert os.path.getsize(f"{d}/{ent}.edf") == size
            os.remove(p)  # extracted scratch copy (re-creatable from the verified tar.gz)
        fs_all = [n / h["recdur"] for n in h["nsr"]]
        annot = [i for i, l in enumerate(h["labels"]) if "Annotations" in l]
        raw = mne.io.read_raw_edf(f"{d}/{ent}.edf", preload=False, verbose="error")
        fs = raw.info["sfreq"]; dur = raw.n_times / fs
        # envelope test on 3 windows of 60 s across the file
        st = []
        for frac in (0.1, 0.5, 0.9):
            a = int(frac * (raw.n_times - 60 * fs)); x = raw.get_data(start=a, stop=a + int(60 * fs))
            st.append(signal_test(x[: min(64, x.shape[0])], fs))
        types = []
        for l, dm in zip(h["labels"], h["dim"]):
            ll = l.upper()
            types.append("MISC" if "ANNOT" in ll else "TRIG" if re.match(r"(DC|TRIG|EVENT)", ll) else "ECG" if ("EKG" in ll or "ECG" in ll) else "EMG" if "EMG" in ll else
                         "EOG" if "EOG" in ll else "SEEG")
        wtsv(f"{d}/{sub}_{ses}_task-rest_channels.tsv", ["name", "type", "units", "low_cutoff", "high_cutoff", "sampling_frequency", "status", "description"],
             [[l, t, (u if u else "n/a"), "n/a", "n/a", round(f_, 4), "good", "EDF label as released"] for l, t, u, f_ in zip(h["labels"], types, h["dim"], fs_all) if "Annotations" not in l])
        nseeg = sum(t == "SEEG" for t in types)
        wjson(f"{d}/{ent}.json", {"TaskName": "rest", "TaskDescription": "Continuous clinical intracranial monitoring (multi-day), no task (Wang et al. 2026).",
              "SamplingFrequency": fs, "PowerLineFrequency": 60, "SoftwareFilters": "n/a", "RecordingType": "continuous", "RecordingDuration": dur,
              "SEEGChannelCount": nseeg, "ECOGChannelCount": 0, "EEGChannelCount": 0, "EOGChannelCount": sum(t == "EOG" for t in types),
              "ECGChannelCount": sum(t == "ECG" for t in types), "EMGChannelCount": sum(t == "EMG" for t in types), "MiscChannelCount": 0,
              "TriggerChannelCount": sum(t == "TRIG" for t in types), "iEEGReference": "as recorded (see paper)", "iEEGGround": "n/a", "ElectricalStimulation": False,
              "SubjectArtefactDescription": f"EDF header de-identified for this draft (patient/recording fields blanked, start date set to 01.01.85; time of day kept). Day {day} of the monitoring."})
        r = dict(ses=ses, n_signals=h["ns"], n_seeg_like=nseeg, fs=fs, fs_set=sorted(set(round(v, 3) for v in fs_all)), file_s=dur, annot_signals=len(annot),
                 n_records=h["nrec"], record_s=h["recdur"], stats=st, size=size, phi_fields=phi, edf_reserved=h["reserved"][:5])
        rep["labels"] = h["labels"]
        rep["runs"].append(r); print("RUN", json.dumps(r), flush=True)
    # electrodes from universalElectrodes_MNI.mat (2 kB) if readable
    try:
        import scipy.io as sio
        m = sio.loadmat(f"{F}/universalElectrodes_MNI.mat", squeeze_me=True)
        print("ELEC_MAT_KEYS", {k: getattr(v, "shape", None) for k, v in m.items() if not k.startswith("__")}, flush=True)
    except Exception as e:
        print("ELEC_MAT_ERR", type(e).__name__, str(e)[:200])
    chans = [l for l in rep["labels"] if "Annotations" not in l]
    for ses_dir in glob.glob(f"{OUT}/{sub}/ses-*/ieeg"):
        ses = ses_dir.split("/")[-2]
        wtsv(f"{ses_dir}/{sub}_{ses}_electrodes.tsv", ["name", "x", "y", "z", "size"], [[l, "n/a", "n/a", "n/a", "n/a"] for l in chans])
        wjson(f"{ses_dir}/{sub}_{ses}_coordsystem.json", {"iEEGCoordinateSystem": "Other", "iEEGCoordinateUnits": "n/a",
              "iEEGCoordinateSystemDescription": "Per-contact coordinates are not given per channel name in the release (universalElectrodes_MNI.mat holds a group MNI table)."})
    wtsv(f"{OUT}/participants.tsv", ["participant_id", "species", "source_id"], [[sub, "homo sapiens", "EP1117"]])
    wjson(f"{OUT}/participants.json", {"species": {"Description": "species"}, "source_id": {"Description": "file-name code of the release"}})
    wjson(f"{OUT}/dataset_description.json", {"Name": "A week in the life of the human brain: multi-day continuous intracranial EEG of one participant (Wang et al. 2026, figshare 30716378)",
          "BIDSVersion": "1.10.0", "DatasetType": "raw", "License": "CC-BY-4.0", "Authors": ["Maxwell B. Wang", "Max G'Sell", "James F. Castellano", "R. Mark Richardson", "Avniel Singh Ghuman"],
          "HowToAcknowledge": "Cite Wang M.B. et al. (2026) A week in the life of the human brain reveals stable states punctuated by chaotic-like transitions, Nature Communications, doi:10.1038/s41467-026-73347-y, and doi:10.6084/m9.figshare.30716378.",
          "ReferencesAndLinks": ["https://doi.org/10.6084/m9.figshare.30716378", "https://doi.org/10.1038/s41467-026-73347-y"],
          "SourceDatasets": [{"DOI": "10.6084/m9.figshare.30716378"}],
          "GeneratedBy": [{"Name": "convert_weeklong.py", "Description": "find9 literature lane: EDF copied with a de-identified header"}]})
    tot_h = sum(r["file_s"] for r in rep["runs"]) / 3600
    open(f"{OUT}/README", "w").write(f"""# A week in the life of the human brain (Wang, G'Sell, Castellano, Richardson & Ghuman 2026, Nat Commun)

Source: figshare 30716378 (CC BY 4.0), EP1117_NoAnnots.tar.gz: continuous clinical EDF files (one per monitoring day) of one
participant (University of Pittsburgh epilepsy monitoring), released without annotations. Each EDF becomes one session
(ses-day<N>). Signal samples are unchanged; the EDF header was de-identified here (patient and recording
identification fields blanked, start date set to 01.01.85, time of day kept). Total {tot_h:.2f} h. Channel types are guessed
from labels (EKG -> ECG, EMG/EOG, DC/trigger -> TRIG, rest -> SEEG); see channels.tsv.
""")
    open(f"{OUT}/.bidsignore", "w").write("code/\n")
    os.makedirs(f"{OUT}/code", exist_ok=True); shutil.copyfile(os.path.abspath(__file__), f"{OUT}/code/convert_weeklong.py")
    rep.update(n_subjects=1, n_recordings=len(rep["runs"]), file_hours=tot_h)
    wjson(f"{D}/conversion_report.json", rep)
    print("SUMMARY", json.dumps({k: v for k, v in rep.items() if k != "runs"}))
    ok = all(abs(s["frac_pos"] - 0.5) < 0.15 for r in rep["runs"] for s in r["stats"])
    print("SIGNAL_OK" if ok else "SIGNAL_CHECK")
    print("CONVERT_OK")


if __name__ == "__main__":
    main()
