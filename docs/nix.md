# Nixで再現する

`flake.nix` に、サイト生成と各言語の実行環境をまとめてある。Nix が入っていれば、リポジトリ直下で `nix develop` を実行するだけで、MkDocs、JDK 21、Maven、Node.js 24、Rust、Go、Python、uv が揃う。

## 入る

```bash
nix develop
```

シェルに入ると、次のコマンドが使える。

| 目的 | コマンド |
| --- | --- |
| サイトをプレビュー | `python tools/sync_docs.py && mkdocs serve` |
| サイトをビルド | `mkdocs build` |
| Java | `mvn -f java/pom.xml package` |
| Python | `uv venv && . .venv/bin/activate && uv pip install -r python/api/requirements.txt` |
| Rust | `cargo test --manifest-path rust/Cargo.toml` |
| Go | `(cd go && go test ./...)` |
| TypeScript | `(cd typescript && npm ci && npm test)` |

## サイトを Nix でビルドする

`nix build .#docs` は MkDocs を Nix の依存として使い、`site/` を成果物にする。Git 管理外のファイルは flake に含まれないため、先に `git add` しておく。

```bash
git add -A
nix build .#docs
ls result/
```

## 環境を固定する

`flake.lock` が nixpkgs のリビジョンを固定する。更新するときは次を実行し、差分をコミットする。

```bash
nix flake update
```

## Nix を使わない場合

Python 3.12 以降で `python -m pip install -r requirements-docs.txt`、または `uv pip install -r requirements-docs.txt` を実行すれば、MkDocs だけは動く。各言語のバージョンは [言語別の実装](languages/index.md) を参照。

## 注意

- Nix の初回実行は nixpkgs の取得に時間がかかる。
- `nix develop` はネットワーク接続が必要。
- macOS では `aarch64-darwin`、Linux では `x86_64-linux` など、`flake.nix` の `systems` に含まれる環境で動く。
