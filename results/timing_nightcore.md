# Timing: JamendoLyrics made nightcore (25% faster, higher pitch)

How close each word's start time is to the labelled time. Only words heard correctly are timed (the WER column covers the rest). Lower error and higher % are better.

| Method | WER | Median error | Mean error | Words within 0.3 s | Within 1 s | Line starts within 1 s | Phantom words per instrumental minute | Songs |
|---|---|---|---|---|---|---|---|---|
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter | 28.3% | 0.03 s | 0.22 s | 87% | 96% | 93% | 3.3 (50) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 28.3% | 0.03 s | 0.22 s | 87% | 96% | 93% | 3.3 (50) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) | 28.8% | 0.03 s | 0.22 s | 87% | 96% | 93% | 6.0 (92) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + phrase-filter | 28.8% | 0.03 s | 0.22 s | 87% | 96% | 93% | 6.0 (92) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter | 28.4% | 0.04 s | 0.23 s | 86% | 95% | 91% | 1.6 (24) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + quiet-filter + phrase-filter | 28.4% | 0.04 s | 0.23 s | 86% | 95% | 91% | 1.6 (24) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) | 28.7% | 0.04 s | 0.25 s | 86% | 95% | 91% | 4.6 (70) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (vocals) + phrase-filter | 28.7% | 0.04 s | 0.25 s | 86% | 95% | 91% | 4.3 (66) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) + quiet-filter | 28.3% | 0.04 s | 0.27 s | 82% | 94% | 90% | 1.6 (25) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) + quiet-filter + phrase-filter | 28.3% | 0.04 s | 0.27 s | 82% | 94% | 90% | 1.6 (25) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) | 28.7% | 0.04 s | 0.29 s | 82% | 94% | 90% | 4.9 (75) | 20 |
| Whisper large-v3-turbo, full mix -> re-timed by aligner (mix) + phrase-filter | 28.7% | 0.04 s | 0.29 s | 82% | 94% | 90% | 4.6 (71) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) + quiet-filter | 28.3% | 0.04 s | 0.28 s | 82% | 94% | 90% | 3.1 (48) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) + quiet-filter + phrase-filter | 28.3% | 0.04 s | 0.28 s | 82% | 94% | 90% | 3.1 (48) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) | 28.8% | 0.04 s | 0.28 s | 82% | 94% | 90% | 6.2 (95) | 20 |
| Whisper large-v3-turbo, vocals -> re-timed by aligner (mix) + phrase-filter | 28.8% | 0.04 s | 0.28 s | 82% | 94% | 90% | 6.2 (95) | 20 |
| Known lyrics synced by aligner (vocals), anchored on Whisper's words | (lyrics given) | 0.04 s | 0.80 s | 80% | 89% | 88% | 6.4 (98) | 20 |
| Known lyrics synced by aligner (vocals) | (lyrics given) | 0.04 s | 2.24 s | 74% | 78% | 78% | 17.5 (267) | 20 |
| Known lyrics synced by aligner (mix) | (lyrics given) | 0.06 s | 3.49 s | 64% | 68% | 68% | 30.5 (466) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter | 28.3% | 0.07 s | 0.25 s | 85% | 96% | 94% | 1.6 (25) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + quiet-filter + phrase-filter | 28.3% | 0.07 s | 0.25 s | 85% | 96% | 94% | 1.6 (25) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings | 28.7% | 0.07 s | 0.26 s | 85% | 96% | 94% | 4.6 (71) | 20 |
| Whisper large-v3-turbo, full mix -> Whisper timings + phrase-filter | 28.7% | 0.07 s | 0.26 s | 85% | 96% | 94% | 4.4 (67) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings | 28.8% | 0.07 s | 0.23 s | 85% | 97% | 94% | 6.4 (97) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + phrase-filter | 28.8% | 0.07 s | 0.23 s | 85% | 97% | 94% | 6.4 (97) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter | 28.2% | 0.07 s | 0.24 s | 85% | 97% | 94% | 3.3 (51) | 20 |
| Whisper large-v3-turbo, vocals -> Whisper timings + quiet-filter + phrase-filter | 28.2% | 0.07 s | 0.24 s | 85% | 97% | 94% | 3.3 (51) | 20 |

- **Phantom words**: words output where nobody is singing (intro, solos, outro), i.e. the model hearing lyrics in the instruments. The number in brackets is the total.
- **Mean error** is pulled up by a few words placed far off (e.g. in the wrong chorus); the median shows the typical word.

## Songs from easy to hard

Scored with the default settings (Whisper large-v3-turbo, vocals -> re-timed by aligner (vocals) + quiet-filter + phrase-filter), easiest first by WER.

| # | Song | Genre | WER | Median timing error | Words within 0.3 s | Line starts within 1 s | Phantom words |
|---|---|---|---|---|---|---|---|
| 1 | Explosive ear candy - Like The Sun | Pop | 10.2% | 0.03 s | 91% | 95% | 12 |
| 2 | Cortez - Feel (Stripped) | Pop | 10.7% | 0.03 s | 92% | 97% | 0 |
| 3 | The.Madpix.Project - One Way Street | Electronic | 13.1% | 0.04 s | 87% | 96% | 0 |
| 4 | HILA - Give Me The Same | Pop | 14.3% | 0.03 s | 95% | 89% | 0 |
| 5 | Slingshot miracle - Whistler | Blues | 14.8% | 0.02 s | 95% | 97% | 0 |
| 6 | Quentin Hannappe - Keep On | Pop | 15.4% | 0.03 s | 87% | 83% | 0 |
| 7 | Lower Loveday - Is It Right? | Indie | 16.0% | 0.05 s | 72% | 81% | 0 |
| 8 | KINEMATIC - Peyote | Rock | 19.0% | 0.04 s | 96% | 86% | 2 |
| 9 | Rxbyn - Bad Side | RNB | 20.5% | 0.03 s | 90% | 100% | 0 |
| 10 | Ridgway - Fire Inside | Reggae | 21.7% | 0.03 s | 75% | 87% | 2 |
| 11 | Jason Miller - Crowdpleaser | Hip-Hop | 21.9% | 0.03 s | 93% | 98% | 0 |
| 12 | Colour Out - Falling Star | Rock | 22.3% | 0.08 s | 92% | 93% | 0 |
| 13 | LUNABLIND - Vision | Pop | 28.1% | 0.04 s | 84% | 85% | 3 |
| 14 | Tom Orlando - The One (feat Tina G) | RNB | 30.3% | 0.03 s | 89% | 96% | 23 |
| 15 | Songwriterz - Back In Time | Pop | 43.3% | 0.04 s | 79% | 91% | 0 |
| 16 | Wordsmith - The statement | Hip-Hop | 46.3% | 0.03 s | 78% | 100% | 0 |
| 17 | Moon I mean - Wrong Concept | Reggae | 47.4% | 0.04 s | 87% | 83% | 1 |
| 18 | The RINN - Voices | Metal | 49.3% | 0.04 s | 87% | 100% | 2 |
| 19 | Pure Mids - The Leader | Indie | 58.8% | 0.06 s | 75% | 100% | 5 |
| 20 | Avercage - Embers | Rock | 75.7% | 0.10 s | 78% | 88% | 0 |
