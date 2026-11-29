# The release sources a data root records: for each git source with releaseTags, each tag whose commit has a narHash,
# as the fetchzip fetchFromGitHub would make. Which commits are releases is decided once, by the tool (releaseTags),
# when it records their narHash: here a tag is a release when its commit has one. Derived entirely from refs.json and
# objects.json, so a tag that is gone or moved is simply not (or differently) here: nothing has to be removed.
{
  pkgs,
  sources,
  data,
}:
let
  inherit (pkgs) lib;
  readJSON = p: builtins.fromJSON (builtins.readFile p);

  # A fetchzip of the commit's archive, named as fetchFromGitHub names it, so both are one store path.
  fetch =
    url: commit: fact:
    pkgs.fetchzip (
      {
        name = "source";
        url = "${url}/archive/${commit}.tar.gz";
        hash = fact.narHash;
      }
      # The files git archive filled in (export-subst), put back as committed: what the archive puts in them depends
      # on when it is made, and the recorded hash was taken with them put back. fetchzip has made the tree writable.
      // lib.optionalAttrs (fact ? exportSubst) {
        postFetch = lib.concatStrings (
          lib.mapAttrsToList (path: content: ''
            cat ${builtins.toFile "export-subst" content} > "$out"/${lib.escapeShellArg path}
          '') fact.exportSubst
        );
      }
    );

  releasesOf =
    source:
    let
      refs = readJSON (data + "/${source.id}/refs.json");
      objects = readJSON (data + "/${source.id}/objects.json");
      # Each tag's commit: the peeled object of an annotated tag (`<tag>^{}`), else the object the tag names.
      tags = lib.mapAttrs' (ref: oid: {
        name = lib.removePrefix "refs/tags/" ref;
        value = refs."${ref}^{}" or oid;
      }) (lib.filterAttrs (ref: _: lib.hasPrefix "refs/tags/" ref && !lib.hasSuffix "^{}" ref) refs);
    in
    lib.mapAttrs (_: commit: fetch source.url commit objects.${commit}) (
      lib.filterAttrs (_: commit: (objects.${commit} or { }) ? narHash) tags
    );
in
lib.listToAttrs (
  map (s: lib.nameValuePair s.id (releasesOf s)) (
    lib.filter (
      s: s.kind == "git" && s ? releaseTags && builtins.pathExists (data + "/${s.id}/refs.json")
    ) sources
  )
)
