# Timing: JamendoLyrics with a 45-second instrumental intro added in front

How close each word's start time is to the labelled time. Only words heard correctly are timed (the WER column covers the rest). Lower error and higher % are better.

| Method | WER | Median error | Mean error | Words within 0.3 s | Within 1 s | Line starts within 1 s | Phantom words per instrumental minute | Songs |
|---|---|---|---|---|---|---|---|---|
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter | 24.5% | 0.04 s | 0.20 s | 90% | 96% | 92% | 4.2 (146) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 24.4% | 0.04 s | 0.20 s | 90% | 96% | 92% | 4.1 (142) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) | 25.9% | 0.04 s | 0.20 s | 90% | 96% | 92% | 6.9 (242) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + phrase-filter | 25.9% | 0.04 s | 0.20 s | 90% | 96% | 92% | 6.8 (238) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter | 26.8% | 0.04 s | 0.22 s | 89% | 94% | 92% | 2.6 (92) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 26.8% | 0.04 s | 0.22 s | 89% | 94% | 92% | 2.6 (92) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) | 29.1% | 0.04 s | 0.23 s | 89% | 94% | 92% | 7.2 (250) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + phrase-filter | 28.9% | 0.04 s | 0.23 s | 89% | 94% | 92% | 7.0 (243) | 20 |
| Known lyrics synced by aligner (vocals), anchored on Whisper's words | (lyrics given) | 0.04 s | 0.64 s | 87% | 93% | 89% | 2.5 (86) | 20 |
| Known lyrics synced by aligner (vocals) | (lyrics given) | 0.05 s | 4.87 s | 78% | 81% | 79% | 11.6 (405) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter | 26.5% | 0.09 s | 0.27 s | 81% | 95% | 89% | 2.5 (88) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter + phrase-filter | 26.5% | 0.09 s | 0.27 s | 81% | 95% | 89% | 2.5 (88) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings | 29.1% | 0.09 s | 0.27 s | 81% | 96% | 89% | 7.5 (260) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + phrase-filter | 28.9% | 0.09 s | 0.27 s | 81% | 96% | 89% | 7.3 (253) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings | 25.9% | 0.09 s | 0.25 s | 82% | 96% | 87% | 6.8 (237) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + phrase-filter | 25.9% | 0.09 s | 0.25 s | 82% | 96% | 87% | 6.7 (233) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter | 24.8% | 0.09 s | 0.25 s | 82% | 96% | 87% | 4.6 (160) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter + phrase-filter | 24.8% | 0.09 s | 0.25 s | 82% | 96% | 87% | 4.5 (156) | 20 |

- **Phantom words**: words output where nobody is singing (intro, solos, outro), i.e. the model hearing lyrics in the instruments. The number in brackets is the total.
- **Mean error** is pulled up by a few words placed far off (e.g. in the wrong chorus); the median shows the typical word.

## Songs from easy to hard

Scored with the default settings (Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter + phrase-filter), easiest first by WER.

| # | Song | Genre | WER | Median timing error | Words within 0.3 s | Line starts within 1 s | Phantom words |
|---|---|---|---|---|---|---|---|
| 1 | Slingshot miracle - Whistler | Blues | 9.3% | 0.04 s | 98% | 100% | 0 |
| 2 | HILA - Give Me The Same | Pop | 9.6% | 0.04 s | 95% | 92% | 0 |
| 3 | Lower Loveday - Is It Right? | Indie | 13.2% | 0.05 s | 93% | 95% | 0 |
| 4 | The.Madpix.Project - One Way Street | Electronic | 13.7% | 0.04 s | 94% | 96% | 4 |
| 5 | Cortez - Feel (Stripped) | Pop | 14.9% | 0.05 s | 87% | 87% | 0 |
| 6 | Jason Miller - Crowdpleaser | Hip-Hop | 15.0% | 0.03 s | 96% | 99% | 0 |
| 7 | Quentin Hannappe - Keep On | Pop | 15.4% | 0.03 s | 99% | 96% | 2 |
| 8 | LUNABLIND - Vision | Pop | 17.0% | 0.04 s | 92% | 85% | 0 |
| 9 | Rxbyn - Bad Side | RNB | 18.4% | 0.04 s | 94% | 97% | 0 |
| 10 | KINEMATIC - Peyote | Rock | 19.0% | 0.04 s | 96% | 85% | 2 |
| 11 | Colour Out - Falling Star | Rock | 20.5% | 0.12 s | 89% | 86% | 2 |
| 12 | Tom Orlando - The One (feat Tina G) | RNB | 22.1% | 0.03 s | 92% | 97% | 15 |
| 13 | Ridgway - Fire Inside | Reggae | 24.0% | 0.04 s | 77% | 85% | 2 |
| 14 | The RINN - Voices | Metal | 33.0% | 0.04 s | 95% | 100% | 2 |
| 15 | Wordsmith - The statement | Hip-Hop | 34.8% | 0.03 s | 76% | 83% | 0 |
| 16 | Moon I mean - Wrong Concept | Reggae | 36.0% | 0.04 s | 87% | 82% | 0 |
| 17 | Pure Mids - The Leader | Indie | 36.8% | 0.05 s | 91% | 100% | 9 |
| 18 | Songwriterz - Back In Time | Pop | 40.3% | 0.04 s | 78% | 88% | 0 |
| 19 | Explosive ear candy - Like The Sun | Pop | 42.6% | 0.04 s | 96% | 98% | 102 |
| 20 | Avercage - Embers | Rock | 68.3% | 0.14 s | 86% | 87% | 2 |

## Words heard in the added instrumental intro

Every song got the same length of intro, made from its own instrumental parts. Ideally 0.

| Method | Words in intros | Per intro minute | Songs with any |
|---|---|---|---|
| Known lyrics synced by aligner (vocals), anchored on Whisper's words | 21 | 1.4 | 6 of 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter | 53 | 3.5 | 7 of 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter + phrase-filter | 53 | 3.5 | 7 of 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter | 62 | 4.1 | 7 of 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 62 | 4.1 | 7 of 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 63 | 4.2 | 5 of 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter | 67 | 4.5 | 5 of 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter + phrase-filter | 69 | 4.6 | 5 of 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter | 73 | 4.9 | 5 of 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + phrase-filter | 124 | 8.3 | 19 of 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + phrase-filter | 126 | 8.4 | 19 of 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings | 128 | 8.5 | 19 of 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) | 130 | 8.7 | 19 of 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + phrase-filter | 173 | 11.5 | 20 of 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + phrase-filter | 173 | 11.5 | 20 of 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings | 180 | 12.0 | 20 of 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) | 180 | 12.0 | 20 of 20 |
| Known lyrics synced by aligner (vocals) | 188 | 12.5 | 16 of 20 |
