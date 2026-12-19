# DRIFTER · Music Scope

[简体中文](README.zh-CN.md) · [Releases](https://github.com/Drifter07/drifter-music-scope/releases) · [Contributing](CONTRIBUTING.md)

**Two skills for listening closely to a performance.** Follow a phrase in an uninterrupted film, then replay two versions of it in a private interactive report. Each skill works on its own. Both use the original recording as the time reference.

| Skill | What you get | Standalone download |
| --- | --- | --- |
| [Vocal Scope](skills/vocal-scope/SKILL.md) | Bilingual annotated films, pitch and spectral tracks, MIDI, optional series artwork and captions | [v1.3.0 ZIP](https://github.com/Drifter07/drifter-music-scope/releases/download/vocal-scope-v1.3.0/vocal-scope-v1.3.0.zip) |
| [Song Performance Report](skills/song-performance-report/SKILL.md) | Offline HTML, linked A/B listening, optional five-axis measurements, personal listening notes and a printable view | [v2.0.0 ZIP](https://github.com/Drifter07/drifter-music-scope/releases/download/song-performance-report-v2.0.0/song-performance-report-v2.0.0.zip) |

## One clock for the performance

The same E4 appears twice. Can you hear when the second ending starts moving? Compare the trace with the recording as the playhead passes the note. The English and Chinese editions share timing and have separate commentary.

**Vocal Scope 1.3.0** puts both endings on the same pitch and time scales. One lasts 0.6 seconds longer. [Listen to the seven-second film](https://driftersound.com/work/music-scope/#example-endings) and see when the two paths diverge.

For a live take, [choose a complete passage](skills/vocal-scope/references/highlights.md) and check the lead against the mix and an optional vocal stem. Leave uncertain spans blank. Time a held vowel, change register and resonance cues independently of the copy and reframe at each cut. Check decoded frames before delivery and verify unchanged audio packets after picture-only revisions.

![Synthetic Vocal Scope exercise with pitch, MIDI, level, spectrum and listening cues](docs/images/film.png)

## A question you can test by ear

Why does one A3 sound brighter? In this demo, the third harmonic changes before the pitch starts to move. Hear the two beginnings together, check their context, then try a different ending. The report separates measurements, visible gestures and musical interpretation.

![Offline portrait of two synthesized phrases with the playback clock and pitch orbit](docs/images/portrait.png)

Both examples are generated locally from simple harmonic signals. No artist recordings, private session logs or personal voice data are included.

## Install one or both

Download a skill ZIP above and extract it. Place the inner folder containing `SKILL.md` under `~/.codex/skills/` or your agent's skills directory. Keep an existing customized copy separate. Restart the agent to discover the new skill. You can also use the scripts directly.

For local development use Python 3.10+, FFmpeg and ffprobe on PATH with libx264 and AAC. The commands below use a POSIX shell. Install only the requirements for the skill you need. A CJK font such as Noto Sans CJK is recommended for Chinese film output. The optional cover typesetter needs macOS, Swift and AppKit.

```sh
git clone https://github.com/Drifter07/drifter-music-scope.git
cd drifter-music-scope
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r skills/vocal-scope/requirements.txt -r skills/song-performance-report/requirements.txt
```

Set `VOCAL_SCOPE_PYTHON` to the absolute path of your virtual environment's Python executable if your agent uses a separate shell.

## Try the examples

Run these commands once from the repository root. Use a new output directory for each attempt.

```sh
python skills/song-performance-report/scripts/demo.py examples-out/listening
# Open examples-out/listening/report.html in a browser.

S="$PWD/skills/vocal-scope"
mkdir -p examples-out/film
cd examples-out/film
sh "$S/scripts/run.sh" demo demo.mp4
sh "$S/scripts/run.sh" measure demo.mp4 --start 0 --end 7 --low 180 --high 400 --out analysis
sh "$S/scripts/run.sh" review analysis/frames.csv "$S/assets/phrase.json" --out reviewed
sh "$S/scripts/run.sh" compare reviewed/track.csv 1.85 5.05 0.5 --source demo.mp4
sh "$S/scripts/run.sh" render demo.mp4 reviewed/track.csv "$S/assets/phrase.json" film.mp4 --lang en --shape wide
sh "$S/scripts/run.sh" verify demo.mp4 film.mp4 --start 0 --duration 7 --size 1920x1080
sh "$S/scripts/run.sh" proof demo.mp4 reviewed/track.csv "$S/assets/phrase.json" film.mp4 --lang en --shape wide
```

## Use your own take

> $vocal-scope Listen to this performance. Find a repeated phrase that changes its role. Show me where it happens in one continuous film, in Chinese and English.

> $song-performance-report Compare the two choruses of my recording. Show which choices change the feeling of the line, include playable evidence, and suggest one experiment. Keep it local.

The tools extract candidates. A listener or agent reviews the source, chooses meaningful comparisons and writes the musical interpretation. For a real recording, replace all example timing, claims and labels. The report starts with a local scan. Review the draft before building.

```sh
# From the repository root, with SRC pointing to your own audio or video file
R="$PWD/skills/song-performance-report"
sh "$R/scripts/run.sh" scan "$SRC" work --kind mix --role self
cp work/draft.json work/review.json
# Edit work/review.json using the report workflow below.
sh "$R/scripts/run.sh" build work work/review.json output/portrait.html
```

- [Film production and cue sheet](skills/vocal-scope/references/studio.md) · [Long performances](skills/vocal-scope/references/long-form.md) · [Series packaging](skills/vocal-scope/references/series.md)
- [Recording and review workflow](skills/song-performance-report/references/run.md) · [Deep report fields and print](skills/song-performance-report/references/portrait.md) · [Research and limits](skills/song-performance-report/references/research.md)

The report UI is in Chinese. Use `--layout compact` for a shorter listening sheet. The deep layout adapts to the evidence available. Unreviewed pitch candidates stay out of the singer's contour. The five-axis comparison displays measured units and ranges, without grading the singer. A mixed recording alone cannot establish vocal anatomy, resonator percentages or someone's internal emotions.

## Privacy and license

The bundled scripts process local files. An agent or model you choose may have its own data handling. The generated HTML **contains playable media**. Keep recordings, voice traces, exported reports and listening notes private unless you have permission to share them.

[MIT](LICENSE) covers the original code and documentation. The two bundled font files retain their own SIL Open Font Licenses for [Cormorant Garamond](skills/vocal-scope/assets/OFL-CormorantGaramond.txt) and [IBM Plex Mono](skills/vocal-scope/assets/OFL-IBMPlexMono.txt). Supply media you have permission to use.
