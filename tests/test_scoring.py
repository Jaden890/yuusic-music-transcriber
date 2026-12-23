"""Checks that the scoring code gives the right answers on small, hand-made examples.

Run with:  python -m unittest discover tests
"""
import tempfile
import unittest
from pathlib import Path

from lyrics_transcriber import timing
from lyrics_transcriber.text import expand_reference, normalize, score
from lyrics_transcriber.timing import TimedWord, timing_score


class NormalizeTest(unittest.TestCase):
    def test_case_punctuation_and_apostrophes(self):
        self.assertEqual(normalize("Don't STOP, me-now!"), "dont stop me now")
        self.assertEqual(normalize("I’m here"), normalize("I'm here"))

    def test_section_tags_removed(self):
        self.assertEqual(normalize("[Chorus] la la [Verse 2: Someone]"), "la la")


class ExpandReferenceTest(unittest.TestCase):
    def test_labels_dropped(self):
        self.assertEqual(expand_reference("Verse 1\nhello world\n\nChorus:\nla la"), "hello world\nla la")

    def test_line_repeat(self):
        self.assertEqual(expand_reference("one line (x2)\nnext line\n"), "one line \none line \nnext line")

    def test_stanza_repeat_on_last_line(self):
        self.assertEqual(expand_reference("a\nb (2x)"), "a\nb \na\nb ")

    def test_placeholder_fills_in_earlier_section(self):
        lyrics = "(Hook)\nsing it\nloud\n\nVerse 1\nwords here\n\n(Hook)\n"
        self.assertEqual(expand_reference(lyrics).split("\n"), ["sing it", "loud", "words here", "sing it", "loud"])

    def test_lyric_starting_like_a_label_is_kept(self):
        self.assertEqual(expand_reference("Hook me up tonight"), "Hook me up tonight")


class WerTest(unittest.TestCase):
    def test_perfect(self):
        self.assertEqual(score("Hello, World", "hello world").wer, 0.0)

    def test_counts_each_kind_of_mistake(self):
        kinds = lambda s: (s.substitutions, s.deletions, s.insertions)  # noqa: E731
        self.assertEqual(kinds(score("the cat sat", "the cat sit")), (1, 0, 0))
        self.assertEqual(kinds(score("the cat sat", "the sat")), (0, 1, 0))
        self.assertEqual(kinds(score("the cat sat", "the big cat sat")), (0, 0, 1))
        self.assertAlmostEqual(score("one two three four", "one three four five").wer, 2 / 4)

    def test_empty_transcript_misses_everything(self):
        self.assertEqual(score("one two three", "").wer, 1.0)

    def test_repeats_are_expanded_before_scoring(self):
        # Without expanding "(x2)", singing the line twice would count as 3 extra words.
        self.assertEqual(score("la la la (x2)", "la la la la la la").wer, 0.0)


class TimingScoreTest(unittest.TestCase):
    def ref(self):
        return [TimedWord("hello", 10.0, 10.5, line_start=True), TimedWord("world", 10.6, 11.0),
                TimedWord("again", 20.0, 20.5, line_start=True)]

    def test_onset_errors_for_matched_words(self):
        hyp = [TimedWord("hello", 10.1, 10.4), TimedWord("world", 11.6, 12.0), TimedWord("again", 20.0, 20.4)]
        s = timing_score(self.ref(), hyp, duration=30)
        self.assertEqual(s.matched, 3)
        self.assertEqual([round(e, 2) for e in s.errors], [0.1, 1.0, 0.0])
        self.assertAlmostEqual(s.within_03, 2 / 3)
        self.assertEqual([round(e, 2) for e in s.line_errors], [0.1, 0.0])

    def test_wrong_words_are_not_timed(self):
        hyp = [TimedWord("yellow", 10.0, 10.4), TimedWord("world", 10.6, 11.0)]
        s = timing_score(self.ref(), hyp, duration=30)
        self.assertEqual(s.matched, 1)
        self.assertEqual(len(s.errors), 1)

    def test_phantom_words_where_nobody_sings(self):
        # Singing (with 1 s padding) covers 9-12 s and 19-21.5 s of a 30 s song.
        hyp = [TimedWord("ghost", 2.0, 2.3), TimedWord("hello", 10.0, 10.4), TimedWord("boo", 25.0, 25.2)]
        s = timing_score(self.ref(), hyp, duration=30)
        self.assertEqual(s.phantom_words, 2)
        self.assertAlmostEqual(s.instrumental_seconds, 30 - 3 - 2.5)

    def test_intro_words(self):
        hyp = [TimedWord("ghost", 2.0, 2.3), TimedWord("boo", 25.0, 25.2)]
        s = timing_score(self.ref(), hyp, duration=30, intro=8.0)
        self.assertEqual((s.intro_words, s.phantom_words, s.intro_seconds), (1, 2, 8.0))

    def test_long_word_crossing_the_intro_is_partly_counted(self):
        hyp = [TimedWord("do-do-do-do", 6.0, 10.0)]  # sung at 6.5, 7.5, 8.5 and 9.5 s
        s = timing_score(self.ref(), hyp, duration=30, intro=8.0)
        self.assertEqual((s.intro_words, s.phantom_words), (2, 3))  # singing starts at 9 s

    def test_word_split_in_pieces_counts_once(self):
        ref = [TimedWord("y'all", 5.0, 5.4, line_start=True)]
        s = timing_score(ref, [TimedWord("y'all", 5.1, 5.4)], duration=10)
        self.assertEqual((s.matched, len(s.errors)), (1, 1))

    def test_scores_add_up(self):
        a = timing_score(self.ref(), [TimedWord("hello", 10.0, 10.4)], duration=30)
        total = a + a
        self.assertEqual((total.matched, len(total.errors), total.ref_words), (2, 2, 6))


class LrcTest(unittest.TestCase):
    def write(self, text: str) -> Path:
        f = Path(tempfile.mkdtemp()) / "song.lrc"
        f.write_text(text, encoding="utf-8")
        return f

    def test_lines_metadata_and_repeated_stamps(self):
        f = self.write("[ar:Someone]\n[ti:Song]\n[00:20.00]second line\n[00:10.50][01:00.00]first line\n[00:30.00]\n")
        self.assertEqual(timing.read_lrc(f), [(10.5, "first line"), (20.0, "second line"), (60.0, "first line")])
        self.assertEqual(timing.lrc_lyrics_text(f), "first line\nsecond line\nfirst line")

    def test_only_first_word_of_a_line_is_timed(self):
        ref = timing.lrc_reference(self.write("[00:10.00]hello there world\n"))
        self.assertEqual([(w.text, w.start, w.line_start) for w in ref],
                         [("hello", 10.0, True), ("there", None, False), ("world", None, False)])

    def test_lrc_scores_line_starts_and_intro_phantoms(self):
        ref = timing.lrc_reference(self.write("[00:10.00]hello there\n[00:20.00]again\n"))
        hyp = [TimedWord("intro", 3.0, 3.2), TimedWord("hello", 10.4, 10.6), TimedWord("there", 10.7, 11.0),
               TimedWord("again", 19.5, 19.9)]
        s = timing_score(ref, hyp, duration=30)
        self.assertEqual(s.errors, [])  # no word-level labels
        self.assertEqual([round(e, 2) for e in s.line_errors], [0.4, -0.5])
        self.assertEqual(s.phantom_words, 1)
        self.assertAlmostEqual(s.instrumental_seconds, 9.0)


class PhraseFilterTest(unittest.TestCase):
    def test_drops_invented_phrases_only(self):
        from lyrics_transcriber.asr import Segment
        from lyrics_transcriber.postprocess import phrase_filter

        segs = [Segment(0, 2, "Thank you for listening.", []), Segment(2, 4, "Thanks for watching!", []),
                Segment(5, 8, "See you next time, baby", []), Segment(9, 10, "Thank you", [])]
        self.assertEqual([s.text for s in phrase_filter(segs)], ["See you next time, baby", "Thank you"])


class LongIntroTest(unittest.TestCase):
    def test_instrumental_parts_avoid_singing(self):
        from lyrics_transcriber.testset import _instrumental_parts

        ref = [TimedWord("a", 5.0, 6.0), TimedWord("b", 6.5, 7.0), TimedWord("c", 20.0, 21.0)]
        self.assertEqual(_instrumental_parts(ref, duration=30.0), [(0.0, 4.0), (8.0, 19.0), (22.0, 30.0)])


if __name__ == "__main__":
    unittest.main()
