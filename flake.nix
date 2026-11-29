{
  description = "Application design lab: runnable Java, Python and TypeScript examples plus a MkDocs site";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      eachSystem = f: nixpkgs.lib.genAttrs systems (system: f (import nixpkgs { inherit system; }));
      docsPython = pkgs: pkgs.python312.withPackages (ps: [
        ps.mkdocs
        ps."mkdocs-material"
        ps."pymdown-extensions"
      ]);
    in {
      devShells = eachSystem (pkgs: {
        default = pkgs.mkShell {
          packages = [
            (docsPython pkgs)
            pkgs.jdk21
            pkgs.maven
            pkgs.nodejs_24
            pkgs.rustc
            pkgs.cargo
            pkgs.go
            pkgs.pandoc
            pkgs.uv
            pkgs.git
          ];
          shellHook = ''
            echo "docs:   mkdocs serve            # http://127.0.0.1:8000"
            echo "sync:   python tools/sync_docs.py"
            echo "java:   mvn -f java/pom.xml package"
            echo "python: uv venv && . .venv/bin/activate && uv pip install -r python/api/requirements.txt"
            echo "rust:   cargo test --manifest-path rust/Cargo.toml"
            echo "go:     (cd go && go test ./...)"
          '';
        };
      });

      packages = eachSystem (pkgs: {
        docs = pkgs.stdenvNoCC.mkDerivation {
          pname = "architecture-docs";
          version = "0.1.0";
          src = self;
          nativeBuildInputs = [ (docsPython pkgs) ];
          buildPhase = ''
            python tools/sync_docs.py
            mkdocs build
          '';
          installPhase = ''
            cp -r site $out
          '';
        };
      });
    };
}
