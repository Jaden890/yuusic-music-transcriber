# Leaderboard: JamendoLyrics made nightcore (25% faster, higher pitch)

Word error rate (WER) on 20 test songs. Lower is better. Time is transcription time for a 3-minute song on this computer (vocal separation adds about 2 minutes the first time a song is processed).

| # | Model | Vocal separation | VAD | Prompt / hotwords | WER | Wrong / missing / extra words | Time per 3-min song | Songs |
|---|---|---|---|---|---|---|---|---|
| 1 | large-v3-turbo | no | no | no (+word times) | **28.7%** | 895 / 503 / 238 | 87s | 20/20 |
| 2 | large-v3-turbo | yes | no | no (+word times) | **28.8%** | 829 / 573 / 239 | 96s | 20/20 |

## WER by genre

Most genres only have 1-3 songs, so treat these as hints, not conclusions.

| # | Settings | Blues | Electronic | Hip-Hop | Indie | Metal | Pop | RNB | Reggae | Rock |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | large-v3-turbo__mix__novad__words | 30% | 13% | 28% | 25% | 48% | 23% | 23% | 40% | 46% |
| 2 | large-v3-turbo__vocals__novad__words | 15% | 13% | 35% | 36% | 49% | 20% | 26% | 34% | 41% |
