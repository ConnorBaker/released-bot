# The index of each artifact: indexer.py run over the archive, which is fetched by its sha256.
#
# The tool (nix.py) passes the nixpkgs it was built with, which is imported with nothing but the system: without
# `config` and `overlays`, an --impure evaluation would read the user's. The archive is a plain fetchurl, named by
# fetchurl's default (the URL's base name), so its store path is the one nixpkgs uses for the same file: an archive a
# CUDA package already fetched is not fetched again, and the other way round (the flake's `shares-nixpkgs-paths`
# check). The index's store path depends on the archive, indexer.py and the Python that runs it; its content depends
# only on the archive and indexer.py.
{
  nixpkgs,
  artifacts, # [ { url, sha256 } ]
  system ? builtins.currentSystem,
  pkgs ? import nixpkgs {
    inherit system;
    config = { };
    overlays = [ ];
  },
}:
map (
  a:
  let
    archive = pkgs.fetchurl { inherit (a) url sha256; };
  in
  pkgs.runCommand "${baseNameOf a.url}.index" { passthru = { inherit archive; }; } ''
    ${pkgs.python3}/bin/python3 -I ${./indexer.py} ${archive} > $out
  ''
) artifacts
