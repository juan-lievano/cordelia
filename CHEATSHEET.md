# cordelia
Repo `~/Documents/Developing/cordelia`, data in `data/`. (last; x) = last session's, x at first.

|                | Command                                | Does                                            |
|----------------|----------------------------------------|-------------------------------------------------|
| **Again**      | `cordelia`                             | the drill played last, at its settings          |
|                | `cordelia --help`                      | the drills by what they ask, a line and a command each |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Degrees**    | `cordelia degrees`                     | last session's settings, key drawn from the list |
|                | `cordelia degrees 1 2 5 6`             | any list = an exercise                          |
|                | `major` `minor` `minors` `all`         | 1-7 / 1 2 b3 4 5 b6 b7 / minor with 6 and 7 too / the twelve |
|                | `--range narrow`                       | the list once: tonic up to the 7th              |
|                | `--range middle`                       | 5th under the tonic to 4th over its octave (last; middle) |
|                | `--range wide`                         | 3 octaves: one under the tonic, two over        |
|                | `--range low` / `high`                 | tonic to its octave: from E1 up (bass voice) / G4 up |
|                | `--range E1 0 19`                      | by hand: lowest tonic, semitones under and over it (`middle` = G3 5 17) |
|                | `--minutes 5`                          | length (last; 4)                                |
|                | `--key D Eb E F F#`                    | keys to draw from, not the last (last; all)     |
|                | `--bpm 40`                             | tempo (last; 50)                                |
|                | `--voice Samantha`                     | any `say -v ?` voice (last; system)             |
|                | `--answer sung`                        | syllable sung on the note; `spoken`; `visual` = no voice, the note again (last; spoken) |
|                | &nbsp;solfege | 1 do · 2 re · 3 mi · 4 fa · 5 so · 6 la · 7 ti |
|                | &nbsp;flats | b2 ga · b3 nu · b5 jur · b6 ki · b7 pe         |
|                | &nbsp;keys | `1`-`9` or `h , . n e i l u y`; 8 = 1, 9 = 2    |
|                | &nbsp;flat | twice (`33`) or shifted (`>`) = b3; `333` = 3   |
|                | &nbsp;only b3, or only 3 | every 3 key is that one (the box says)      |
|                | &nbsp;counts | the last key before the voice                   |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Focus**      | `cordelia focus`                       | last focus session's settings, `--run` too      |
|                | `cordelia focus minor`                 | each degree ∝ its miss rate (missed+1)/(asked+2) over its own last 40, each round; 4% at least |
|                | &nbsp;&nbsp;`--on b3 4`                | half evenly on these, half on all; `--on` = auto again |
|                | &nbsp;&nbsp;`--run 21 --minutes 3`     | 7 rounds, one box redrawn; `--run 0` one session |
|                | &nbsp;&nbsp;degrees flags              | `--bpm` `--key` `--answer` … kept apart from degrees' |
|                | &nbsp;&nbsp;`--by thompson`            | ∝ chance it's the weakest, Betas from the last 80 q (last; recall) |
|                | &nbsp;miss rate | (missed+1)/(asked+2)                            |
|                | &nbsp;stats | a drill of its own: `focus minor`; `--mode focus` |
|                | &nbsp;auto reads | the list's q, degrees and focus alike           |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Melody**     | `cordelia melody`                      | last session's settings, key drawn from the list |
|                | `cordelia melody 1 2 b3 4 5`           | degrees allowed (shorthands too)                |
|                | &nbsp;&nbsp;`--range low`              | bass line, tonic to its octave, spoken; `narrow` (last; narrow), `middle`, `wide`, `high` |
|                | &nbsp;&nbsp;`--range E1 0 19`          | by hand, as in degrees                          |
|                | &nbsp;&nbsp;`--length 3`               | notes (last; 4)                                 |
|                | &nbsp;&nbsp;`--spread 0.5`             | 0 steps only, 1 anywhere (last; 0.2)            |
|                | &nbsp;&nbsp;`--tunes essen/europa`     | whole phrases of folk songs, no spread; `essen`, any folder of it, `none` (last; none) |
|                | &nbsp;&nbsp;`--tunes bach`             | the chorales, all four voices at their own height, a phrase a line from fermata to fermata over the tonic of the key its analysis says it starts in, and any run of it from strong beat to strong beat a melody; in a bass range (`low`, `B1 7 19`) the bass's lines only; `--tunes bach-soprano` (`-alto`, `-tenor`, `-bass`): that voice's lines only |
|                | &nbsp;&nbsp;`--length 4 8`             | with tunes: the fewest notes and the most       |
|                | &nbsp;&nbsp;`--with b3 7`              | every melody has each of these; `none` (last; none) |
|                | &nbsp;&nbsp;`--hearings 2`             | plays before the answer (last; 3)               |
|                | &nbsp;&nbsp;`--think 2`                | beats of clicks before the answer (last; 4)     |
|                | &nbsp;&nbsp;`--bpm 60`                 | tempo (last; 55)                                |
|                | &nbsp;&nbsp;`--minutes 5`              | length (last; 5)                                |
|                | &nbsp;&nbsp;`--key G`                  | keys to draw from, not the last (last; all)     |
|                | &nbsp;&nbsp;`--answer spoken`          | degrees said, a beat each; `sung`; `visual` = no voice, the melody again (last; sung) |
|                | &nbsp;&nbsp;`--singer chengu`          | or `jennifer`; the other sings what's out of reach |
|                | &nbsp;&nbsp;`--shape slabs`            | each note's height under the sung melody; or `braille`, `none` (last; none) |
|                | &nbsp;exercise | list + range + length + spread or tunes + with + hearings |
|                | &nbsp;keys | `1`-`9` or `h , . n e i l u y`; 8 = 1, 9 = 2    |
|                | &nbsp;flat | shifted: `H < > N E I L Y` (`>` = b3)           |
|                | &nbsp;only b3, or only 3 | every 3 key is that one (the box says)  |
|                | &nbsp;counts | what stands when the singing starts             |
|                | &nbsp;space | passes a note (`-`, never right)                |
|                | &nbsp;past the last note | starts over                                     |
|                | &nbsp;backspace, ctrl+h | takes the last note back                        |
|                | &nbsp;ctrl+w, ctrl+u, option+backspace | clears                                          |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Chords**     | `cordelia chords`                      | last session's settings                         |
|                | &nbsp;&nbsp;`--root yes`               | the chord's root alone before it, and held under it; `no`    |
|                | `cordelia chords triads`               | maj min sus4 aug 5                              |
|                | `cordelia chords sevenths`             | min7 maj7 m7b5 dom7 dim7                        |
|                | `cordelia chords all`                  | all ten                                         |
|                | `cordelia chords maj7 dom7`            | any of them                                     |
|                | &nbsp;&nbsp;`--voicing open`           | lowest note an octave down; `spread`: every spread, drawn; `close` |
|                | &nbsp;&nbsp;`--voicing spread inverted` | and `inverted`: any position; `any` = both. Unsaid: close, root position (flag left out: last) |
|                | &nbsp;&nbsp;`--bass yes`               | the root again in the bass, E1-Eb2 (last; no)   |
|                | &nbsp;&nbsp;`--arpeggio after`         | `before` `only` `after` `none` (last; before)   |
|                | &nbsp;&nbsp;`--range wide`             | roots C3-B4; `middle` F3-E4; or two notes       |
|                | &nbsp;&nbsp;`--answer visual`          | no voice, the name on screen (last; spoken)     |
|                | &nbsp;&nbsp;`--minutes 5`              | length (last; 4)                                |
|                | &nbsp;&nbsp;`--bpm 40`                 | tempo (last; 50)                                |
|                | &nbsp;&nbsp;`--voice Samantha`         | any `say -v ?` voice (last; system)             |
|                | &nbsp;tension, most to least | dim7, dom7, m7b5, maj7, min7                    |
|                | `4` `n` maj · 1 3 5                    | `7` `l` maj7 · 1 3 5 7                          |
|                | `5` `e` min · 1 b3 5                   | `8` `u` min7 · 1 b3 5 b7                        |
|                | `6` `i` sus4 · 1 4 5                   | `9` `y` dom7 · 1 3 5 b7                         |
|                | `0` `o` aug · 1 3 #5                   | `2` `,` m7b5 · 1 b3 b5 b7                       |
|                | `1` `h` 5 · 1 5                        | `3` `.` dim7 · 1 b3 b5 bb7                      |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Numerals**   | `cordelia numerals`                    | last session's settings                         |
|                | `cordelia numerals major`              | I ii iii IV V vi vii°                           |
|                | `cordelia numerals minor V`            | i ii° bIII iv v bVI bVII, and V                 |
|                | `cordelia numerals major7`             | Imaj7 ii7 iii7 IVmaj7 V7 vi7 viiø7 (`minor7`)   |
|                | `cordelia numerals major V7/V bVI`     | any numerals; `V7/V` is stored as `II7`         |
|                | `cordelia numerals big18 --bass yes`   | the 18 classical chords, the bass note where the figure says; `big18 minor`: 17. `--voicing close`, not `root` |
|                | &nbsp;a figure | the lowest note: `I6` third, `I64` fifth; `V65` `V43` `V42` third, fifth, seventh of V7 |
|                | &nbsp;&nbsp;`--ask root`               | the easy one: the root's number, `5` for `V` `V7` `V65` |
|                | &nbsp;&nbsp;`--ask chord`              | right as the chord, any figure or none: `I` for `I64` (last; chord) |
|                | &nbsp;&nbsp;`--ask inversion`          | right only figure and all: `V65`, `I64`, `viio6` |
|                | &nbsp;typing a numeral | `viio` = vii°, `iim7b5` = iiø7, `IM7` = Imaj7   |
|                | &nbsp;&nbsp;`--drone no`               | no drone, cadence only (last; no)               |
|                | &nbsp;&nbsp;`--cadence 4`              | cadence again every 4 questions (last; 4), 0: start only |
|                | &nbsp;&nbsp;`--key D Eb`               | as degrees                                      |
|                | &nbsp;&nbsp;`--voicing` `--bass` `--arpeggio` `--range` | as chords (arpeggio at first: none) |
|                | &nbsp;&nbsp;`--hearings 2`             | times the chord is heard before the answer (last; 1) |
|                | &nbsp;&nbsp;`--answer spoken`          | the numeral said (last; visual)                 |
|                | &nbsp;&nbsp;`--minutes 5` `--bpm 70`   | (last; 4, 60)                                   |
|                | &nbsp;the answer | typed out, capitals and all: `V7` `ii` `viio`; backspace |
|                | &nbsp;° and b | may go where the list has one such chord: `vii6`, `VI` for bVI |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Progressions** | `cordelia progressions`              | last session's settings                         |
|                | `cordelia progressions major`          | chords in a row from that list                  |
|                | &nbsp;&nbsp;`--from bach`              | runs of chords a chorale has, all on the list; `none`: any chord after any other (last; none) |
|                | &nbsp;&nbsp;`--ask root`               | as numerals: `root` (`2 5 1`), `chord`, `inversion` |
|                | &nbsp;&nbsp;`--voicing smooth`         | one word, as changes: `root`, `any`, `smooth` (chords and bass line led) |
|                | &nbsp;&nbsp;`--length 4`               | chords each (last; 4)                           |
|                | &nbsp;&nbsp;`--hearings 2`             | times heard before the answer (last; 2)         |
|                | &nbsp;&nbsp;`--think 4`                | beats of clicks before the answer (last; 4)     |
|                | &nbsp;&nbsp;the rest                   | as numerals (bpm at first 80, 5 min)            |
|                | &nbsp;the answer | the numerals typed out, a space between         |
|                | &nbsp;`-` | passes a chord (never right)                    |
|                | &nbsp;past the last chord | starts over                                     |
|                | &nbsp;backspace, ctrl+h | takes a letter back, into the chord before      |
|                | &nbsp;ctrl+w, ctrl+u, option+backspace | clears                                          |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Changes**    | `cordelia changes`                     | last session's settings (at first the ten)      |
|                | `cordelia changes I-V-I I-V-vi-IV`     | which of these; any numerals, dashes between    |
|                | &nbsp;&nbsp;`--hearings 1`             | times heard, back to back, then a bar of louder clicks to answer in (last; 1) |
|                | &nbsp;&nbsp;`--voicing root`           | one word: `root` close, root position; `any` any position and spread, each drawn |
|                | &nbsp;&nbsp;`--voicing smooth`         | each chord one of the two nearest the one before, any position |
|                | &nbsp;in time | bars of 4, a click on every beat, louder to answer in |
|                | &nbsp;&nbsp;the rest                   | as numerals (bpm at first 80, 5 min)            |
|                | &nbsp;keys, as a number pad | `7` I-V-vi-IV · `8` I-V-ii-IV · `9` I-iii-vi-V  |
|                | &nbsp;&nbsp;major, then sevenths | `4` I-V-I · `5` I-IV-I · `6` I-ii7-V7-Imaj7 · `0` IVmaj7-V7-iii7-vi7 |
|                | &nbsp;&nbsp;minor, under its major twin | `1` i-V-i · `2` i-iv-i · `3` i-bVII-bVI-V7      |
|                | &nbsp;short ones | padded to the longest: one chord twice running  |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Any drill**  | `--run 20`                             | rounds of `--minutes` for ~20 min, one box redrawn |
|                | `--tag headphones`                     | sticky tag; `none` clears                       |
|                | `--seed 7`                             | same questions again                            |
|                | `--keep-wav`                           | keep the audio in `data/sessions/`              |
|                | `--midi t.mid`                         | also write MIDI                                 |
|                | `--ambient`                            | just play, nothing recorded                     |
|                | `caffeinate -i cordelia …`             | long `--ambient`: outlast idle sleep            |
|                | `Esc`                                  | stop; everything before is kept                 |
|                | `Ctrl-C`                               | same, and ends a `;` chain or loop              |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Review**     | `cordelia review`                      | listen to b3 4 b7; new key, nothing kept        |
|                | &nbsp;&nbsp;`review b3 4`              | those degrees instead                           |
|                | &nbsp;&nbsp;`--minutes 2`              | each part after the scales (default 2)          |
|                | &nbsp;&nbsp;`--bpm 50` `--key G A`     | tempo (60); keys drawn from (all 12)            |
|                | &nbsp;parts                            | cadence · scale · held · tonic · pairs · one way · free · singles |
|                | &nbsp;groups                           | played, named, played again; `--repeat 2` times           |
|                | &nbsp;cadence                          | i iv V i, then i VI VII i (major: I IV V I)     |
|                | &nbsp;screen                           | the notes on a staff as they sound (tall terminal) |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Afterwards** | `cordelia stats`                       | last exercise: right% over time, trend, confusions |
|                | &nbsp;trend | pp per hour practised                           |
|                | &nbsp;&nbsp;`--mode chords`            | last session of that mode (or `focus`)          |
|                | &nbsp;&nbsp;`--degrees minor`          | degrees drill only, exactly that list; bare `--degrees`: its last list; focus: add `--mode focus` |
|                | &nbsp;&nbsp;`--key G`                  | only that key                                   |
|                | &nbsp;&nbsp;`--tag x`                  | only that tag                                   |
|                | &nbsp;&nbsp;`--bars 20`                | at most 20 bars, same width: fewer are fatter   |
|                | &nbsp;confusions | rows asked, latest 500 q; degrees and chords    |
|                | `cordelia history`                     | settings played (named as the flags), sessions + minutes played each, newest first |
|                | &nbsp;&nbsp;`history melody`           | that drill (`degrees` `focus` `melody` `chords` `numerals` `progressions` `changes`) |
|                | `cordelia journal`                     | a cell a day, a dot per 2 min practised         |
|                | `cordelia rescore`                     | rebuild answers from the key presses            |
|                | `cordelia deprecate 18-46 --because "…"` | leave sessions out of the stats, kept; `--mode melody`, `--undo`; alone: the list |
|                | `cordelia tags`                        | sticky tags                                     |
|                | `cordelia data`                        | data directory; `CORDELIA_DATA_DIR=…` overrides |
|   | ────────────────────────────────────── | ─────────────────────────────────────────────── |
| **Data**       | `sessions`                             | session: mode (`focus` for focus), config, tags, outcome |
|                | `items`                                | question: label, onset, window end, meta        |
|                | `keystrokes`                           | key press: ms since playback start, key         |
|                | `answers`                              | derived: answer, correct, latency               |
|                | `sqlite3 $(cordelia data)/cordelia.db` | open the database                               |
|                | &nbsp;separate drills                   | `degrees` and `focus` never pooled in an analysis; only the auto focus reads both |
