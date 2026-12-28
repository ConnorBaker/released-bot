{
  description = "Observe upstream sources (git refs, NVIDIA redistributable manifests, PyPI files) and record what they say in git";

  inputs = {
    flake-parts = {
      inputs.nixpkgs-lib.follows = "nixpkgs";
      url = "github:hercules-ci/flake-parts";
    };
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    git-hooks-nix = {
      inputs = {
        flake-compat.follows = ""; # only for git-hooks.nix's own non-flake use
        nixpkgs.follows = "nixpkgs";
      };
      url = "github:cachix/git-hooks.nix";
    };
    treefmt-nix = {
      inputs.nixpkgs.follows = "nixpkgs";
      url = "github:numtide/treefmt-nix";
    };
    # A data checkout, for the verdicts: `--override-input data git+file://<checkout>?shallow=1`. Without one, there
    # are no releases to judge.
    data = {
      url = "path:./nix/no-data";
      flake = false;
    };
  };

  outputs =
    inputs:
    inputs.flake-parts.lib.mkFlake { inherit inputs; } {
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];

      imports = [
        inputs.treefmt-nix.flakeModule
        inputs.git-hooks-nix.flakeModule
      ];

      # The release sources a data root records (nix/releases.nix): `releases { pkgs; data = <a data checkout>; }`.
      flake.lib.releases =
        { pkgs, data }:
        import ./nix/releases.nix {
          inherit pkgs data;
          sources = builtins.fromJSON (builtins.readFile ./sources.json);
        };

      perSystem =
        { config, pkgs, ... }:
        let
          inherit (pkgs) lib;
          python = pkgs.python3;
          testPython = python.withPackages (ps: [
            ps.pytest
            ps.pydantic
            ps.requests
            ps.types-requests
            ps.hypothesis
          ]);
          tool = config.packages.released-bot;
          # The nixpkgs index derivations are built with, wherever the tool runs: the input's own store path
          # ("${pkgs.path}" would copy it to a second one).
          nixpkgs = inputs.nixpkgs.outPath;
          vmTests = import ./nix/vm-tests.nix { inherit pkgs tool nixpkgs; };
        in
        {
          pre-commit.settings.hooks = {
            treefmt = {
              enable = true;
              package = config.treefmt.build.wrapper;
            };
            deadnix.enable = true;
            nil.enable = true;
            statix.enable = true;
            # Strict mode and the include list live in pyproject.toml; the test Python supplies the imports.
            pyright = {
              enable = true;
              entry = "${pkgs.pyright}/bin/pyright --pythonpath ${testPython}/bin/python";
              files = "^(pyproject\\.toml|python/.*\\.py)$";
              pass_filenames = false;
            };
          };

          treefmt = {
            projectRootFile = "flake.nix";
            flakeCheck = false;
            programs = {
              nixfmt = {
                enable = true;
                strict = true;
              };
              ruff-format.enable = true;
              ruff-check.enable = true;
            };
          };

          packages = {
            released-bot = python.pkgs.buildPythonApplication {
              pname = "released-bot";
              inherit ((lib.importTOML ./pyproject.toml).project) version;
              pyproject = true;
              # The package's own files only: its tests are the unit-tests check, so editing them rebuilds neither the
              # package nor the VM tests that run it.
              src = lib.fileset.toSource {
                root = ./.;
                fileset = lib.fileset.unions [
                  ./pyproject.toml
                  ./python/released_bot
                ];
              };
              build-system = [ python.pkgs.setuptools ];
              dependencies = [
                python.pkgs.pydantic
                python.pkgs.requests
              ];
              pythonImportsCheck = [ "released_bot.cli" ];
              makeWrapperArgs = [
                "--set-default"
                "RELEASED_BOT_NIXPKGS"
                nixpkgs
                "--prefix"
                "PATH"
                ":"
                (lib.makeBinPath [ pkgs.git ])
                # The user's own nix comes first, when there is one: it knows their store and builders (a store type a
                # plugin adds, say). This one is the fallback.
                "--suffix"
                "PATH"
                ":"
                (lib.makeBinPath [ pkgs.nix ])
              ];
              meta.mainProgram = "released-bot";
            };
            default = tool;
          };

          # pyright and treefmt run in the pre-commit check, so they have no checks of their own. The VM tests need KVM,
          # which only GitHub's x86_64 Linux runners are known to have.
          checks =
            import ./nix/checks.nix { inherit pkgs; }
            // {
              workflow-tests = import ./nix/workflow-tests.nix { inherit pkgs tool; };
              # The tests, and the fixtures they read, against the installed package.
              unit-tests =
                pkgs.runCommand "released-bot-unit-tests"
                  {
                    nativeBuildInputs = [
                      testPython
                      pkgs.git
                      pkgs.nix # for the test of nix.hash_with, which `nix hash path` checks
                    ];
                    NIX_CONFIG = "experimental-features = nix-command";
                    src = lib.fileset.toSource {
                      root = ./.;
                      fileset = lib.fileset.unions [
                        ./python/tests
                        ./sources.json
                        ./tests/fixtures/cuda-13.4.3
                      ];
                    };
                  }
                  ''
                    PYTHONPATH=${tool}/${python.sitePackages} python -m pytest -q -p no:cacheprovider "$src/python/tests"
                    touch $out
                  '';
            }
            // lib.optionalAttrs (pkgs.stdenv.hostPlatform.system == "x86_64-linux") {
              inherit (vmTests) vm-forge vm-cdn;
            };

          devShells.default = pkgs.mkShell {
            inputsFrom = [ config.pre-commit.devShell ];
            packages = [
              testPython
              pkgs.git
              pkgs.pyright
              pkgs.ruff
            ];
            RELEASED_BOT_NIXPKGS = nixpkgs;
          };

          formatter = config.treefmt.build.wrapper;

          # Local KVM hosts can run the same tests on either architecture without adding ARM VM jobs to CI.
          legacyPackages.vmTests = vmTests;

          # Not checks: they judge the data given as the `data` input (nix/verdicts.nix).
          legacyPackages.verdicts = import ./nix/verdicts.nix {
            inherit pkgs tool;
            inherit (inputs) data;
            sources = ./sources.json;
          };
        };
    };
}
