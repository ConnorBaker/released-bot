# The verdicts of every release (verify.py), one derivation each, from a data checkout.
#
# Each release is verified offline, in the sandbox, over a slice of the data holding only what it reads, so its
# derivation changes only when that does: its sources, its projects' listings, its repository's tags (not its
# branches, which move every pass), the trees and blobs recorded for those tags, and the indexes of the files listed.
# What the slice holds is read from the data's own JSON; which of it verify uses is verify's to say. An index or tree
# is its own store path (builtins.path), so a slice shares them with every other.
#
#   verdicts.<release>   the release's results (`verify --raw`): a group's name, or its project's source id
#   verdicts.all         every release's, one file each, for `verify --from`
{
  pkgs,
  tool,
  data,
  sources,
}:
let
  inherit (pkgs) lib;
  configured = builtins.fromJSON (builtins.readFile sources);
  byId = lib.listToAttrs (map (s: lib.nameValuePair s.id s) configured);
  releases = lib.groupBy (s: s.group or s.id) (builtins.filter (s: s.kind == "pypi") configured);

  exists = rel: builtins.pathExists (data + "/${rel}");
  json = rel: if exists rel then builtins.fromJSON (builtins.readFile (data + "/${rel}")) else { };
  # A data file as a store path of its own, named by its path in the data.
  file = rel: {
    name = rel;
    path = builtins.path {
      path = data + "/${rel}";
      name = baseNameOf rel;
    };
  };

  slice =
    members:
    let
      repo = (builtins.head members).repo or null;
      policies = map (id: byId.${id}) (
        lib.unique (lib.concatMap (m: lib.optional (m ? policy) m.policy) members)
      );
      listings = map (m: "${m.id}.json") members;
      listed = lib.concatMap (rel: builtins.attrValues (json rel)) listings;
      indexes = lib.unique (
        map (
          f:
          let
            rel = "indexes/${builtins.substring 0 2 f.sha256}/${f.sha256}";
          in
          if exists rel then rel else "${rel}.unavailable"
        ) listed
      );
      tags = lib.optionalAttrs (repo != null) (
        lib.filterAttrs (ref: _: lib.hasPrefix "refs/tags/" ref) (json "${repo}/refs.json")
      );
      trees = map (oid: "${repo}/trees/${oid}") (lib.unique (builtins.attrValues tags));
      own = [
        {
          name = "sources.json";
          path = pkgs.writeText "sources.json" (
            builtins.toJSON (lib.optional (repo != null) byId.${repo} ++ policies ++ members)
          );
        }
      ]
      ++ lib.optionals (repo != null && exists "${repo}/refs.json") [
        {
          name = "${repo}/refs.json";
          path = pkgs.writeText "refs.json" (builtins.toJSON tags);
        }
      ]
      ++ lib.optional (repo != null && exists "${repo}/blobs") (file "${repo}/blobs");
    in
    pkgs.linkFarm "data" (own ++ map file (builtins.filter exists (listings ++ indexes ++ trees)));

  verdict =
    name: members:
    let
      root = slice members;
    in
    pkgs.runCommand "verdict-${lib.replaceStrings [ "/" ] [ "-" ] name}" { } ''
      ${lib.getExe tool} --data ${root} --sources ${root}/sources.json verify --raw > $out
    '';

  each = lib.mapAttrs verdict releases;
in
each
// {
  all = pkgs.linkFarm "verdicts" (
    lib.mapAttrsToList (name: path: {
      name = "${lib.replaceStrings [ "/" ] [ "-" ] name}.json";
      inherit path;
    }) each
  );
}
