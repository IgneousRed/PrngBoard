{
  description = "Locked development dependencies for prng-board";
  inputs.nix-deps.url = "github:IgneousRed/nix-deps/edc0d5056a495abe2a5600940b1be4be203a5431";
  inputs.nixpkgs.follows = "nix-deps/nixpkgs";
  outputs = { nixpkgs, nix-deps, ... }:
    let
      systems = [ "aarch64-darwin" "aarch64-linux" "x86_64-linux" ];
      eachSystem = nixpkgs.lib.genAttrs systems;
      forSystem = system:
        let
          # ARM Linux retains the same followed catalog and portable LLVM 22
          # recipe until the shared lib exposes this existing consumer target.
          pkgs = if system == "aarch64-linux" then import nixpkgs { inherit system; }
            else nix-deps.lib.pkgs.${system};
          toolchain = if system == "aarch64-linux" then
            (import (nix-deps + "/nix/toolchain.nix") { inherit pkgs; }) // {
              python = pkgs.python315;
            }
            else nix-deps.lib.toolchain.${system};
          python = toolchain.python;
          # The shared release has no ARM Linux package exports yet. Use its
          # exact command recipe and scripts with this same followed package set.
          maintenance = if system != "aarch64-linux" then nix-deps.packages.${system}
            else let
              command = name: script: pkgs.writeShellScriptBin name ''
                export PATH=${pkgs.git}/bin:$PATH
                exec ${python}/bin/python3 -I ${script} "$@"
              '';
            in {
              check-publication = command "check-publication" (nix-deps + "/tool/check-publication");
              check-deps = command "check-deps" (nix-deps + "/tool/check-deps");
            };
          environmentMetadata = pkgs.writeText "project-environment.json" (builtins.toJSON {
            schema = 1;
            variables = {
              ODIN = "${toolchain.odin}/bin/odin";
              ODIN_ROOT = "${toolchain.odin}/share";
            };
            unset = [ "PYTHONHOME" "PYTHONPATH" "VIRTUAL_ENV" ];
          });
          updateMetadata = {
            schema = 1;
            dependencies = [
              { name = "nix-deps"; current = nix-deps.rev; kind = "github-release";
                repository = "IgneousRed/nix-deps"; }
              { name = "nixpkgs"; current = nixpkgs.rev; kind = "github-revision";
                repository = "NixOS/nixpkgs"; ref = "nixpkgs-unstable"; }
              { name = "Odin"; current = toolchain.odin.version; kind = "github-release";
                repository = "odin-lang/Odin"; }
              { name = "LLVM"; current = "llvmorg-${toolchain.llvmPackages.llvm.version}"; kind = "github-release";
                repository = "llvm/llvm-project"; }
            ];
          };
          updates = pkgs.writeText "dependency-updates.json" (builtins.toJSON updateMetadata);
          metadata = pkgs.runCommand "odin-native-environment-metadata" { } ''
            mkdir -p $out/share
            cp ${environmentMetadata} $out/share/project-environment.json
            cp ${updates} $out/share/dependency-updates.json
          '';
          environment = pkgs.buildEnv {
            name = "odin-native-development";
            paths = [ toolchain.odin python metadata (import ./nix/practrand.nix { inherit pkgs toolchain; })
              maintenance.check-publication maintenance.check-deps ];
          };
        in { inherit pkgs python environment updateMetadata; };
    in {
      lib.dependencyCheck = eachSystem (system:
        let cfg = forSystem system; in (import ./nix/dependency-check.nix cfg.pkgs cfg.updateMetadata) // {
          preferredPython = "${cfg.python}/bin/python3";
        });
      packages = eachSystem (system: { dev-environment = (forSystem system).environment; });
      devShells = eachSystem (system:
        let configured = forSystem system;
        in { default = configured.pkgs.mkShellNoCC {
          packages = [ configured.environment ];
          PROJECT_NIX_ENVIRONMENT = configured.environment;
        }; });
    };
}
