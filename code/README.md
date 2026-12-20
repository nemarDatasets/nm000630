# Conversion code

Scripts used to convert the one-participant public release (Figshare 10.6084/m9.figshare.30716378.v1) to this BIDS dataset.

| file | purpose |
|---|---|
| `convert_weeklong.py` | Reads the EDF files from the release archive, writes de-identified EDF copies (header fields blanked, start date set to 01.01.85, signal samples unchanged) and the BIDS sidecars. |
| `bv.py` | Shared helpers: TSV and JSON writers, a BrainVision writer, a restricted pickle loader, and a signal-statistics test. |

## Usage

```
python3 convert_weeklong.py --work-dir <PATH_TO_WORK_DIR> --out-dir <PATH_TO_BIDS_OUTPUT>
```

`<PATH_TO_WORK_DIR>` must contain `files/EP1117_NoAnnots.tar.gz` and `files/universalElectrodes_MNI.mat` from the Figshare release.

Requirements: Python 3, `mne`, `numpy`, `scipy`. All other imports are from the standard library or from this folder.

## Limits

- The channel `type` values in `channels.tsv` were assigned during curation. The label rules in `convert_weeklong.py` do not reproduce them exactly, so the dataset files, not a re-run of the script, are the reference.
- The curated `README` and `CHANGES` are maintained by hand; the script does not generate them.
- The script deletes its extracted scratch copy of each EDF after copying it (`os.remove` in `main`). The copy is re-creatable from the release archive.
