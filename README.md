[![DOI](https://img.shields.io/badge/DOI-10.82901%2Fnemar.nm000630-blue)](https://doi.org/10.82901/nemar.nm000630)

# A Week in the Life of the Human Brain: Stable States Punctuated by Chaotic-Like Transitions

This dataset is the multi-day continuous intracranial EEG of one participant, from the public Figshare release 10.6084/m9.figshare.30716378.v1 (CC BY 4.0), converted to BIDS. The release is the Wang, G'Sell, Castellano, Richardson & Ghuman (2026) study, Nature Communications, doi:10.1038/s41467-026-73347-y.

Release scope: this conversion uses only the one-participant public source (Figshare release 10.6084/m9.figshare.30716378.v1). It does not include the separately described 20-participant cohort.

## Contents

- 1 participant (`sub-01`)
- 5 sessions (`ses-day1`, `ses-day2`, `ses-day4`, `ses-day5`, `ses-day6`), one continuous EDF recording per session (one monitoring day each)
- 5 EDF iEEG recordings, 109.22 h in total (sum of the recording durations in the sidecars: 393193 s)
- 129 channels per recording: 78 SEEG, 29 EEG, 2 ECG, 19 MISC, 1 TRIG. Channel names and types are identical across all five recordings.
- Sampling rate 500 Hz

The source archive is `EP1117_NoAnnots.tar.gz`. The source file `universalElectrodes_MNI.mat` (a group MNI electrode table) is not included.

## Conversion

Each EDF is kept as EDF. The header was de-identified: the patient and recording identification fields are blanked and the start date is set to 01.01.85. The time of day is kept. Signal samples are unchanged.

Free-text EDF annotation labels were replaced with a generic event label, and their onsets and durations are kept. Three labels were replaced.

## Channels

- LA1–LA10, LB1–LB12, LC1–LC12, LD1–LD12, LE1–LE8, LF1–LF12, LG1–LG12: SEEG contacts (78 in total)
- FP1, FP2, F3, F4, C3, C4, P3, P4, `01`, O2, F7, F8, T3–T6, FZ, CZ, PZ, A1, A2, T1, T2, F9, F10, T9, T10, P9, P10: EEG (29)
- EKG1, EKG2: ECG (2)
- Patient Event: TRIG (1)
- C110–C128: MISC (19)

All source channels and samples are retained. Large channel-specific DC offsets and inactive auxiliary channels are kept as recorded and are not amplitude envelopes.

## Amplitude resolution

The samples are whole numbers of a fixed step, given by the EDF header. The step is **15.5 µV in ses-day1, ses-day2, ses-day4 and ses-day6** and 0.48 µV in ses-day5, for every channel. The conversion did not change the samples.

15.5 µV is coarse for quiet channels. We measured the standard deviation (SD) of the 107 SEEG and EEG channels in 24 random windows of 20 s per recording and took the median for each channel:

| Session | Step (µV) | SD of the quietest channel (µV) | Median SD, SEEG (µV) | Median SD, EEG (µV) | Channels with an SD below two steps |
|---|---|---|---|---|---|
| ses-day1 | 15.5 | 9 | 30 | 26 | 61 of 107 |
| ses-day2 | 15.5 | 91 | 144 | 143 | 0 |
| ses-day4 | 15.5 | 10 | 44 | 25 | 30 of 107 |
| ses-day5 | 0.48 | 13 | 51 | 25 | 0 |
| ses-day6 | 15.5 | 11 | 62 | 28 | 21 of 107 |

- In the channels below two steps, small and fast activity is partly or fully lost in the rounding. The quietest channels take only 5 or 6 different values in 20 s. Be careful with high frequencies, low amplitudes and entropy measures there.
- Compare ses-day5 with the other sessions only after rounding it to the same step.
- In ses-day2 all channels vary more than on the other days and share much of their signal (median correlation with the common signal 0.88, against 0.49 to 0.62). This may be noise on the reference; consider another reference before use.

## Source and licence

- Source record: https://doi.org/10.6084/m9.figshare.30716378 (version 1), licence CC BY 4.0.
- Only the de-identified recordings and BIDS metadata are included. The source archive, video, audio and imaging are not.

## Ethics

University of Pittsburgh Institutional Review Board; written informed consent (Wang et al. 2026, Nature Communications, doi:10.1038/s41467-026-73347-y).

## File Organization

```
dataset_description.json
participants.tsv
participants.json
README
CHANGES
LICENSE
sub-01/
  ses-day1/ieeg/   (also ses-day2, ses-day4, ses-day5, ses-day6)
    sub-01_ses-dayN_task-rest_ieeg.edf      continuous EDF recording
    sub-01_ses-dayN_task-rest_ieeg.json     recording metadata
    sub-01_ses-dayN_task-rest_channels.tsv  channel names, types, units
    sub-01_ses-dayN_electrodes.tsv          channel list (coordinates n/a)
    sub-01_ses-dayN_coordsystem.json        coordinate system (Other, n/a)
code/
  convert_weeklong.py   conversion script
  bv.py                 shared helpers used by the script
  README.md             script usage and limits
```

- There is no `*_events.tsv` file. Event markers are carried inside the EDF recordings: the "Patient Event" trigger channel (listed in `*_channels.tsv` as TRIG), and any EDF+ annotation signals, which are not listed in `*_channels.tsv`.
- There is no `*_scans.tsv` file.
- Native signal sampling is 500 Hz. The annotation storage rate is not a neural sampling rate.
- Contact coordinates are not given per channel. The `*_coordsystem.json` files declare the coordinate system as `Other` with units `n/a`.
- `.bidsignore`, `.gitignore` and `.github/` are repository files and are not part of the BIDS dataset.
