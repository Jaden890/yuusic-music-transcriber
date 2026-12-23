# Leaderboard: JamendoLyrics with a 45-second instrumental intro added in front

Word error rate (WER) on 20 test songs. Lower is better. Time is transcription time for a 3-minute song on this computer (vocal separation adds about 2 minutes the first time a song is processed).

| # | Model | Vocal separation | VAD | Prompt / hotwords | WER | Wrong / missing / extra words | Time per 3-min song | Songs |
|---|---|---|---|---|---|---|---|---|
| 1 | large-v3-turbo | yes | no | no (+word times) | **25.9%** | 752 / 337 / 387 | 61s | 20/20 |
| 2 | large-v3-turbo | no | no | no (+word times) | **29.1%** | 737 / 431 / 486 | 63s | 20/20 |

## WER by genre

Most genres only have 1-3 songs, so treat these as hints, not conclusions.

| # | Settings | Blues | Electronic | Hip-Hop | Indie | Metal | Pop | RNB | Reggae | Rock |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | large-v3-turbo__vocals__novad__words | 12% | 16% | 26% | 25% | 35% | 25% | 21% | 31% | 39% |
| 2 | large-v3-turbo__mix__novad__words | 26% | 14% | 29% | 29% | 42% | 23% | 20% | 34% | 58% |
