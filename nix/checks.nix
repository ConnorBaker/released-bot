# Checks of the Nix side, each comparing Nix with an independent oracle.
{ pkgs }:
let
  inherit (pkgs) lib;

  # A tree with the names and kinds an index must keep: spaces, quotes, a backslash, UTF-8, exec bits, symlinks.
  fixtureTree = ''
    mkdir -p tree/a/deep
    printf plain > tree/plain.txt
    printf 1 > 'tree/with space'
    printf 2 > 'tree/quo"te'
    printf 3 > 'tree/back\slash'
    printf 4 > tree/café
    printf '#!/bin/sh\n' > tree/a/run.sh && chmod 755 tree/a/run.sh
    : > tree/a/deep/empty
    ln -s plain.txt tree/link
    ln -s a tree/dirlink
  '';
  archive =
    pkgs.runCommand "fixture.tar.xz"
      {
        nativeBuildInputs = [
          pkgs.gnutar
          pkgs.xz
        ];
      }
      ''
        ${fixtureTree}
        tar -C tree -cJf $out .
      '';
  # The oracle: git's own listing of the same files.
  expected = pkgs.runCommand "fixture-git-listing" { nativeBuildInputs = [ pkgs.git ]; } ''
    ${fixtureTree}
    cd tree
    git init -q
    git add -A
    git -c user.name=t -c user.email=t@e commit -q -m x
    git ls-tree -r HEAD > $out
  '';
  # index.nix as the tool calls it (nix.py), given the system the tool would read from builtins.currentSystem.
  index =
    args:
    lib.head (
      import ../python/released_bot/index.nix (
        {
          nixpkgs = pkgs.path;
          inherit (pkgs.stdenv.hostPlatform) system;
        }
        // args
      )
    );
  # The index derivation with the fetch replaced by the fixture: the derivation, its Python, indexer.py.
  indexed = index {
    pkgs = pkgs // {
      fetchurl = _: archive;
    };
    artifacts = [
      {
        url = "https://example.invalid/fixture.tar.xz";
        sha256 = lib.fakeSha256;
      }
    ];
  };

  # An evaluation-only check: each pair's two sides are equal, or evaluating it fails, naming the pairs that differ.
  equalPairs =
    name: pairs:
    let
      differ = lib.filterAttrs (_: p: p.ours != p.expected) pairs;
    in
    if differ == { } then
      pkgs.runCommand name { } "touch $out"
    else
      throw "${name}: ${builtins.toJSON differ}";

  # The fixture's releases (tests/fixtures/data), with the url GitHub serves, so fetchFromGitHub can be compared.
  releases =
    (import ./releases.nix {
      inherit pkgs;
      data = ../tests/fixtures/data;
      sources = [
        {
          id = "github/o/r";
          kind = "git";
          url = "https://github.com/o/r";
          releaseTags = "";
        }
      ];
    })."github/o/r";
  wheel = {
    url = "https://files.pythonhosted.org/packages/ab/cd/ef/cuda_bindings-13.0.0-cp312-cp312-manylinux_2_28_x86_64.whl";
    sha256 = builtins.hashString "sha256" "wheel";
  };
  redist = pkgs.cudaPackages.cuda_cudart.src.src; # the archive nixpkgs fetches (src is its unpacked tree)
  archiveOf = a: (index { artifacts = [ a ]; }).archive.outPath;
in
{
  index-matches-git = pkgs.runCommand "index-matches-git" { } ''
    diff -u ${expected} ${indexed}
    touch $out
  '';

  # What the tool fetches is at the store path nixpkgs fetches the same file to, so neither fetches it twice. Only the
  # paths are compared: nothing is fetched or built.
  shares-nixpkgs-paths = equalPairs "shares-nixpkgs-paths" {
    release = {
      ours = releases."v2.30.3-1".outPath;
      expected =
        (pkgs.fetchFromGitHub {
          owner = "o";
          repo = "r";
          rev = "0000000000000000000000000000000000000000";
          hash = "sha256-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=";
        }).outPath;
    };
    wheel = {
      ours = archiveOf wheel;
      expected =
        (pkgs.fetchPypi {
          pname = "cuda_bindings";
          version = "13.0.0";
          format = "wheel";
          python = "cp312";
          abi = "cp312";
          dist = "cp312";
          platform = "manylinux_2_28_x86_64";
          inherit (wheel) sha256;
        }).outPath;
    };
    redist = {
      ours = archiveOf {
        url = lib.head redist.urls;
        sha256 = redist.outputHash;
      };
      expected = redist.outPath;
    };
    # nixpkgs as index.nix imports it for the tool (no user configuration or overlays) is the flake's own.
    index = {
      ours = (index { artifacts = [ wheel ]; }).outPath;
      expected =
        (index {
          inherit pkgs;
          artifacts = [ wheel ];
        }).outPath;
    };
  };

  # A tag is a release when its commit has a narHash: every such tag, peeled; no branch, and no tag (`unhashed`)
  # whose commit has none.
  releases-are-hashed-tags = equalPairs "releases-are-hashed-tags" {
    tags = {
      ours = lib.attrNames releases;
      expected = [
        "nightly-2026"
        "rc1"
        "v10"
        "v2.3.0"
        "v2.30.3-1"
        "v2.30.3-1-rc"
        "v2.31.0-1"
        "v2.32.0-1"
        "v2.39.9-1"
      ];
    };
    peeled = {
      ours = releases."v2.32.0-1".outputHash;
      expected = "sha256-BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=";
    };
  };
}
