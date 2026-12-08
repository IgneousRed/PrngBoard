# Dependency provenance and compatibility

Nix and the checked-in lock are the setup contract. The public shared owner is
[`nix-deps` v0.2.1](https://github.com/IgneousRed/nix-deps/tree/0d2b4c7d450a71fed63451317389c0278f60bd01),
exact revision `0d2b4c7d450a71fed63451317389c0278f60bd01` and source NAR
`sha256-fasZPqKfgNhnBXn+DjD2SHVIse2at3/GE5WIKLwR5VM=`. The root `nixpkgs`
input follows `nix-deps/nixpkgs`, revision
`9de57ddbd4f8f6001f08020a2db0187e2e499888`, NAR
`sha256-8omOVUM/+vAkYC4l6/ahB3tEN8S4+nAvGnVrnP8Dw+Q=`. No independent catalog,
sibling checkout or private file participates in evaluation or setup.

Apple Silicon Darwin and x86_64 Linux select the owner's `lib.pkgs` and
`lib.toolchain` directly. ARM Linux remains supported through the same followed
catalog and the owner's pinned portable `nix/toolchain.nix` LLVM 22 recipe;
its Python is the followed catalog's Python 3.15.2. This preserves the existing
platform until the owner's `lib` exports it. No local recipe copy or alternate
compiler/catalog is introduced. Native Linux runtime verification remains TODO.
See the owner's [native recipes][native-recipes] and
[dependency review and compatibility holds][shared-dependencies]. The former
`odin-lint` source input supplied native recipes only and is removed; no linter
package, runner or lint gate is introduced.

## Selected roles

| Role | Selection and compatibility |
| --- | --- |
| Odin | Published monthly release `dev-2026-11a`, exact source `9a6991685ddf663956d9836602eb421e141fc443`; not an unpinned development branch. |
| Darwin native compiler/linker | LLVM/Clang/LLD 23.1.6 through the existing verified macOS bottle provider. |
| Darwin SDK | SDK 14.4 headers/frameworks and SDK 27.0 C++ text stubs; **not** a full SDK 27 migration. |
| Python | 3.15.2; Darwin uses the shared native full-LTO recipe and Linux uses the followed catalog. Shared maintenance commands use that platform selection. |
| Compiler vendor bindings | Raylib 6.2 retains static/dynamic outputs and platform bindings; GLFW is 3.5.1. |
| Statistical setup tool | PractRand 0.96, RNG_test only, retaining the ARM chrono/x86-intrinsic compatibility patch. Historical comparison results remain historical. |
| Updated selected libraries | Zstd 1.6.0, Zlib 1.4, Expat 2.11.0, SQLite 3.54.1 and Readline 8.3p6, using the common recipes rather than project-specific overrides. |
| Preserved provider exceptions | OpenSSL 3.5.9 LTS, full-feature Cctools 1010.6 command contract and independent build/bootstrap compiler roles. Features/references are not stripped to force version convergence. |
| Linux | Existing Odin-compatible LLVM 22.1.8 role on aarch64/x86_64, with the followed catalog's Python and Raylib/library recipes. Native Linux execution remains TODO, not certified by Darwin tests. |

The shared maintenance commands `check-deps` and `check-publication` are selected
from the pinned owner packages on all three platforms, including ARM Linux.
No tool payload is copied into this project. Maintenance commands bring the owner's
binary-cached Git and its helper runtimes into the closure; those are distinct
from the selected native Python, as documented by the shared owner. Optional
Node/Rust/linter/fuzzer tools remain unselected.

`check-deps` reports GitHub flake-input availability, not every transitive
library's newest release or compatibility. `--offline` validates exact pins only;
the commit hook uses it for deterministic pin validation. Run the online
availability review separately before committing and report transient failures.
The shared checker accepts `GH_TOKEN` or `GITHUB_TOKEN` for authenticated GitHub
availability requests.
`check-publication --staged` / `--revision HEAD` inspect public index/commit blobs
under the current standard, not all historical ancestry. The companion receives
separate scoped path/content/exclusion verification rather than this public-only
checker. The retired local protocol/publication checker copies and their fixtures
are replaced by the shared owner's maintained implementation and tests.

The native Odin/LLVM/Python selections remain unchanged from the prior shared
release. Compare derivations and closure identities before realization; cache
and small environment/maintenance leaf requirements are host-dependent. Existing
working roots, recovery and scientific records are not cleanup targets.

## Source compatibility

Three deprecated `core:intrinsics` imports were changed to `base:intrinsics`;
that import migration did not alter helper procedure bodies or generator
implementations/constants. Later bounded prime/pipe fixes are covered by the
checks in `testing.md`. The inactive public selector uses compile-time
procedure-signature assertions, keeping every selector available without a default campaign or a
compiler-flag exception. Historical measurement tables and private experiment
records are not rewritten as fresh validation.

[native-recipes]: https://github.com/IgneousRed/nix-deps/blob/0d2b4c7d450a71fed63451317389c0278f60bd01/nix/llvm23/README.md
[shared-dependencies]: https://github.com/IgneousRed/nix-deps/blob/0d2b4c7d450a71fed63451317389c0278f60bd01/doc/dependencies.md

## Launcher maintenance

`tool/dev` and `tool/environment-exec.py` are the first-party bootstrap from
the `nix-project-dev` launcher in `nix-deps` v0.2.0; v0.2.1 leaves these bytes
unchanged, so no bootstrap sync is needed. The reviewed source revision
and executable SHA-256 hashes are recorded in [`nix-project-dev.lock.json`](../nix-project-dev.lock.json).
The offline `script/test-dev.py` check detects byte or mode drift against that
lock without the owner checkout. Activation reads neither the lock nor an
external launcher installation; Git-free public exports include the lock for
verification, but it is not a Nix evaluation input.

Maintainers use the owner's `tool/sync update CONSUMER --revision FULL_COMMIT
--output NEW_REVIEW_WORKTREE`, review and test the prepared checkout, then commit
and integrate through this project's normal workflow. This is an operator tool,
not a setup prerequisite. Keep the two runtime files unchanged outside reviewed
owner updates. Common launcher/executor protocol coverage belongs to the owner;
this project retains its private-input, capture-retention and shell-fallback
contracts in `script/test-dev.py`.
