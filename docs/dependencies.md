# Dependency provenance and compatibility

Nix and the checked-in lock are the setup contract. The public shared owner is
[`nix-deps` v0.1.1](https://github.com/IgneousRed/nix-deps/tree/9c5fa45ce0e713b14e0b8bcde6bec9c666f67478),
exact revision `9c5fa45ce0e713b14e0b8bcde6bec9c666f67478` and source NAR
`sha256-QCNTGTawRlW1PgkfD/JXIHnm2dymAmchoT0F2iaKtew=`. The root `nixpkgs`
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
| Python | 3.15.2, rebuilt with the same native toolchain and full LTO; public catalog Python remains the separate checker/bootstrap role. |
| Compiler vendor bindings | Raylib 6.2 retains static/dynamic outputs and platform bindings; GLFW is 3.5.1. |
| Statistical setup tool | PractRand 0.96, RNG_test only, retaining the ARM chrono/x86-intrinsic compatibility patch. Historical comparison results remain historical. |
| Updated selected libraries | Zstd 1.6.0, Zlib 1.4, Expat 2.11.0, SQLite 3.54.1 and Readline 8.3p6, using the common recipes rather than project-specific overrides. |
| Preserved provider exceptions | OpenSSL 3.5.9 LTS, full-feature Cctools 1010.6 command contract and independent build/bootstrap compiler roles. Features/references are not stripped to force version convergence. |
| Linux | Existing Odin-compatible LLVM 22.1.8 role on aarch64/x86_64, with the followed catalog's Python and Raylib/library recipes. Native Linux execution remains TODO, not certified by Darwin tests. |

The unit also exposes optional Git/Perl, Rust/Cargo and Node recipes. They stay
lazy and are not added to this project's runtime environment. No linter, fuzzer,
direct-tools or UI/web dependency is introduced. Build-time tools and libraries
are distinct from runtime selections; the four-entry read-only checker reports
its declared core sources, not a claim that every transitive provider is newest.

The catalog refresh changes store identities even where versions stay the same.
The selected Darwin Odin, native LLVM and Python outputs match the shared owner's
already-realized outputs; they are not the previous catalog's store objects.
PractRand and small environment/metadata leaves can require consumer builds.
Compare actual derivations and recursive runtime closures before realization;
total closure sizes are not incremental disk costs. Existing working roots and
recovery data are not cleanup targets of this dependency migration. No optional
Git/Node/Rust/linter/fuzzer component is added to the selected runtime.

## Source compatibility

Three deprecated `core:intrinsics` imports were changed to `base:intrinsics`;
their helper procedure bodies and all generator implementations/constants remain
unchanged. The inactive public selector now uses compile-time procedure-signature
assertions, keeping every selector available without a default campaign or a
compiler-flag exception. Historical measurement tables and private experiment
records are not rewritten as fresh validation.

[native-recipes]: https://github.com/IgneousRed/nix-deps/blob/9c5fa45ce0e713b14e0b8bcde6bec9c666f67478/nix/llvm23/README.md
[shared-dependencies]: https://github.com/IgneousRed/nix-deps/blob/9c5fa45ce0e713b14e0b8bcde6bec9c666f67478/docs/dependencies.md

## Launcher maintenance

`scripts/dev` and `scripts/environment-exec.py` are vendored from
the `nix-project-dev` launcher in `nix-deps` v0.1.1. The reviewed source revision
and executable SHA-256 hashes are recorded in [`nix-project-dev.lock.json`](../nix-project-dev.lock.json).
The offline `scripts/test-dev.py` check detects byte or mode drift against that
lock without the owner checkout. Activation reads neither the lock nor an
external launcher installation; Git-free public exports include the lock for
verification, but it is not a Nix evaluation input.

Maintainers use the owner's `scripts/sync update CONSUMER --revision FULL_COMMIT
--output NEW_REVIEW_WORKTREE`, review and test the prepared checkout, then commit
and integrate through this project's normal workflow. This is an operator tool,
not a setup prerequisite. Keep the two runtime files unchanged outside reviewed
owner updates. Common launcher/executor protocol coverage belongs to the owner;
this project retains its private-input, capture-retention and shell-fallback
contracts in `scripts/test-dev.py`.
