# Timing: JamendoLyrics (English), every word's time labelled by hand

How close each word's start time is to the labelled time. Only words heard correctly are timed (the WER column covers the rest). Lower error and higher % are better.

| Method | WER | Median error | Mean error | Words within 0.3 s | Within 1 s | Line starts within 1 s | Phantom words per instrumental minute | Songs |
|---|---|---|---|---|---|---|---|---|
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (vocals) + quiet-filter | 23.4% | 0.04 s | 0.14 s | 92% | 97% | 94% | 1.9 (38) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 23.4% | 0.04 s | 0.14 s | 92% | 97% | 94% | 1.9 (38) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (vocals) | 23.7% | 0.04 s | 0.14 s | 92% | 97% | 94% | 2.8 (56) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (vocals) + phrase-filter | 23.7% | 0.04 s | 0.14 s | 92% | 97% | 94% | 2.8 (56) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (vocals) + quiet-filter | 29.6% | 0.04 s | 0.25 s | 92% | 96% | 94% | 10.7 (212) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 29.6% | 0.04 s | 0.25 s | 92% | 96% | 94% | 10.7 (212) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (vocals) | 32.7% | 0.04 s | 0.25 s | 92% | 96% | 94% | 20.0 (397) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (vocals) + phrase-filter | 32.6% | 0.04 s | 0.25 s | 92% | 96% | 94% | 19.8 (394) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) | 23.3% | 0.04 s | 0.16 s | 92% | 97% | 93% | 3.2 (64) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + phrase-filter | 23.3% | 0.04 s | 0.16 s | 92% | 97% | 93% | 3.2 (64) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter | 22.8% | 0.04 s | 0.16 s | 92% | 96% | 93% | 1.6 (32) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 22.8% | 0.04 s | 0.16 s | 92% | 96% | 93% | 1.6 (32) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) | 25.4% | 0.04 s | 0.19 s | 91% | 96% | 92% | 4.9 (97) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + phrase-filter | 25.3% | 0.04 s | 0.19 s | 91% | 96% | 92% | 4.7 (93) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter | 24.7% | 0.04 s | 0.19 s | 91% | 96% | 92% | 2.7 (53) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 24.7% | 0.04 s | 0.19 s | 91% | 96% | 92% | 2.7 (53) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (mix) + quiet-filter | 23.4% | 0.04 s | 0.18 s | 89% | 96% | 92% | 1.9 (37) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (mix) + quiet-filter + phrase-filter | 23.4% | 0.04 s | 0.18 s | 89% | 96% | 92% | 1.9 (37) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (mix) | 23.7% | 0.04 s | 0.18 s | 89% | 96% | 92% | 2.8 (56) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> re-timed by aligner (mix) + phrase-filter | 23.7% | 0.04 s | 0.18 s | 89% | 96% | 92% | 2.8 (56) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) + quiet-filter | 24.7% | 0.04 s | 0.20 s | 89% | 96% | 92% | 2.3 (45) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) + quiet-filter + phrase-filter | 24.7% | 0.04 s | 0.20 s | 89% | 96% | 92% | 2.3 (45) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (mix) + quiet-filter | 29.5% | 0.04 s | 0.29 s | 89% | 95% | 92% | 11.6 (230) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (mix) + quiet-filter + phrase-filter | 29.5% | 0.04 s | 0.29 s | 89% | 95% | 92% | 11.6 (230) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) | 25.4% | 0.04 s | 0.21 s | 89% | 96% | 92% | 4.7 (94) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) + phrase-filter | 25.3% | 0.04 s | 0.21 s | 89% | 96% | 92% | 4.5 (90) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (mix) | 32.7% | 0.04 s | 0.30 s | 89% | 95% | 92% | 21.2 (421) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> re-timed by aligner (mix) + phrase-filter | 32.6% | 0.04 s | 0.30 s | 89% | 95% | 92% | 21.0 (418) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) | 23.3% | 0.04 s | 0.21 s | 89% | 95% | 91% | 3.3 (66) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) + phrase-filter | 23.3% | 0.04 s | 0.21 s | 89% | 95% | 91% | 3.3 (66) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) + quiet-filter | 22.9% | 0.04 s | 0.21 s | 89% | 95% | 91% | 1.6 (32) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) + quiet-filter + phrase-filter | 22.9% | 0.04 s | 0.21 s | 89% | 95% | 91% | 1.6 (32) | 20 |
| Known lyrics synced by aligner (vocals), anchored on Whisper's words | (lyrics given) | 0.04 s | 0.66 s | 88% | 93% | 91% | 5.2 (103) | 20 |
| Known lyrics synced by aligner (vocals) | (lyrics given) | 0.04 s | 1.95 s | 82% | 85% | 85% | 12.8 (255) | 20 |
| Known lyrics synced by aligner (mix) | (lyrics given) | 0.05 s | 2.25 s | 78% | 83% | 81% | 15.6 (310) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter | 24.7% | 0.09 s | 0.26 s | 83% | 97% | 90% | 2.5 (50) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter + phrase-filter | 24.7% | 0.09 s | 0.26 s | 83% | 97% | 90% | 2.5 (50) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings | 25.4% | 0.09 s | 0.26 s | 83% | 97% | 90% | 4.7 (94) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + phrase-filter | 25.3% | 0.09 s | 0.26 s | 83% | 97% | 90% | 4.5 (90) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> Whisper timings + quiet-filter | 23.4% | 0.09 s | 0.24 s | 82% | 96% | 87% | 2.2 (43) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> Whisper timings + quiet-filter + phrase-filter | 23.4% | 0.09 s | 0.24 s | 82% | 96% | 87% | 2.2 (43) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> Whisper timings | 23.7% | 0.09 s | 0.24 s | 82% | 96% | 87% | 3.1 (62) | 20 |
| Whisper large-v3-turbo, vocals (htdemucs_ft) -> Whisper timings + phrase-filter | 23.7% | 0.09 s | 0.24 s | 82% | 96% | 87% | 3.1 (62) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings | 23.3% | 0.10 s | 0.26 s | 82% | 95% | 85% | 3.6 (71) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + phrase-filter | 23.3% | 0.10 s | 0.26 s | 82% | 95% | 85% | 3.6 (71) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter | 22.8% | 0.10 s | 0.26 s | 82% | 95% | 85% | 2.0 (40) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter + phrase-filter | 22.8% | 0.10 s | 0.26 s | 82% | 95% | 85% | 2.0 (40) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> Whisper timings + quiet-filter | 29.8% | 0.10 s | 0.34 s | 81% | 94% | 81% | 9.9 (196) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> Whisper timings + quiet-filter + phrase-filter | 29.8% | 0.10 s | 0.34 s | 81% | 94% | 81% | 9.9 (196) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> Whisper timings | 32.7% | 0.10 s | 0.37 s | 81% | 94% | 82% | 18.8 (374) | 20 |
| Whisper large-v3-turbo, vocals, hotwords: title -> Whisper timings + phrase-filter | 32.6% | 0.10 s | 0.37 s | 81% | 94% | 82% | 18.6 (371) | 20 |

- **Phantom words**: words output where nobody is singing (intro, solos, outro), i.e. the model hearing lyrics in the instruments. The number in brackets is the total.
- **Mean error** is pulled up by a few words placed far off (e.g. in the wrong chorus); the median shows the typical word.

## Songs from easy to hard

Scored with the default settings (Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter + phrase-filter), easiest first by WER.

| # | Song | Genre | WER | Median timing error | Words within 0.3 s | Line starts within 1 s | Phantom words |
|---|---|---|---|---|---|---|---|
| 1 | Explosive ear candy - Like The Sun | Pop | 3.8% | 0.04 s | 94% | 86% | 5 |
| 2 | Slingshot miracle - Whistler | Blues | 9.9% | 0.04 s | 99% | 97% | 0 |
| 3 | Cortez - Feel (Stripped) | Pop | 11.0% | 0.04 s | 91% | 90% | 0 |
| 4 | Jason Miller - Crowdpleaser | Hip-Hop | 11.9% | 0.03 s | 97% | 99% | 0 |
| 5 | Lower Loveday - Is It Right? | Indie | 12.3% | 0.05 s | 91% | 84% | 0 |
| 6 | LUNABLIND - Vision | Pop | 12.8% | 0.03 s | 94% | 92% | 0 |
| 7 | The.Madpix.Project - One Way Street | Electronic | 13.7% | 0.03 s | 93% | 96% | 4 |
| 8 | Quentin Hannappe - Keep On | Pop | 13.7% | 0.03 s | 97% | 96% | 0 |
| 9 | KINEMATIC - Peyote | Rock | 18.4% | 0.05 s | 94% | 79% | 3 |
| 10 | Tom Orlando - The One (feat Tina G) | RNB | 19.3% | 0.03 s | 93% | 98% | 13 |
| 11 | Colour Out - Falling Star | Rock | 19.6% | 0.11 s | 98% | 100% | 0 |
| 12 | HILA - Give Me The Same | Pop | 19.9% | 0.04 s | 97% | 95% | 0 |
| 13 | Rxbyn - Bad Side | RNB | 23.4% | 0.04 s | 92% | 96% | 0 |
| 14 | Ridgway - Fire Inside | Reggae | 24.3% | 0.04 s | 80% | 89% | 4 |
| 15 | Pure Mids - The Leader | Indie | 28.9% | 0.05 s | 87% | 100% | 3 |
| 16 | The RINN - Voices | Metal | 36.5% | 0.04 s | 99% | 100% | 0 |
| 17 | Wordsmith - The statement | Hip-Hop | 37.2% | 0.03 s | 79% | 89% | 0 |
| 18 | Moon I mean - Wrong Concept | Reggae | 38.2% | 0.03 s | 91% | 94% | 0 |
| 19 | Songwriterz - Back In Time | Pop | 41.2% | 0.03 s | 83% | 85% | 0 |
| 20 | Avercage - Embers | Rock | 67.2% | 0.10 s | 89% | 79% | 0 |
