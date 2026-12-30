# cordelia — ear-training drills that write down every answer

A mode asks, you answer, and everything is recorded. A mode writes a *score*
(what sounds when) and a *key* (what was asked, when, and the right answer),
the renderer turns the score into one WAV, the collector plays it and logs
every key you press with its time, the scorer matches presses to questions
afterwards, and `stats` reads the record. Nothing reacts while the audio
plays, and nothing on screen says whether you were right. Standard library
only; the spoken answers come from macOS `say`, and the audio is played by
`cordelia/player.swift`, compiled with `swiftc` the first time (`afplay` without it).

`CHEATSHEET.md` lists every command, flag and key in a line each, and is the
page to keep current: a change to a command updates it in the same commit.
That matters more than keeping this README current; the README explains how
things work and can lag, the cheat sheet is what gets read before typing.

```sh
cordelia                                           # the drill played last, at its settings
cordelia degrees                                   # every setting the last degrees session's (at first: 4 min, 50 BPM, major, any key)
cordelia degrees minor --minutes 5
python3 -m cordelia degrees                        # the same, from the repo
python3 -m cordelia degrees 1 2 b3 4 5 b6 b7 --key D Eb E   # a key drawn from these each session (all = the twelve); any list of degrees is an exercise; minor = this list, all = the twelve
python3 -m cordelia degrees 1 2 5 6                # a list never typed before is a new exercise from this session on
python3 -m cordelia degrees minor --range 0 12     # semitones under and over the tonic: here the tonic up to its octave (at first 5 17, as it always was)
python3 -m cordelia degrees --tag headphones       # sticky, like teepee; --tag none clears
python3 -m cordelia chords --ambient --minutes 60   # any mode: the same audio, no keys read, nothing recorded
python3 -m cordelia melody                         # the last melody session's settings (at first: 5 min, four notes on 1 to 5, mostly stepwise, 55 BPM), its degrees said after
python3 -m cordelia melody 1 2 b3 4 5 --length 3 --key G
python3 -m cordelia melody minor --length 4 8 --tunes essen/europa   # whole phrases of folk songs, four to eight notes, not drawn notes (--tunes none: drawn again)
python3 -m cordelia melody minors --with b3 7 --tunes bach   # only melodies that have a b3 and a 7 (--with none: any)
python3 -m cordelia melody minor --range low       # = E1 0 12, a bass line: the tonic (E1 to Eb2) up to its octave (high = G4 0 12)
python3 -m cordelia melody minor --range E1 0 19   # the same, up to the fifth over the octave
python3 -m cordelia chords                         # the last chords session's settings (at first: 4 min, 50 BPM, the triads, the arpeggio before the answer)
python3 -m cordelia chords sevenths --answer visual --arpeggio after   # no voice: the name on the screen, then the arpeggio
python3 -m cordelia chords maj7 dom7 --voicing inverted --range wide     # just those two, in any position, the roots over two octaves
python3 -m cordelia numerals major                 # chords in a key: which one, its Roman numeral typed out (V, ii, viio)
python3 -m cordelia numerals I IV V vi --bass yes  # just those four, a bass note under each chord
python3 -m cordelia numerals minor V V7/V bII --key D A   # the list is any numerals: the minor key's own, its V, the V7 of V, the flat two
python3 -m cordelia numerals big18 --bass yes       # the eighteen chords of the classical style, each on the bass note its figure says (V65: V7 over its third); V7 is right for it, with a figure or without
python3 -m cordelia numerals big18 minor --bass yes --ask inversion   # the minor key's seventeen, each right only figure and all (V65, i64)
python3 -m cordelia numerals big18 --bass yes --ask root   # the easy one: the number of the chord's root, 5 for V, V7 and V65
python3 -m cordelia progressions major --length 4 --hearings 2   # four chords in a row, their numerals typed out with a space between
python3 -m cordelia progressions big18 --from bach --voicing smooth --bass yes   # four chords in a row as a Bach chorale has them, the chords led into one another over a bass line
python3 -m cordelia changes 1 10 --gaps 1          # progressions songs have, the first ten: one chord of each left out, to type (6m, 57)
python3 -m cordelia changes 1 50 --gaps all        # all 47, every chord typed: 1 5 6m 4
python3 -m cordelia review                         # listen to b3 4 b7 in a fresh key: cadence, scales, the tonic, pairs, triples, named, on a staff as it plays; nothing recorded
python3 -m cordelia review b3 4 --minutes 2 --bpm 50
python3 -m cordelia stats                          # the last exercise played: right% as a moving average, trend, confusions
python3 -m cordelia stats --degrees minor --tag headphones
python3 -m cordelia stats --mode melody            # the last melody session's recipe
python3 -m cordelia stats --bars 20                # 20 bars in the moving average instead of one a column, in the same width: fewer are fatter
python3 -m cordelia stats --full                   # the whole record: every drill in one table, each mode's and drill's last 100 questions against the 100 before and the 100 before those, the degrees by mix-up,
                                                   # speed, key, register, the note before and hour, melodies (note by note, the pairs of notes missed most, and every
                                                   # run of two and of three notes as a dot: times heard against right%), chords, numerals, progressions, records
python3 -m cordelia history degrees                # every combination of settings played, its sessions, minutes, right%, last played
python3 -m cordelia journal                        # minutes practised, a cell per day, a column per week
python3 -m cordelia routine                        # the day's drills in order: prints data/routine.txt, a file to edit by hand
python3 -m cordelia quick                          # half a minute of one line of the routine, any of them (quick changes: of that drill); recorded, and no later session starts from its settings
python3 -m cordelia rescore                        # rebuild answers from the raw presses
python3 -m cordelia tags | data
```

Every drill setting left off the command line is the last session's of that
drill (`cli.remember`), the mode's default before there is one. That includes
the `--key` list: each session draws its key from it, never the last session's
when the list has another.

`~/.local/bin/cordelia` is a two-line wrapper that runs `python3 -m cordelia`
from this checkout; `pip install -e .` does the same.

### The `degrees` mode

Over a breathing drone, rooted two
octaves under the middle-register tonic (C2 for C), its core steady and its
fifths and shimmer above swelling in and out over several seconds, with
the note timbre of the additive tone (four damped harmonics, softer as it rises). The drone fades in for a beat, then tonic, fifth and tonic an
octave up (a beat each) set the key (when the list is `major` or `minor`, the whole scale
instead, up to the tonic on top, over the tonic and fifth an octave down, as a melody
session opens), and after two beats of rest the
questions start, each at 50 BPM (1.2 s a beat; `--bpm` changes it):

```
beats 1-2   the note           — press 1-7 (8 is 1), or h , . n e i l (u is 1); the same key twice, or shifted, for the flat (33 or > = ♭3), a third time for the natural again
            — a degree the list asks only flat, or only natural, is that whatever the key (minor: 3, 33 and > are all ♭3; major: all 3), since 2026-11-16
beats 3-4   the note fades, a click on each beat — the answer window; the last key pressed in it counts (silence until 2026-12-02)
beat  5     the voice says it  — "four", "flat seven"
beats 6-7   the note again
beat  8     rest
```

The word is as long at any tempo: it gets the beats it lasts, less 0.3 s that its end may
run under the note again (since 2026-11-16), so it is one beat up to 110 BPM and 100 BPM
asks twice what 50 does; faster, a "flat" word takes two.

Each session draws its key from the `--key` list (all twelve until one is
given), never the one the last session was in. The session asks the degrees listed on the command line,
any of `1 b2 2 b3 3 4 b5 5 b6 6 b7 7` (`major`, `minor`, `minors` and `all` expand
to lists while typing; only the list is stored; `minors`, since 2026-12-09, is the minor with 6 and 7 too, the natural, harmonic and melodic together). The list is the exercise:
there is no level table, `cordelia degrees 1 2 5 6` is a new exercise the
first time it is typed, and the stats keep each list apart. Without a list
the last degrees session's is asked again. Every degree is typeable
whatever the list, so a ♭3 answered in a major session is recorded as ♭3.
`--range` says how many semitones under and over the tonic the notes go (`--range 5 17`:
from the fifth under it to the fourth over its octave), and every note in between that is a
degree of the list is asked, so the range moves with the key. A note before the two numbers
is the lowest the tonic may be (`--range E1 0 12`: the tonic, E1 to Eb2, up to its octave);
without one the tonic is the middle-register one, G3 to F#4. Five words stand for a range while typing, as `minor` does for a list, and only the note
and the numbers are stored: `narrow` (G3 0 11) is the list once, the tonic up to the seventh;
`middle` (G3 5 17) the fifth under the tonic to the fourth over its octave; `wide` (G3 12 24)
three octaves, the one under the tonic and the two over it; `low` (E1 0 12) and `high`
(G4 0 12) the tonic to its octave, in the bass and an octave over the middle. A range other than G3 5 17 is an exercise of its own in the
stats. One that sits under C3 is played in the bass voice, the drone an octave up. Since 2026-11-14: before, every session was
`middle`, which is still where a session with no range since starts. Every degree is equally
likely except degree 1, asked half as often, whichever of its notes in the range (before 2026-11-15 ♭5, with one note in the middle range, came half as often too); nothing is avoided but the exact
same question twice in a row. Esc stops;
everything before it is kept.

There are fewer flags since 2026-12-28. A setting that lost its flag is what it was last played at
(a drill's `FROZEN`): the system voice says the answers, a melody drawn by notes moves mostly by step
(spread 0.2) and has its height marked under the answer, a melody and a progression have two beats of
clicks before the answer, and `chords` sounds the root alone before each chord. `--seed`, `--midi` and
`--keep-wav` are gone, and so is the answer sung by a recorded singer (`--answer sung`, `--singer`).
Sessions played before keep their settings, and the stats and history read them as they were.

`cordelia focus` was a drill until 2026-12-28: degrees questions with the mix shifted toward the
degrees missed most (each in proportion to its miss rate over its latest 40 questions, or with
`--by thompson` to the chance it was the weakest, or half the questions on degrees chosen with `--on`).
Its sessions are stored under mode `focus`, the config saying how the mix was chosen, and are a drill of
their own in the stats (`stats --mode focus`, `history focus`), never pooled with `degrees` ones.

`--run 20` (any drill) plays rounds of `--minutes` back to back until about
that long; `--run 0` is one session. Each round is an ordinary session, set
up afresh (a new key). Each round's session box is written over the
last one in place (cursor moves, like the question panel), the round in its
title; the next round renders on the line under it, and after the last one
line gives the run's right count. Esc ends the run after its round.

### The `melody` mode

The same drone, with the key's cadence over it to set the key, a chord a beat and the
last held, in four voices led as a hymn's are, the top one a tune that steps down to the
tonic: I IV I V7 I under 3 4 3 2 1 when the list has 3 and no b3 (the second I over the
fifth in the bass), else the same in minor with its V7 when the list has a 7, else the
natural minor's own i VI VII i under b3 b3 2 1, no chord of which leaves that scale (since
2026-12-09; before, 1, the asked degrees and 8 played up the octave over the tonic and
fifth, which of a list of nine was a crawl by semitones). Then each question is one melody
of quarter notes, drawn at random within the recipe; with the default
three hearings:

```
beats 1-4     the melody
beats 5-6     a click a beat
beats 7-10    the melody again
beats 11-12   clicks
beats 13-16   the melody once more
beats 17-20   clicks, to think
beats 21-24   the answer, said a degree a beat   — "one two three one"
beats 25-28   the melody once more
beat  29      rest (two beats until 2026-11-14)
```

Sessions before 2026-11-08 had four clicks between hearings; the commit
stored with each session tells which.

At 55 BPM, the first session's tempo, a beat is 1.09 s (`--bpm` changes it; later sessions keep the last one's).

Type the degrees as you make them out, one key per note (1-7, or
h , . n e i l; shifted for the flat, since a key twice is a repeated note
here; a degree the list asks only flat, as the 3 of minor, or only natural, is that by either key, 3 for b3, and the box says so: since 2026-11-16). A degree is the same key in any octave: 1 answers an 8 (and the 8 key, or u, is another 1), and the
scorer folds the two before comparing (since 2026-11-08; before, 8 and u
were the tonic above). The space bar passes a note you did not make out
(since 2026-12-03): its place is kept, shown and stored as `-`, never right,
so `space space 5 1` answers the last two alone. A note past the last starts
the answer over, backspace (or ctrl+h) takes the last note back, ctrl+w,
ctrl+u or option+backspace clear the answer (since 2026-12-03; before,
backspace cleared it, and old sessions are still scored so), and what stands
when the answer starts is the answer, stored as `1 2 b3 1`, so a note can
be right on its own in the stats. The answer is the degrees said, a beat each ("one, flat three"), then the
melody played once more, a note a beat, so the degrees just said can be heard on their pitches;
`--answer visual` (since 2026-11-20, in degrees too) has no voice: the answer is written on the screen
while the melody, or the note, is played once more. Until 2026-12-28 a melody was sung back in solfege
on its own pitches by default (`--answer sung`: a recorded singer's samples, pitched to each note), and
the questions of those sessions say `sung` in their meta.

The recipe is given on the command line, as in the degrees mode: the
degrees a melody may use (any of the twelve, and the same shorthands),
`--range` for how far under and over the tonic, as in the degrees mode, `--length` for how
many notes, `--hearings` for
how many times a melody is played before the answer, and `--tunes` for melodies taken from songs (below). A drawn melody
moves to any other note, one d positions away weighing spread^(d-1) with the spread 0.2 (mostly steps, the odd third;
`--spread` until 2026-12-28), its first note uniform; two beats of clicks come before the answer (`--think` until then). A melody is drawn from every note of
the list within the range (at first `narrow`: the tonic, G3 to F#4, up to the seventh), its first note any degree equally. A
range that sits under C3 (`low`: the tonic, E1 to Eb2, up to its octave) is a bass line:
played with a fuller tone, the drone an octave up, and its answers spoken. Since 2026-11-14:
before, `--octaves` (1, 2 or 3) and `--register` (low, middle, high) put the list that many
times over up from a tonic, and `8` in the list put the tonic on top. An
answer is the degrees in any octave, and the melody is shown that way once
given (`1 7 5 6 1 6`), a mark under
each note as high as the note is above the melody's lowest (a level per scale step, 4 to
a row). The five together, the range only when it is not `narrow`, are the exercise the stats group
by, so `cordelia melody 1 2 b3 4 5` is a new exercise the first time it is
typed, and so is `--length 5` or `--hearings 2` on a list already played. The two numbered
levels of 2026-11-03 to 11-05 were rewritten into recipes (level 2 is the
default above; level 1 was three degrees with every move equally likely,
shown as "any move").

`--with b3 7` (since 2026-12-08) has every melody hold each of those degrees, in any
octave: one without is not dealt, whether drawn by spread (drawn again until it has
them) or taken from tunes. It is part of the exercise the stats group by; `--with none`
ends it.

`--tunes essen` (since 2026-12-08) deals phrases of songs instead of drawing notes, and
there is then no spread: every phrase of a song, whole, never a part of one. `--length`
is then two numbers, the fewest notes and the most (`--length 4 8`; one number is
phrases of just that many), so the melodies of a session are not all as long, and the
answer takes as many keys as the melody on has notes. Those phrases are dealt that stay
on the list and in the range, each as often as the songs have it, a note a beat as ever
(nothing of the song's rhythm), the same note twice running too, which the draw by
spread never deals, but not three times: a phrase that says a note three times running
or more is not dealt (since the evening of 2026-12-08; a fifth of Essen's of six to eight
notes till then, a seventh of the chorales' over `wide`, hardly one of the bass's), so
the counts of phrases here, made before, are high by about that. A phrase sits as far over the range's tonic as it did over its
song's (a tune that dips to the fifth under does so here), or in the nearest octave the
range has it in. The first sessions, the morning of 2026-12-08, dealt the first and the
last `--length` notes of every longer phrase as well; the stats call those "cut". The songs are the Essen Folksong Collection, 8468 of its
8473 read (one voice, one key, phrases marked by its encoders): mostly German, about a
quarter Chinese, 768 said to be minor, which there is whatever has a minor third.
`--tunes essen/europa`, or any folder of it, deals from those songs only; `--tunes none`
is the draw by spread again, and wants its one `--length` said. On the minor scale over
`wide`, four to eight notes: 1606 different phrases from Europe's songs (counted
2026-12-08). The corpus is
not in the repo: `git clone --depth 1 https://github.com/ccarh/essen-folksong-collection
data/corpora/essen`. `--tunes bach` (2026-12-08 too) is a second corpus, kept
apart: the 370 chorales Bach set, every voice's line a tune (the bass's and the inner
voices' in the one bag with the soprano's). A phrase is a line of the hymn, from one
fermata to the next, 2204 in each voice. A chorale leaves its key and comes back, so
a line is read over the tonic of the key it starts in: the key of its first strong beat,
as written chord by chord in the analyses of Dmitri Tymoczko and his colleagues (the
When in Rome collection, a file a chorale, made against these very files: each chord's
bar and beat, and the key wherever it changes; the beat before the bar that most lines
start with is often still in the key of the line before). 1165 of the 2204 lines stay
in that key. The rest change key on the way to their fermata, and are read as if they
did not: a line that goes from E to B is a tune in E that ends on its 5, by way of a #4.
Over one drone a tune has one tonic, and where a listener lets go of the old one is not
written anywhere: the analyst marks the chord both keys share, a note or two before
anything foreign is heard. A list without the foreign notes is not dealt such a line
whole, only the runs of it before them. A chorale whose analysis counts its bars
another way is left out: one where fewer than three in four of its plain I and V chords
fall on that bass note, 9 of the 370 (121, 179, 197, 253, 272, 280, 333, 344, 359); over
all 370, 97 % of those chords do (counted 2026-12-09). Until 2026-12-09 the tonic was
guessed, one a line, from how long each of the twelve notes was heard in it: the
analysts' tonic for about 8 lines in 10, mostly a fifth off or the relative for the
rest; those sessions (13, of 2026-12-08 and 09) are deprecated. A voice's line plays about where it was sung, within half an octave, when the
range holds it there (over `wide` the soprano's lines are high and the bass's low, though half of the
bass's whole lines go under it and play an octave up; `--range G3 24 24` holds nearly all), else
in the nearest octave it does. A bass line's session (`--range low`) is dealt the
bass's lines only. `--tunes bach-soprano` (since 2026-12-09; `-alto`, `-tenor`, `-bass` too) deals one voice's lines only, and is an exercise of its own in the stats: the soprano's are the hymn tunes, by step in 76 % of their moves and wider than a third in 5 %, where the inner voices step in 66 % and the bass leaps in 24 %; on the major scale over `wide`, six to eight notes, 1489 different melodies where all four voices have 6132 (counted 2026-12-09). `low` is the tonic up to its octave, and over half of the bass's whole lines
go under their tonic or run wider, so only runs of them are dealt there: `--range B1 7 19`, a fifth
under the tonic to a fifth over its octave, holds all but a few (recounted 2026-12-09). The bass leaps a fourth or fifth in a fifth of its moves and hardly says a note
twice; the inner voices move as the soprano does and say one twice more often. These
phrases are long beside a song's, so here, and in no corpus of songs, a melody is any
run of a phrase's notes that is `--length` long, the whole phrase one of them (since
2026-12-09): from the phrase's first note, most often a beat before the bar, or one
that starts on a strong beat (a bar's first beat, and of a bar of four the third), to
its last note or another on a strong beat. Fermatas are on a strong beat in 96 % of the
bars of four. Of four to eight notes: 24838 different melodies (counted 2026-12-09).
For some hours of 2026-12-09 a phrase also ended wherever the key changed, and one too
long was cut in two after its longest held note, as before that day; the one session so
dealt is deprecated. Neither is in the repo: `git clone --depth 1 https://github.com/craigsapp/bach-370-chorales
data/corpora/bach`, and for the analyses `git clone --depth 1 --filter=blob:none --sparse
https://github.com/MarkGotham/When-in-Rome data/corpora/when-in-rome && git -C
data/corpora/when-in-rome sparse-checkout set 'Corpus/Early_Choral/Bach,_Johann_Sebastian/Chorales'`
(CC BY-SA 4.0). Every corpus is a folder of its own under `data/corpora/`,
as it was fetched, and nothing read from it is kept anywhere else. A tunes session is its own exercise in the stats, the corpus where
the spread was; the runs `stats --full` counts as possible leave out a note twice
running, so against tunes that count is short.

### The `chords` mode

No drone: a chord is asked for its quality relative to its own root, and a
key under it would be something else to hear it against. The root changes
every question. With `--arpeggio before` and a spoken answer:

```
beats 1-2   the chord
beats 3-4   the chord again a note at a time from the lowest up, half a beat
            apart, each held (three beats for a four-note chord)
beats 5-6   two beats to answer in  — the answer window runs from the first
                                      chord to the voice, so a key pressed
                                      before or during the arpeggio counts
beat  7     the voice names it      — "minor seven", "half diminished"
beats 8-9   the chord
beat  10    rest
```

A click on each of the two beats to answer in and on no other, as in the
degrees and the numerals drills (from 2026-12-02 to 2026-12-07 a soft click on
every other beat too). `--answer visual` drops the
voice and its beat: the name shows on the screen as the chord comes again,
under the one typed. The session's list of qualities is the exercise, any
of `maj min sus4 aug 5 min7 maj7 m7b5 dom7 dim7`, or `triads`, `sevenths`,
`all`: Joe Luegers' "The 10 Best Chords" (Epic Ear Training). No diminished
triad: the diminished seventh stands in for it. How a chord sounds is four
flags, the same for every drill that asks chords (`cordelia/modes/harmony.py`).
All of how its notes are laid out is the one flag `--voicing` and the words
after it (since 2026-12-14; before, `--voicing close | open | any` and
`--inversions root | any`, which a session's settings are still kept as), in two parts:
how wide, and which note may be the lowest. What is not said is close, the root the lowest. There are
no other words (since 2026-12-28; `root` was `close` and `any` was `spread inverted`, and each is
answered with the words it is now).

```
--voicing WORD ...              close (the notes within an octave) | open | spread, then inverted where
                                wanted: --voicing open, --voicing spread inverted
                                open: the lowest note an octave under the rest
                                spread: each chord laid out one of
                                the ways a piano or a guitar might, drawn afresh: each note over the lowest in
                                the octave over it or the next (1 5 10), the lowest perhaps again on top (1 3 5 8,
                                1 5 8 10) and in a triad one note more (1 5 8 10 12, a barre chord): 13 ways for
                                a triad, 17 for a seventh chord, fewer where the top note would pass A5
                                inverted: each chord in one of its positions, the root no longer the bass
                                (the bare fifth stays on its root; inverted, a chord stays around its root)
                                any: spread inverted; root: close, in root position
                                (`changes` takes one word of its own three: root, any, smooth)
--bass no | yes                 yes: the root once more under the chord, in the bass register (E1 to Eb2, the
                                synth's bass voice: for headphones), whatever the voicing and the inversion,
                                as a band's bass is under its guitar; for a numeral with a figure (I6, V43),
                                the note the figure says, not the root
--arpeggio before | only | after | none
                                before: the chord, then its arpeggio, then the answer
                                only: the arpeggio and no chord; the chord once the answer is given
                                after: the chord; the arpeggio once the answer is given
                                none: the chord both times
--range middle | wide | C3 B4   the lowest and highest root: middle is F3 to E4, wide C3 to B4
```

`chords` alone has the root first, since a chord in a key has the key to be heard from (always, since 2026-12-28; `--root no | yes` before):

```
the root                        the chord's root alone for a beat before the chord, a place to hear the
                                chord from, and on under the chord and its arpeggio, in the sustained
                                voice, until the answer. The lowest root the chord has, so an inverted chord
                                stays inverted; the time to answer is counted from the chord. It comes
                                where the beat of rest would be, so a question is no longer for it
```

The list, and whatever of those changes what is heard before the answer
(open or spread, inverted, a bass note, the arpeggio first or alone, the root, a range other than
`middle`), make the exercise the stats group by: `--arpeggio after` and
`none` are one exercise. One hand answers, on the keys the degrees are
answered on and `o`: each quality has a digit and the key under it, laid
out as on a number pad, a family a column (the session's box shows the
ones asked, as `[7] maj7`, the digit alone):

```
7 l  maj7    8 u  min7    9 y  dom7
4 n  maj     5 e  min     6 i  sus4    0 o  aug
1 h  5       2 ,  m7b5    3 .  dim7
```

The answer is stored as the quality label (`maj`, `m7b5`, ...) whatever the
list, so the confusion matrix reads across them, and the keymap is stored
with each session, so the keys can change without touching the record.
Until 2026-12-02 the drill had six levels, each a list, a voicing and a
place for the arpeggio at once (1-3: triads, sevenths, all ten open, the
arpeggio before; 4-6 the same with it after), always spoken, always F3 to
E4 in root position, and a letter a quality (`M m s a 5`, `n j h d o`);
`chords.read` gives those sessions today's settings, and the stats name
them by those (`chords sevenths · arpeggio first`).

### The `numerals` mode

Chords in a key: not what a chord is but where it sits. The session opens
with the key's cadence (I IV V I, or i iv V i when the list is a minor
key's, over the tonic held low, then the tonic alone in three octaves), and plays it again before every fourth question (`--cadence 4`; 0:
at the start alone; not when half a round of questions or fewer are left, so
the session does not end on a cadence and a question or two). No drone at first: a drone is a note under every chord,
and iii over it is the tonic's major seventh in all but name. `--drone yes`
holds the tonic as under the degrees. Each way of keeping the key is another
exercise in the stats. Each question is one chord of the list,
sounded as the chords drill sounds one (the four flags above; here
`--arpeggio none` at first; `--hearings 2` has it twice, one after the other, and is another exercise in the stats), two beats to answer in (the chord fading, a click on each), the numeral said or
shown, the chord again, a beat of rest. No clicks: the drone fills the gaps.

The list is the exercise, any Roman numerals. A numeral is spelt against
the major scale whatever the key, as a degree is: the minor key's chords
are `i ii° bIII iv v bVI bVII`, and `bVI` is the same label borrowed into a
major key. Upper case is major and lower minor; after it `°` (typed `o`)
diminished, `+` augmented, `7` a seventh (`V7` dominant, `ii7` minor,
`Imaj7` major, `iiø7` or `iim7b5` half diminished, `vii°7` diminished).
`major`, `minor`, `major7` and `minor7` stand for those keys' seven; `minor`
is the natural minor, so its major V is asked for by name (`minor V`). A
chord is its root and its quality and has one label: a secondary dominant
can be typed as it is thought of (`V7/V`, `V/vi`) and is stored, shown and
counted as the chord it sounds as (`II7`, `III`), which alone and out of a
progression is all it is.

A figure after a numeral says which note of the chord is the lowest, as
figured bass does (since 2026-12-22): for a triad none is the root, `6` the
third and `64` the fifth (`I6`, `I64`, `vii°6`), and a seventh chord has it
where its 7 is, `65`, `43` and `42` for the third, the fifth and the seventh
(`V65`, `iiø42`, `Imaj43`; typed with a slash too, `V6/5`, as an analysis
writes it). So the two ways a chord's lowest note is chosen are two kinds of
list, not two drills. A numeral with no figure has its root in the bass and
`--voicing` lays out what is over it as it likes: with `--bass yes` and
`--voicing spread inverted`, a band's bass under a guitar or a piano that turns its chords
over as the hand falls, which says nothing about the harmony. A list with a
figure in it is the other, where the bass note is part of what the chord is
(I64 is no tonic): each chord's lowest note is where its numeral says, the
bass note with `--bass yes` and the chord over it as `--voicing` has it, the
chord itself turned so with `--bass no`. `close` is the
word for the notes over the bass within an octave, in `progressions` and
`changes` too.

`big18` is Seth Monahan's list (lesson 16 of his classical harmony videos,
"Building Your Vocabulary"): the eighteen diatonic chords the classical style
is mostly made of, by his count, laid out by the degree in the bass:

    bass 1   I      ii42
    bass 2   ii     ii7    V43    vii°6
    bass 3   I6
    bass 4   ii6    ii65   IV     V42
    bass 5   I64    V      V7
    bass 6   IV6    vi
    bass 7   V6     V65

`big18 minor` (or `big18-minor`) is the minor key's, seventeen: `i i6 i64`,
`ii°6 iiø7 iiø65 iiø42` (no ii° on its root), `iv iv6`, `bVI`, and the same
`V V6 V7 V65 V43 V42 vii°6`, the 7 always raised. Of the chords of the Bach
chorales' analyses (`--from bach` below) the eighteen are 90 % of those in a
major key and the seventeen 78 % of those in a minor one (counted
2026-12-22; `V43` and `ii42` are the rare ones there, 63 and 39 times in
13 000).

The answer is written: the numeral typed out as it is read, capitals and
all, since upper case is major and lower minor (since 2026-12-22). `o` is °,
`ø` (option+o) or `/o` is ø, a figure may have its slash (`V6/5`), and
backspace takes a letter back. A sign or a flat may be left out where one
chord of the list alone is spelt so but for it (`numerals.reader`): in
`big18` `vii6` is vii°6, and in `big18 minor` `ii65` is iiø65 and `VI` bVI,
as an analysis of a piece in a minor key writes it. What is typed when the
answer comes is the answer.

`--ask` says what of a chord is the answer (`chord` at first; `--ask-inversion no | yes`
until 2026-12-28, which still reads as `chord` and `inversion`). Each is another exercise in the stats:

```
--ask root | bass | chord | inversion
                                root: the number of the chord's root and nothing typed but it: 5 for V, V7 and
                                V65, 2 for ii and ii65 (6 for bVI where the list has no vi)
                                bass: the number of the chord's lowest note as it sounds (since 2026-12-29): 7 for
                                V65, 5 for I64, 1 for I; whatever puts it there, a figure, the voicing or --bass yes
                                chord: a chord is right as the chord it is, with any figure or none: I is right for
                                I64, and so are I6 and I64; V7 for V65. How often the numeral was right whole,
                                figure and all, is counted beside it (the stats' title, for a list with figures)
                                inversion: a chord is right only figure and all: I64, V65. How often the chord alone
                                was right is counted beside it
```

Each is another exercise in the stats, and `yes` is shown, not said
(`--answer visual`). Whether or not the figure is asked, the answer shows
the chord with it. Every chord of the list is asked as often as another, the
tonic's too.

Until 2026-12-22 the answer was the root's degree, on the degrees' keys
(`1`-`7` or `h , . n e i l`), the key once more for the next chord the list
had on that degree (`4` IV, `44` iv, `444` IV7) or the home-row key shifted
for the second; those sessions' keymaps say so, and their answers are read
with them still.

### The `progressions` mode

To `numerals` what `melody` is to `degrees`: `--length` chords of the list
in a row (4 at first), each two beats, after the tonic again in two octaves
(the lower then the upper, half a beat each, and a beat of rest; since 2026-12-05, before every progression but
the first and one the cadence comes before), heard `--hearings` times (2) with two
clicks between, two beats of clicks (`--think` until 2026-12-28), then the progression once
more as its numerals show under the ones typed (`--answer spoken`: each
said over its chord), and a beat of rest. The numerals are written out as in
`numerals`, a space between them and `-` for a chord passed; a chord past
the last starts over, backspace takes a letter back, into the chord before
when this one is empty, and ctrl+w, ctrl+u or option+backspace clear, and
what stands when the
progression comes again is the answer, right only whole (until 2026-12-22 a
key a chord, on the degrees' keys, the space bar to pass one). A progression is drawn a chord at a
time, any other chord of the list next and each as likely: nothing in it
knows how harmony moves.

`--from bach` deals progressions Bach wrote instead (since 2026-12-22;
`--from none`: the draw again). The list still says which chords may come
up; the chorales say in what order. A chorale's analysis (the When in Rome
collection, as for `--tunes bach`) is read as its chords in the order
written, a chord written twice running once and V then V7 two chords, as the
analyst has them; a run of them ends where the key changes, at a fermata,
and at a chord with no numeral here (an augmented sixth, a Neapolitan: 128
of the 21 696 written, counted 2026-12-22). Every `--length` chords in a row
of a run that are all on the list is a progression, dealt as often as the
chorales have it, and in the session's key: of `big18`, 4 799 of four
chords, 1 536 of them different, `ii65 V V7 I` the commonest (136 times);
of `big18 minor`, 1 945. An analysis in a minor key spells against the minor
scale and is read into the labels here (its `VI` is `bVI`), and a list of a
minor key's chords is dealt what is in a minor key. A list with no figures
is dealt only chords on their roots: of `major`, 94 of four chords.

With two numbers (`--length 3 6`, since 2026-12-29) a progression is a whole
stretch of a run and not a cut of one: the chords from the run's start, or
from a chord off the list, to the run's end or the next chord off the list,
where there are as many as the first number and no more than the second. So
the progressions of a session are not all as long, each starts where the
chorale's line or the list lets it and ends at a cadence or where the list
does: of `big18`, 1 291 of three to six chords, 759 of them different (counted
2026-12-29).

`--ask` is as in `numerals`: with `root` each chord is the number of its root,
a key a chord with no space between (`251`), with `bass` the number of its lowest note (`451` for `ii65 V I`;
the bass notes show over the numerals when the answer comes), with `chord` right as the chord it is, with `inversion` only figure and all.

`--voicing` is the chords' words here (`close`, `spread inverted`), every chord then drawn by itself, or as in
`changes` below `smooth` by itself (since 2026-12-28; from 2026-12-22 one word of `root`, `any` and `smooth`). With
`smooth` the chords lead into one another and, with `--bass yes`, each bass
note goes the nearest way from the one before, within two octaves from E1,
the first near their middle: the bass notes are heard as a line, which
chords each drawn in an octave of its own are not. A chord whose figure
says its lowest note has one position, so with `--bass no` it is the nearer
octave of it and no more.

### The `changes` mode

A whole progression songs have a question, some of its chords to type
(since 2026-12-29; what it was before is under this). The progressions are
the fifty of Joseph Luegers' "50 Chord Progressions" less its three blues,
47, by his numbers (`changes.LOOPS`): `cordelia changes 1 10` asks his
first ten, `cordelia changes 11` that one, dealt like a deck: each once
before any comes again. Each is played as
his page writes it out, the right hand's chords and a bass note under each
(the root where the page has one staff), read off the staves and moved to
the session's key. `--bass band` (the default) has the bass line where a bass
plays it, moved whole octaves so that its lowest note is the lowest from E1
up, in the bass voice; `--bass piano` in the page's octave, struck as the
chords are, a piano's two hands; `--bass either` one or the other, a coin's
toss a question (before 2026-12-30 the page's octave in the bass voice). It is played two beats a chord in bars of four as below. The screen
shows the progression with `--gaps` of its chords left out, whichever of
them drawn afresh each question, a block where the next letter typed goes, and the answer is those chords in order, a
space between; `--gaps all` (or as many as the longest has) has every chord
typed. When the answer comes the whole of it shows, with its numerals, its
number and its name.

A chord is typed the Nashville way: the number of its root against the
major scale, then what kind of chord it is, nothing for a major one:

```
4 major       57 seventh             1+ augmented    1p power chord (root and fifth)
6m minor      1M7 major seventh      16 sixth        b7, #4m7: a root off the major scale
              2m7 minor seventh      1m6, 1mM7
              2m7b5 half-diminished
```

A numeral is read too (`vi` is `6m`, `V7` `57`), and so are `-` for `m` and
`maj7` for `M7`. A numeral's inversion (`iii64`, `I6`, `V65`, written as the
other drills write it) is read and dropped, no answer having one, so the
sixth chord's numeral is `Iadd6` (`I6` until 2026-12-30). The Japanese Pop
progression (19) has all its sevenths in half its questions
(`4M7 57 3m7 6m7`), none in the others. A question is right when every chord typed is; the stats
count the chords one by one beside that, and each progression by itself.
The first chord of the perfect cadence (1) has its seventh in half the
questions, the page having it optional, and is `57` then and `5` without;
the minor perfect cadence's (4) too, since 2026-12-30, though the page writes V7.
Nothing is said (`--answer` is gone here) and nothing of how the chords are
laid out is a flag. No cadence says the key (one did for the drill's first
hours, 2026-12-29, the major key's before a progression in a minor key): the
tonic in two octaves before each progression does, which is neither major
nor minor.

Until 2026-12-29 the drill was this: a whole progression a question, and which of a short list it is. At first
the ten of `changes.TEN` (`all`): `I-V-I`, `I-IV-I`, `i-V-i`, `i-iv-i`,
`I-V-vi-IV`, `I-V-ii-IV`, `I-iii-vi-V`, `I-ii7-V7-Imaj7`,
`IVmaj7-V7-iii7-vi7`, `i-bVII-bVI-V7`. The list is the exercise, ten at
most, and any progression can be on it, written as its numerals with a dash
between. Its chords are voiced by the chords' flags, two beats each, and it
is played in time, in bars of four beats with a soft click on every beat
from the first cadence to the last answer, a bar's first a little louder
(since 2026-12-14, some hours after the drill began; before, as a
progression of `progressions`, two clicks between the hearings and none
under the chords). The cadence (the major one unless every tonic chord of
the list is minor) is two bars; then for each question a bar that leads in
(two beats of rest, the tonic in two octaves on the third; a bar of rest
where the cadence comes again), the progression `--hearings` times (1 at
first) with nothing between, round as a song has it, two beats of louder clicks
(a bar until 2026-12-30) to answer in (no flag for it: the hearings one after the other are the time
to think; `--think` for the drill's first day), and twice
more as its name shows, the tonic for the next question in the two beats left of that bar
(once more, then rest to the bar line and a bar that led in, until 2026-12-30). One key answers: each of the ten has its digit (or
the key under it, as in chords), laid out as on a number pad, the minor
key's on the bottom row, each two-chord one under its major twin, the major
key's plain ones and then the sevenths in the middle, the loops of four
triads on top:

    7 I-V-vi-IV   8 I-V-ii-IV   9 I-iii-vi-V
    4 I-V-I       5 I-IV-I      6 I-ii7-V7-Imaj7   0 IVmaj7-V7-iii7-vi7
    1 i-V-i       2 i-iv-i      3 i-bVII-bVI-V7

A progression of your own takes the lowest digit left; the box lists them
as they lie, in its middle, each with its name under it (authentic,
plagal, minor authentic, minor plagal, axis, jazz, royal road, andalusian;
`I-V-ii-IV` is `alt axis`, the drill's own word, and `I-iii-vi-V` `mediant
turnaround`, one site's; one of your own has none) (for the drill's first hour, 2026-12-14, `1` to `9` and `0` in
the order of the list above; a session's keymap says which it had).

So that the number of chords says nothing, every progression is heard as
long as the longest of the list: a shorter one says one of its chords twice
running, whichever of them drawn afresh each question (`I-V-I` is `I I V I`,
`I V V I` or `I V I I`), and the chord said twice is drawn as any chord is,
so with `--voicing spread inverted` or a range of two octaves it is
seldom the same notes twice. That a chord stays can still be heard, as it
would in a song: a progression of two chords is one however it is laid out.

How the chords are laid out is `--voicing` with the chords' words (`close`: every chord close and in root
position; `spread inverted`: every chord drawn by itself, in any position and any spread), or `smooth` by itself
(since 2026-12-28; before, one word of `root`, `any` and `smooth`). `smooth`:
the chords lead into one another, a progression's first a close chord in any
position and each one after it one of the two close chords nearest the chord
before, each as likely (`progressions.NEAREST`; for its first hours the nearest
alone, and a progression came out much the same each time), of every octave
of its root and every position: a hand that moves little turns its chords
over. With `--bass yes` it is a left hand on the roots under such a right
hand. Each word is another exercise in the stats.

The answer shows it as it was heard (`I-IV-IV-I`), and the numerals heard
are in the question's record (`meta.numerals`).

### What is recorded

`data/cordelia.db` in the checkout (gitignored; `CORDELIA_DATA_DIR`
overrides it), plus `data/sessions/<id>.score.json` and `<id>.key.jsonl`
per session. Once a week, as a session starts, a copy of
the database is left beside it (`data/cordelia.db.bak-<date>`, since 2026-12-07); none is
ever deleted.

| table        | one row per | notes |
|--------------|-------------|-------|
| `sessions`   | session     | mode, config as JSON (key, the degrees asked or the level, bpm, voice, focus, run and round, the keymap, seed, the commit the code was at, null if the tree was dirty), tags, outcome (`completed` / `stopped` / `aborted`), ms into the audio when it ended |
| `items`      | question    | truth as a keymap label, onset ms, window-end ms (when the answer starts sounding), meta JSON (degree label, MIDI note; before 2026-11-14 the octave and register too) |
| `keystrokes` | key press   | ms since playback was started, key name (`4`, `space`, `other`...) |
| `answers`    | question    | derived: answer, correct (NULL when nothing was pressed), latency from onset to the press that counted, presses in the window, late presses after it. A written answer (numerals and progressions, since 2026-12-22) is what it is right or wrong by, ` \| `, the numerals as written (`V7 I \| V65 I6`: the chords, or with `--ask-inversion yes` the numerals whole, twice) |

A session can be deprecated: `cordelia deprecate 18-128 --mode melody --because "..."`
writes the reason in `sessions.deprecated`, and `stats`, `stats --full` and the
focus drill's choice of degrees no longer read it (they all load through
`stats.load`); `journal` and `history` still do, the time was practised.
Nothing is deleted, `--undo` brings the sessions back, and `cordelia deprecate`
alone lists what is left out and why.

The scorer is a pure function of items and presses (`cordelia/scorer.py`),
and `rescore` reruns it over every session, so the rule can change later
without losing anything. Timing: every time is counted from the moment the first sample is
heard. The player starts the audio a second after it is launched and
says when that is, the output's own delay added (0.16 s on AirPods, as the
device reports it), so the screen and the presses line up with the sound on
Bluetooth headphones too (since 2026-11-25; since 2026-12-07 the file is played by an
`AVAudioPlayer`, as `afplay` plays one, where an `AVAudioEngine` did: on a USB output of six
channels the engine sounded heavier in the bass than the same file through `afplay`). Before, and still when the
player cannot be compiled, the clock started when `afplay` was spawned: tens
of ms early on the speakers, over half a second on AirPods, where the answer
went up as the note sounded.

### Stats

`stats` reports the exercise of the last session played: the right% of the
last 100 questions (`stats.MOVING`), or of a tenth of the record once that
is more, as it stood along its
questions in the order they were asked, from where there are that many (a quarter of
the way in at the latest, where a point is fewer), the trend with its
standard error (for a list with figures, how often the numeral was right whole beside it, or the chord alone when the figure is asked, in the title), and for degrees, chords, numerals and changes the confusion matrix and the
confusion matrix of the latest 500 questions and the recall and precision
of each answer over time. The
moving average is 180 columns wide where the terminal is, a bar a column
(a record too short for that, a bar of two columns a question); `--bars N`
draws N at most in the same width, fatter. Its axis runs from 0 to 100, 20 rows of 5 % (10 of 10 % for a mode with a
matrix, which leaves the height to the boxes under it). Of 100
answers three in four right the share is sure to 4 points or so either way,
which would hide a trend of a point an hour: so the window grows with the
record, and what is left moving is the drill getting better or worse. The matrix
has a column for each label asked and one for no answer, where an answer
outside the labels asked (a slip of the hand) is counted too; each cell is
a block of braille dots scattered as densely as the share of that answer
(any answer at all lights a dot, so an empty cell means never), twice as
tall where the terminal has the height. In the width
left beside it (under it, a line a label, in a narrow terminal) recall and
precision are drawn over the questions of the exercise from
where every label has been asked 10 times (a quarter of the way in at
the latest), so the rows start together,
oldest left, a row a label, each four lines of bars tall where the
terminal has the height (30 steps from 0 to 100), three,
two or one where not. A point is a moving average counted in the
label's own turns: recall, the share right of the last 30 times it was
asked by then; precision, the share right of the last 30 times it was
answered (`stats.WINDOW`; blank until there are 10), or the last tenth of
a label's share of the record once that is more than 30, as the headings say. A window of questions
would hold few of a label that comes up seldom, and its points would be
less sure than the others'. The bars run from 0 to 100 and stop a quarter line short of the row
above so no two rows touch. Melody and progressions have no such
boxes: an answer there is not one label. Focus sessions are stored under mode
`focus` (degrees questions, a focus in the config; sessions 240-244 were
moved there from `degrees` on 2026-11-12), and the stats keep them apart as a
drill of their own (`focus minor` beside `degrees minor`; `--mode focus`),
since a mix that chases what goes wrong reads differently; an auto focus
still reads the list's questions from both. The trend is in percentage points per hour
practised: the earlier sessions' minutes, then how far into its own session
the question came. In `stats --full` a run of two or three notes is that many
notes in a row of a melody, as their degrees and the leaps between them in
semitones, whatever the key and the octave, with no leap over an octave
(`full.LEAP`): 5 up to 1 and 5 down to 1 are two runs, and notes with a
wider leap between them are no run. A cloud's title counts, for the minor
and the major sessions, the runs heard out of those the scale can make in
the ranges played (1372 of three notes in the three octaves of `wide`).
`--mode`, `--degrees`, `--key` and `--tag` pick a different last session,
so that harder settings don't read as regression. An exercise is its mode
and its content (the degree list, the melody recipe, the chords list and how they sound), and
no table mixes two. `journal` is the practice wall: a column per week, a
cell per weekday, a dot in it for every 2 minutes practised that day across
every mode (full at 128).

### Adding a mode

`cordelia/modes/degrees.py` is the whole of the mode: how questions are
drawn, how one question is laid on the timeline (`Builder.phrase`), the
keymap (key name → label), `configure` (flags → config, with `keys`: how
many presses make an answer), `bank` (the voice it answers with), `hint`
and `status` (the two lines the terminal shows), `describe`, `exercise`
(what the stats group sessions by) and `LABELS` (the order of its confusion
matrix; leave it out for a mode without one); `cordelia/modes/melody.py`
is the second one, and `cordelia/modes/chords.py` the third, the first
without a drone; `numerals.py` and `progressions.py` are chords in a key,
one and several, and `changes.py` whole progressions by name. Two files are no mode but what modes share:
`modes/tonal.py`, the key a drill is in (note names, the `--key` list, where
the tonic sits, the keys under the hand), and `modes/harmony.py`, how a
chord sounds (the qualities, voicings, inversions, the arpeggio, the roots'
range, and `Player`, which writes a chord question into a score), so a
drill that asks chords says only what it asks and what the right answer is.
A mode whose settings changed shape has a `read`, which gives an old
session's config as one of today's. Everything else — rendering,
collecting, scoring, storage — is shared. The synth is a package with one
file per voice (`tone`, `chord`, `click`, `drone`) and the mixer in
`synth/mix.py`; a `Note` names its voice, and a new timbre is a new file
plus a line in `VOICES`. A score is instrument-agnostic: `Score.to_midi` (`--midi` until 2026-12-28) writes it as a
Standard MIDI File (notes per instrument, the drone as one long note, the
spoken labels as lyric events) for any soundfont; a voice bank is just a
directory of `<label>.wav` under `data/voices/<name>/`, so a sung or
sampled voice can replace the spoken one.


### To do

**A melody generator that moves as tunes do** (noted 2026-11-20; `--tunes`, 2026-12-08,
deals the tunes themselves, so this may never be needed). A new
generator of its own, to choose beside today's, not a setting of it. Today's
draws each next note by its spread alone: any other note, each scale note
further away `spread` times as likely. What tunes do that no spread gives:

- the same note again, about a fifth of a tune's moves (never dealt today);
- fourths, fifths and octaves more often than a steady falloff, sixths and
  sevenths less;
- after a leap, a step back the other way (today's draw has no memory of the
  move before).

Of a tune's moves that change note, about 60-70 % are steps, 15-20 % thirds,
10 % fourths and fifths, a few % wider; by the steps alone that is a spread
of 0.3 to 0.4. Those shares are from memory of folk-song and classical
counts, not checked: measure them on a corpus first. The runs counted in
`stats --full` leave out a note twice in a row (`full.possible`) and would
have to let it in; sessions of the two generators should not be pooled.


**Progressions that move as harmony does, and tunes and progressions from songs**
(noted 2026-12-02). `progressions` draws any chord after any other. Next: a draw
that follows how chords follow one another, and after it questions taken from
real songs, for `melody` too, stored as degrees or numerals with no key so any
of them plays in any key. For `melody` there is `--tunes essen` since 2026-12-08, folk
songs whose key is written in each file, and `--tunes bach`. Next for it: the
rock corpus of de Clercq and Temperley, 200 songs already written as degrees. For the
three minor scales together neither has much: a b3 with a 6 or a 7 in 472 of Europe's
phrases, and of the chorales' 482 of four to eight notes, parts counted (the hymn tunes
in the soprano are older than Bach; the lower voices are his own), counted 2026-12-08. For `progressions` there is `--from bach` since 2026-12-22, the chorales' chords as their analysts wrote them, played as chords built from the numerals, two beats each: not Bach's own four voices, their rhythm or their passing notes. `changes` (2026-12-14) asks ten progressions songs have, by name. Next for the classical side: the rest of When in Rome (the analyses of sonatas and songs are in the same collection, not fetched), where `V43` and `ii42` are at home; for the pop side, the rock corpus above.

### Samples, data, lineage

`solfege_samples/` (not in the repo) held the note folders of
https://github.com/wcgbg/solfege-samples, one sung
syllable per semitone, for the sung answers there were until 2026-12-28; nothing reads it now. `data/` (not in the repo either) is the
record: whatever syncs the checkout syncs it.

Grew out of https://github.com/juan-lievano/ambient-ear-training, where
the passive drone, chord and blues scripts still live; moved out on
2026-11-03 because a drill that asks and records is not ambient.
