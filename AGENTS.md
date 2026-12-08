# PrngBoard maintenance

Use Nix via `./tool/dev COMMAND...`; the reviewed `nix-deps` flake and followed
Nixpkgs lock own the shared tools. Run `./tool/dev check-deps` before commits;
update pins only through a reviewed shared-owner change.

Keep generator algorithms, constants and measurement semantics intact unless
explicitly changing them. Use maximal applicable Odin vet/style checks and the
bounded checks in `doc/testing.md`; historical results are not fresh validation.

Public destination: `https://github.com/IgneousRed/PrngBoard.git`.
Private companion: `https://github.com/IgneousRed/prng-board-private.git`.
Only `main` is approved for upload. Push both repositories; no version bump,
tag or GitHub Release is required. Before publication run the shared
`check-publication --staged` and `--revision HEAD` through `./tool/dev`.

Private tested records and planning live in `.private/experiment/`, `todo/` and
`rework/`; the companion is never a build dependency. Preserve historical source,
parameters, tool versions, results and provenance together.

Narrow compatibility exceptions:
1. Existing capitalized generator module folders preserve established Odin
   import paths. Do not rename them as incidental maintenance.
2. `tool/dev` and `tool/environment-exec.py` are the exact reviewed first-party
   bootstrap pair authenticated by `nix-project-dev.lock.json`.
3. ARM Linux uses the same followed catalog and pinned portable LLVM 22 recipe;
   its maintenance wrappers use the shared scripts and identical command recipe
   until the shared flake exports that platform. Native Linux execution is TODO.
