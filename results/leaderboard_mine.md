# Leaderboard: your own songs (data/my_songs)

Word error rate (WER) on 19 test songs. Lower is better. Time is transcription time for a 3-minute song on this computer (vocal separation adds about 2 minutes the first time a song is processed).

| # | Model | Vocal separation | VAD | Prompt / hotwords | WER | Wrong / missing / extra words | Time per 3-min song | Songs |
|---|---|---|---|---|---|---|---|---|
| 1 | large-v3-turbo | yes | no | no | **31.4%** | 1275 / 457 / 1113 | 72s | 19/19 |
| 2 | large-v3 | yes | no | no | **32.2%** | 1239 / 403 / 1272 | 216s | 19/19 |
| 3 | large-v3-turbo | yes | no | no (+word times) | **32.7%** | 1300 / 482 / 1185 | 69s | 19/19 |
| 4 | medium.en | yes | no | no | **39.0%** | 1486 / 801 / 1243 | 155s | 19/19 |

## WER by genre

Most genres only have 1-3 songs, so treat these as hints, not conclusions.

| # | Settings | Rap |
|---|---|---|
| 1 | large-v3-turbo__vocals__novad | 31% |
| 2 | large-v3__vocals__novad | 32% |
| 3 | large-v3-turbo__vocals__novad__words | 33% |
| 4 | medium.en__vocals__novad | 39% |
