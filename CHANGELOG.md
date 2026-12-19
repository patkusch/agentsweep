# Changelog

All notable changes to this project are listed here, newest first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.3](https://github.com/patkusch/agentsweep/releases/tag/v0.1.3) - 2026-12-19

### Fixed
- If the home folder had square brackets in its name, nothing was found in it.
- `restore` said nothing about items that were no longer in the trash. It now names them and exits 1.
- If one file could not be moved, `clean` crashed half way and never said how to undo what it had moved. It now names that file, moves the rest and exits 1.
- One damaged record in the trash folder made `trash` and `empty-trash` crash. That clean-up is now named and left alone, and the rest still works.
- A mistyped `--tool` said "Nothing to clear", as if the tool had been checked. It now lists the tools it knows.
- `empty-trash --older-than -1 --yes` permanently deleted everything in the trash, however new. A number of days below 0 is now refused.

## [0.1.2](https://github.com/patkusch/agentsweep/releases/tag/v0.1.2) - 2026-12-14

### Fixed
- Two clean-ups in the same second used to write over each other's record, so the first could not be restored. Each now gets its own folder.
- A clean-up that stopped half way left no record of what it had already moved. Each item is now written down as it moves.
- A folder that cannot be opened is now left alone, because there is no way to tell whether it holds keys or memory files.
- Restoring no longer replaces a link in your home folder that points nowhere. It is reported as left alone, like any other file in the way.
- `agentsweep trash` went on listing items after they were restored, and `empty-trash` counted them as space freed. Only what is really still there is listed.
- The size shown after a clean-up now counts only what was moved, not items that were held back at the last moment.

## [0.1.1](https://github.com/patkusch/agentsweep/releases/tag/v0.1.1) - 2026-12-10

### Added
- `agentsweep --version` prints the version.
- Tests that check the rules keeping your memory files, keys and settings safe from being swept.

## [0.1.0] - 2026-09-29

First release. It shows what your AI agent tools have piled up on disk and clears it safely. Nothing is deleted: items go to a trash folder you can restore from.
