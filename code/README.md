# Conversion code

## Shipped helpers and provenance (close-out, 3 Nov 2026)

Conversion scripts: `code/convert_weeklong.py`.

Files added in this commit, copied byte-identically from the campaign harness (no code was edited; origin paths: `W` = `/voyager/ceph/groups/sdp190/bpinto/ieeg-nemar-20261005` on Voyager, `P` = `projects/ieeg-nemar-handoff` in the campaign workspace):

| file | origin | sha256 | why |
|---|---|---|---|
| `code/bv.py` | `P/harness/unlock400/bv.py` | `40ee433c415267d39a69f4a99f032431d5c40d9c5c24fe06791de55144ef515b` | imported by `code/convert_weeklong.py` |

The helper copies are the harness versions as of 3 Nov 2026. A helper may have been edited after this dataset was converted; the dataset files, not a re-run, are the reference.

Third-party Python packages imported (not shipped): `mne`, `numpy`, `scipy`. Every other import resolves to the Python standard library or to a file in this `code/` folder.

The scripts contain absolute paths of the conversion environment; `PATHS.md` lists each one and what to use instead. The scripts themselves are unchanged.
