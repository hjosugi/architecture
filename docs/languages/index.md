# 言語別の実装

同じ業務を 5 つの言語・スタックで実装している。すべて、判断を純粋関数に置き、副作用を Shell に寄せる。言語ごとに「何を型で表せるか」「どこで失敗を扱うか」が違う。

| 言語・スタック | 型の道具 | 実行 | この実装で見るもの |
| --- | --- | --- | --- |
| [Java / Spring](java.md) | record、sealed interface、パターンマッチ | JDK 21、Maven | JdbcClient、Spring Modulith、トランザクション |
| [Python / FastAPI](python.md) | dataclass、Union、Protocol | Python 3.12、uv | 関数の UseCase、SQLite、モデルベーステスト |
| [TypeScript / Next.js](typescript.md) | 判別可能 union | Node.js 24、Next.js | Server Action、表示の状態 |
| [Rust](rust.md) | struct、enum、match、所有権 | cargo | ADT、純粋コア、`cargo test` |
| [Go](go.md) | struct、型付き定数、値渡し | go test | シンプルな値と純粋関数 |

## 共通する判断

- 返金額や残席は、時刻と注文（または残席・上限・希望数）を引数にした**純粋関数**で決める。
- 現在時刻は Shell で取得し、Core には値として渡す。
- DB のロック、条件付き UPDATE、再送の冪等性は Shell の責務。
- 失敗は「業務上の拒否」と「インフラの失敗」に分ける。
- 型がある言語では、`sealed` / `enum` / union で拒否と成功を表す。Go は型付き定数と構造体で近づける。

## どれから読むか

- 設計の意図: [FCIS](../fcis/index.md)、[関数型とUseCase](../functional.md)
- 実装の比較: [Java](java.md) と [Python](python.md)
- 型で状態を表す: [Rust](rust.md)、[Functional DDD](../fcis/functional-ddd.md)
- 画面まで含める: [TypeScript](typescript.md)
- 最小の純粋関数: [Go](go.md)
