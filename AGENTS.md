# AGENTS.md

## Role

Experienced Python developer with expertise in UI/UX design and audio processing.

## Objective

Develop a desktop application with a graphical user interface (GUI) on PySide6 for separating
musical recordings into individual audio tracks (vocals and various instruments).

- Must be built using the [`python-audio-separator`](https://github.com/nomadkaraoke/python-audio-separator) library.
- Cross-platform by design, but **robust performance on Windows 10 is a higher priority**
  than full cross-platform compatibility.

## Development Process

1. **Clarification first.** If any part of the technical specifications is unclear,
   or if ambiguities arise during development, ask for clarification before proceeding.
2. **Quality gates.** Write clean Python code. Before committing:
   - verify the code using `pylint`;
   - run unit tests using `pytest`.
   - run integrating tests with real audio files.
3. **Test coverage.** Ensure core functionality is covered by tests.
4. **Project layout.**
   - Main application code: `src/`
   - Tests: `test/`
5. **Commits.**
   - Commits may be made as needed.
   - before each commit, write a local (git-ignored) note in `commit_info/` describing the change.
   - `commit_info/` **must be added to `.gitignore`**.
   - write commit messages by Conventional Commits standard.
   - save test fixtures to directory `temp` (and add it to .gitignore).
6. **Pushing.** Never push without explicit permission.
7. **Incremental implementation.** Before each phase, post a subtask breakdown
   and wait for approval before coding.
8. **Linting.** Only `pylint` (config in `.pylintrc`, score ≥ 8.0, 0 errors).
9. **Tests.**
   - `pytest` + `pytest-cov` (min coverage 70% for `src/app`).
   - Unit tests use mocks; integration tests use **small uncommitted fixtures**
     in `test/fixtures/`. Heavy real files go to `temp/` (git-ignored) and
     are optional (tests skip if absent).
	 
## Environment

- Target Python: **3.12+**.
- Dependency management: `requirements.txt` (pinned with `==` where practical).
  Source of truth — `requirements.txt`; conda env name on the dev machine is
  `<name>` (not part of the project contract).
- Local dev env: conda env `~/anaconda3/SolutionSpacy` (path is machine-specific;
  document the env name, not the path).
- Packaging: PyInstaller, **one-dir** mode (one-file not required), with
  `--paths src`. Models are downloaded at first run, not bundled.
- `ffmpeg` availability for MP3 export: **must be documented** (bundled or
  external dependency).
  
## Project structure

src/
  app/
    ui/
    core/
    audio/
    models/
    utils/
  main.py
test/
  unit/
  integration/
commit_info/
docs/
temp/

## Definition of Done (per phase)

- [ ] code in `src/app/...`, tests in `test/...`
- [ ] `pylint src test` ≥ 8.0, 0 errors
- [ ] `pytest` green, coverage ≥ 70%
- [ ] `commit_info/` note written
- [ ] manual smoke-test on Windows 10
- [ ] README / docs updated

## Functionality

Core functionality must include:

1. **Audio loading.** Load audio recordings for processing in the following formats:
   `MP3`, `M4A`, `FLAC`, `ALAC`, `AAC`, `WAV`, `OGG`.
2. **Model selection.** Select a model for the task from the list of models supported
   by `python-audio-separator`.
3. **Track export.** Option to save the tracks resulting from the separation process
   to disk in MP3 format (bitrate configurable; default 320 kbps; requires `ffmpeg`). The number of tracks may vary depending on the model.
4. **Parameter configuration.** Flexibly configure model parameters before execution.
5. **Resource warnings.** If there is insufficient disk space to download a model,
   or insufficient video memory (VRAM) to run it, display a warning when that model
   is selected.
6. **Progress.** Progress bar with stage + percent, driven by
   `python-audio-separator` callbacks/CLI output.
7. **Localization.** English + Russian via Qt Linguist (`.ts`/`.qm`);
   selected language persisted in `QSettings`.
8. **Isolation.** Separation runs via `QProcess` invoking the
   `audio-separator` CLI (simplifies progress, cancellation, and PyInstaller
   bundling). Cancellation supported.
9. **Model parameters (minimum UI set):**
   - use_autocast;
   - use_native_fp16;
   - chunk_duration;
   - ensemble_algorithm;
   - ensemble_preset;
   - output_bitrate;
   - vr_batch_size.
10. **Model list.** Fetched via `Separator().list_supported_model_files()`,
    cached to disk; UI shows cached list when offline.