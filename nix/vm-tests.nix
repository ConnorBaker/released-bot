# NixOS VM tests: the installed CLI (`released-bot observe --commit`, `index`, `diff`, `verify`, `check`) against real
# servers, with no network beyond the test's own machines.
#
#   vm-forge  Gitea behind nginx (https). Git observation: the first pass, a force-pushed branch, a moved, a deleted and
#             a restored tag, a release tag's narHash and export-subst file (checked by building nix/releases.nix in the
#             guest, again after new refs change what git archive puts in that file), a forge outage, and no
#             credentials in the data. Provenance: the same nginx serves a PyPI simple index and two wheels built from
#             the forge's tags, which are indexed through Nix and verified (one passes, one has a changed .py).
#   vm-cdn    An NVIDIA-shaped CDN on nginx (https, with NVIDIA's `"<md5>:<time>"` ETags). Discovery above the floor,
#             HEAD-only observation of an unchanged manifest (from nginx's access log), a corrupt version failing alone,
#             a removed version, and a re-published archive indexed through Nix and diffed.
#
# Every host serves https with one self-signed certificate (names forge and cdn) that every machine trusts. The
# client's Nix substitutes from a binary cache (mkBinaryCache) holding only what an index build and fetchzip need that
# the client does not already have (see `cacheRoots`). The driver's Python is under nix/vm: common.py (client helpers),
# forge.py and cdn.py (the tests), and pypi.py (run on the forge).
{
  pkgs,
  tool,
  nixpkgs, # the tool's (RELEASED_BOT_NIXPKGS), valid in the client
}:
let
  inherit (pkgs) lib;
  user = "alice";
  password = "Passw0rd-vm-test";

  cert = pkgs.runCommand "vm-test-cert" { nativeBuildInputs = [ pkgs.openssl ]; } ''
    mkdir $out
    openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj /CN=forge \
      -addext subjectAltName=DNS:forge,DNS:cdn -keyout $out/key.pem -out $out/cert.pem
  '';

  # What the client's Nix needs, beyond its system closure, to build an index (released_bot/index.nix: runCommand
  # running python3 over a fetchurl) and a release (fetchzip): stdenvNoCC, fetchurl's curl, fetchzip's unzip and UTF-8
  # locale. python3 is the tool's own, already in the closure. The guests have no other network, so a build that
  # needed anything more would fail.
  sampleFetchurl = pkgs.fetchurl {
    url = "https://cdn/sample.tar.xz";
    sha256 = lib.fakeSha256;
  };
  sampleFetchzip = pkgs.fetchzip {
    url = "https://forge/sample.tar.gz";
    hash = lib.fakeHash;
  };
  cacheRoots = lib.unique (
    [ pkgs.stdenvNoCC ] ++ sampleFetchurl.nativeBuildInputs ++ sampleFetchzip.nativeBuildInputs
  );
  # The cache reaches the guest through the host store, not through the guest's closure: the narinfos name every path
  # they hold, so a cache in the closure would make all of them valid in the guest and test nothing.
  cache = pkgs.mkBinaryCache {
    name = "released-bot-vm-cache";
    rootPaths = cacheRoots;
  };

  common = {
    security.pki.certificateFiles = [ "${cert}/cert.pem" ];
    environment.systemPackages = [
      pkgs.git
      pkgs.curl
    ];
  };

  client = {
    imports = [ common ];
    environment.systemPackages = [ tool ];
    # nix/releases.nix, valid in the guest store, for building releases from the data root.
    environment.etc."released-bot/releases.nix".source = ./releases.nix;
    nix = {
      enable = true;
      settings = {
        substituters = lib.mkForce [ "file://${builtins.unsafeDiscardStringContext cache}" ];
        require-sigs = false;
        experimental-features = [ "nix-command" ];
      };
    };
    virtualisation = {
      memorySize = 3072;
      diskSize = 8192;
      writableStoreUseTmpfs = false;
    };
  };

  tls = {
    addSSL = true;
    sslCertificate = "${cert}/cert.pem";
    sslCertificateKey = "${cert}/key.pem";
  };

  # A tree served under /srv/pypi: wheels made from the forge's tags, and the simple index (PEP 691 JSON) listing them.
  pypiPublish = pkgs.writeShellApplication {
    name = "pypi-publish";
    runtimeInputs = [
      pkgs.git
      pkgs.python3
    ];
    text = ''exec python3 -I ${./vm/pypi.py} "$@"'';
  };

  forge = {
    imports = [ common ];
    environment.systemPackages = [
      pkgs.gitea
      pypiPublish
    ];
    services.gitea = {
      enable = true;
      settings = {
        server = {
          HTTP_PORT = 3000;
          ROOT_URL = "https://forge/";
        };
        service.DISABLE_REGISTRATION = true;
        # Each archive is made by git archive at the request, as GitHub does (the default, stated: the export-subst
        # scenario depends on it).
        repository.STREAM_ARCHIVES = true;
      };
    };
    services.nginx = {
      enable = true;
      recommendedProxySettings = true;
      clientMaxBodySize = "64m";
      virtualHosts.forge = tls // {
        default = true;
        locations."/".proxyPass = "http://127.0.0.1:3000";
        locations."/pypi/" = {
          root = "/srv";
          extraConfig = "index index.json;";
        };
      };
    };
    systemd.tmpfiles.rules = [ "d /srv/pypi 0755 root root -" ];
    networking.firewall.allowedTCPPorts = [ 443 ];
  };

  # One version's tree as NVIDIA's CDN lays it out: compute/cuda/redist/redistrib_<version>.json and its one archive,
  # whose sha256, md5 and size the manifest gives. Also expected-index: git's listing of the archive's files, the
  # oracle for the index Nix builds of it.
  redist =
    { version, body }:
    pkgs.runCommand "redist-${version}"
      {
        nativeBuildInputs = [
          pkgs.git
          pkgs.gnutar
          pkgs.jq
          pkgs.xz
        ];
      }
      ''
        export HOME=$TMPDIR LC_ALL=C
        top=libfoo-linux-x86_64-${version}-archive
        rel=libfoo/linux-x86_64/$top.tar.xz
        mkdir -p stage/$top/lib stage/$top/include "$out/compute/cuda/redist/libfoo/linux-x86_64"
        printf '%s\n' ${lib.escapeShellArg body} > stage/$top/lib/libfoo.so
        printf 'int foo(void);\n' > stage/$top/include/foo.h
        tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C stage -cf - $top \
          | xz -T1 > "$out/compute/cuda/redist/$rel"
        archive="$out/compute/cuda/redist/$rel"
        jq -n -S \
          --arg rel "$rel" \
          --arg sha "$(sha256sum "$archive" | cut -d' ' -f1)" \
          --arg md5 "$(md5sum "$archive" | cut -d' ' -f1)" \
          --arg size "$(stat -c %s "$archive")" \
          --arg label ${lib.escapeShellArg version} '
          {
            release_date: "2026-03-01",
            release_label: $label,
            libfoo: {
              name: "libfoo",
              license: "Test",
              version: $label,
              "linux-x86_64": { relative_path: $rel, sha256: $sha, md5: $md5, size: $size }
            }
          }' > "$out/compute/cuda/redist/redistrib_${version}.json"
        cd stage
        git init -q
        git add -A
        git -c user.name=t -c user.email=t@example.com commit -q -m fixture
        git ls-tree -r HEAD > $out/expected-index
      '';
  fixtures = {
    v1291 = redist {
      version = "12.9.1";
      body = "below the floor";
    };
    v1300 = redist {
      version = "13.0.0";
      body = "first";
    };
    v1300Republished = redist {
      version = "13.0.0";
      body = "re-published";
    };
    v1310 = redist {
      version = "13.1.0";
      body = "thirteen one";
    };
    v1320Corrupt = pkgs.writeTextDir "compute/cuda/redist/redistrib_13.2.0.json" "not json\n";
    v1320 = redist {
      version = "13.2.0";
      body = "thirteen two";
    };
    v1330 = redist {
      version = "13.3.0";
      body = "thirteen three";
    };
  };

  # NVIDIA's CDN sends ETags of the form "<md5 of the body>:<upload time>". nginx's own ETag is turned off and each
  # file's is looked up in a map that cdn-publish writes (md5 and mtime of every file under /srv/compute) before it
  # reloads nginx; cdn-served succeeds once nginx serves every file with its ETag.
  cdnPublish = pkgs.writeShellApplication {
    name = "cdn-publish";
    runtimeInputs = [
      pkgs.coreutils
      pkgs.findutils
    ];
    text = ''
      cd /srv
      find compute -type f -print0 | sort -z | while IFS= read -r -d "" f; do
        printf "'/%s' '\"%s:%s\"';\n" "$f" "$(md5sum < "$f" | cut -d' ' -f1)" "$(stat -c %Y "$f")"
      done > /run/cdn/etags.map.new
      mv /run/cdn/etags.map.new /run/cdn/etags.map
      systemctl reload nginx
    '';
  };
  cdnServed = pkgs.writeShellApplication {
    name = "cdn-served";
    runtimeInputs = [
      pkgs.coreutils
      pkgs.curl
      pkgs.findutils
      pkgs.gnused
    ];
    text = ''
      cd /srv
      find compute -type f -print0 | while IFS= read -r -d "" f; do
        want="\"$(md5sum < "$f" | cut -d' ' -f1):$(stat -c %Y "$f")\""
        got=$(curl -sfI -A vm-check "http://localhost/$f" | tr -d '\r' | sed -n 's/^etag: //Ip')
        if [ "$got" != "$want" ]; then
          echo "$f: served ETag $got, want $want" >&2
          exit 1
        fi
      done
    '';
  };

  cdn = {
    imports = [ common ];
    environment.systemPackages = [
      cdnPublish
      cdnServed
    ];
    services.nginx = {
      enable = true;
      # gixy would read the map's include, which exists only at run time.
      validateConfigFile = false;
      # The ETag map's keys are whole paths.
      mapHashBucketSize = 256;
      appendHttpConfig = ''
        map $uri $nvidia_etag {
          default "";
          include /run/cdn/etags.map;
        }
      '';
      virtualHosts.cdn = tls // {
        default = true;
        locations."/compute/" = {
          root = "/srv";
          extraConfig = ''
            autoindex on;
            etag off;
            add_header ETag $nvidia_etag;
          '';
        };
      };
    };
    systemd.tmpfiles.rules = [
      "d /srv/compute 0755 root root -"
      "d /run/cdn 0755 root root -"
      "f /run/cdn/etags.map 0644 root root -"
    ];
    networking.firewall.allowedTCPPorts = [
      80
      443
    ];
    virtualisation.additionalPaths = lib.attrValues fixtures;
  };

  gitSource = {
    id = "github/${user}/tool";
    kind = "git";
    url = "https://forge/${user}/tool";
    releaseTags = "^v[0-9]";
  };

  # The test script: a header of constants, the client helpers (nix/vm/common.py), then the test's own file. CACHE
  # also makes the test depend on the cache, so the host store (which the guests mount) holds it.
  testFor =
    name: nodes: constants: script:
    pkgs.testers.runNixOSTest {
      inherit name nodes;
      testScript = ''
        import json
        import re
        import shlex

        ROOT = "/root/data"
        NIXPKGS = "${nixpkgs}"
        CACHE = "${cache}"
        ENV = (
            "RELEASED_BOT_REVISION=vm-test RELEASED_BOT_RETRY_DELAY=0 "
            "RELEASED_BOT_CDN=https://cdn/compute RELEASED_BOT_PYPI=https://forge/pypi/simple"
        )
        ${lib.concatStrings (
          lib.mapAttrsToList (k: v: "${k} = json.loads(${builtins.toJSON (builtins.toJSON v)})\n") constants
        )}
      ''
      + builtins.readFile ./vm/common.py
      + builtins.readFile script;
    };
in
{
  vm-forge = testFor "released-bot-vm-forge" { inherit forge client; } {
    USER = user;
    PASSWORD = password;
    WORK = "/root/work";
    GIT_SOURCE = gitSource;
    PYPI_SOURCE = {
      id = "pypi/tool";
      kind = "pypi";
      project = "tool";
      repo = gitSource.id;
      tag = [ "v{version}" ];
      floor = "1.0.0";
    };
  } ./vm/forge.py;

  vm-cdn = testFor "released-bot-vm-cdn" { inherit cdn client; } {
    REDIST_SOURCE = {
      id = "redist/nvidia/cuda";
      kind = "redist";
      product = "cuda";
      floor = "13.0.0";
    };
    FIXTURES = lib.mapAttrs (_: toString) fixtures;
  } ./vm/cdn.py;
}
