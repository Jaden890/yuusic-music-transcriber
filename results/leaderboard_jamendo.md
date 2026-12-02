# Leaderboard: JamendoLyrics (English)

Word error rate (WER) on 20 test songs. Lower is better. Time is transcription time for a 3-minute song on this computer (vocal separation adds about 2 minutes the first time a song is processed).

| # | Model | Vocal separation | VAD | Prompt | WER | Wrong / missing / extra words | Time per 3-min song | Songs |
|---|---|---|---|---|---|---|---|---|
| 1 | large-v3-turbo | yes | no | no | **23.2%** | 736 / 290 / 295 | 66s | 20/20 |
| 2 | large-v3 | yes | no | no | **25.5%** | 698 / 391 / 365 | 125s | 20/20 |
| 3 | medium.en | yes | no | no | **26.2%** | 774 / 451 / 265 | 85s | 20/20 |
| 4 | large-v3-turbo | no | no | no | **28.5%** | 764 / 406 / 454 | 74s | 20/20 |
| 5 | large-v3-turbo | yes | yes | no | **30.5%** | 538 / 1041 / 157 | 40s | 20/20 |
| 6 | small.en | yes | no | no | **31.2%** | 920 / 402 / 454 | 38s | 20/20 |
| 7 | distil-large-v3 | yes | no | no | **32.6%** | 904 / 244 / 710 | 69s | 20/20 |
| 8 | large-v3-turbo | no | yes | no | **80.1%** | 193 / 4306 / 59 | 19s | 20/20 |

## WER by genre

Most genres only have 1-3 songs, so treat these as hints, not conclusions.

| # | Settings | Blues | Electronic | Hip-Hop | Indie | Metal | Pop | RNB | Reggae | Rock |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | large-v3-turbo__vocals__novad | 22% | 14% | 22% | 20% | 33% | 18% | 21% | 31% | 36% |
| 2 | large-v3__vocals__novad | 15% | 10% | 29% | 25% | 32% | 15% | 39% | 29% | 30% |
| 3 | medium.en__vocals__novad | 19% | 18% | 27% | 20% | 42% | 21% | 24% | 36% | 36% |
| 4 | large-v3-turbo__mix__novad | 27% | 11% | 22% | 27% | 39% | 23% | 18% | 65% | 40% |
| 5 | large-v3-turbo__vocals__vad | 22% | 17% | 26% | 38% | 54% | 19% | 33% | 48% | 42% |
| 6 | small.en__vocals__novad | 22% | 20% | 32% | 23% | 47% | 28% | 29% | 38% | 42% |
| 7 | distil-large-v3__vocals__novad | 20% | 41% | 28% | 38% | 69% | 31% | 26% | 33% | 41% |
| 8 | large-v3-turbo__mix__vad | 100% | 100% | 30% | 100% | 100% | 91% | 78% | 99% | 100% |
