# Use GitHub's expression evaluator on the real job conditions, without a runner, a token or a network.
{ pkgs, tool }:
let
  expressions = pkgs.fetchurl {
    url = "https://registry.npmjs.org/@actions/expressions/-/expressions-0.3.62.tgz";
    hash = "sha512-z3cIOc3phey4kAUZeVQaAlphewdR3UGp68wyC9KKypMGS4RYTi+jr/qxTzKGV+CI5HIb7WwJn/8yuORNyOuV2w==";
  };
  yaml = pkgs.fetchurl {
    url = "https://registry.npmjs.org/yaml/-/yaml-2.9.1.tgz";
    hash = "sha512-3NxN8+78OdzbT7C/WjGsyfPAtJaN3FNDsWxv7Y7mcDsT/oOmgW8BpyQQFFBnvZE3j9Y2Sdz1ULFLezL7Eb2yFw==";
  };
in
pkgs.runCommand "released-bot-workflow-tests"
  {
    nativeBuildInputs = [
      pkgs.nodejs
      pkgs.git
      pkgs.jq
      pkgs.actionlint
      pkgs.shellcheck
      tool
    ];
  }
  ''
    mkdir -p .github/workflows node_modules/@actions/expressions node_modules/yaml
    cp ${../.github/workflows/observe.yml} .github/workflows/observe.yml
    cp ${../.github/workflows/audit.yml} .github/workflows/audit.yml
    cp ${../.github/verify-provenance} .github/verify-provenance
    cp ${../tests/workflow}/* .
    actionlint .github/workflows/*.yml
    shellcheck .github/verify-provenance helper.sh
    tar -xzf ${expressions} --strip-components=1 -C node_modules/@actions/expressions
    tar -xzf ${yaml} --strip-components=1 -C node_modules/yaml
    node routing.mjs
    bash helper.sh
    touch $out
  ''
