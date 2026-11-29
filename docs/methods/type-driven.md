# 型駆動ドメイン設計（Type-Driven Design）

Type-Driven Design（型駆動設計）は、ドメインのルール・状態・制約を**型として表現**し、コンパイル時に不正な操作を防ぐ設計アプローチである。関数型ドメインモデリングの実践的な部分集合で、Haskell などの関数型言語に限らず、Java、Kotlin、TypeScript、Rust、Go でも部分的に実践できる。

## 4つの柱

| 柱 | 内容 | この教材の例 |
| --- | --- | --- |
| 不正な状態を表現不能にする | フラグの組み合わせではなく型で表す | `Draft / Confirmed / Shipped` を別の型に |
| 状態遷移を型で表す | 許可された遷移だけを関数シグネチャに出す | 確定済みにだけ `cancel` を置く |
| ドメインと副作用を分離する | 純粋な型・関数の外に I/O を寄せる | FCIS の Core と Shell |
| 型をユビキタス言語にする | 型名・フィールド名を業務の言葉に合わせる | `OrderId`、`RefundYen`、`NonEmptyList` |

型定義が仕様書になる。ドメインエキスパートと「この状態は存在するか」「この項目はこの状態で必須か」を型で確認できる。

## 非関数型言語でやる

「関数型ドメインモデリング in a Non-functional language」（OSPN.jp、2024年9月）は、F# 以外の言語で関数型ドメインモデリングを実践する話である。要点は、言語を変えなくても次の道具で大半を実現できること。

- **直和**: Java の `sealed interface`、TypeScript の union、Kotlin の `sealed class`、Rust の `enum`、Go の型付き定数 + 構造体
- **直積**: `record`、`data class`、`struct`
- **newtype**: `record OrderId(long value)`、`struct UserId(u64)`
- **Smart Constructor**: コンストラクタで検証し、不正な値を作れなくする
- **全域関数**: 入力を型で絞る（`NonZeroInt`、`NonEmptyList`）
- **Result**: 例外ではなく成功・失敗を値で返す
- **純粋関数**: 時刻・DB・HTTP を引数にし、Core を副作用から切り離す

Java の `sealed` + `record` + `switch` は、関数型言語の ADT にかなり近い。Go は網羅性をコンパイラが保証しないため、テストで補う。

## TypeScript の例

```ts
type Order =
  | { kind: "draft"; id: OrderId; lines: NonEmptyArray<Line> }
  | { kind: "confirmed"; id: OrderId; lines: NonEmptyArray<Line>; confirmedAt: string }
  | { kind: "shipped"; id: OrderId; lines: NonEmptyArray<Line>; shippedAt: string };

function cancel(order: Order): Order {
  switch (order.kind) {
    case "draft":
      return order;
    case "confirmed":
      return { ...order, kind: "draft" };
    case "shipped":
      throw new Error("already_shipped");
  }
}
```

`shipped` にキャンセル理由を持たせることはできない。状態を増やせば `switch` の網羅性が崩れる。

## 導入のトレードオフ

- **モデリングの前倒し**: 実装前に状態と遷移を決める必要がある。探索的な開発では重い。
- **型の変更コスト**: 状態を増やすと多くの `switch` が壊れる。これは意図した安全網だが、変更量は増える。
- **境界の変換**: JSON、DB、ORM の型とドメイン型の変換が要る。変換は境界（DTO / Row）に置く。
- **チームの習熟**: `Result`、`Option`、パターンマッチに慣れていないとレビュー負荷が上がる。小さなスライスから始める。
- **過剰な制約**: 変わりやすいルールを型に固定すると、変更がつらくなる。業務上の不変条件に絞る。

## 向いている場面

- 状態遷移が多い（注文、申請、決済、発送）
- 不正な状態が業務上大きな損失になる（課金、在庫、権限）
- 同じルールが複数の入口（HTTP、バッチ、画面）から使われる
- ドメインエキスパートと型の言葉を合わせられる

逆に、単純な CRUD や探索的な試作では、型を増やすより縦に薄く作る方が速い。

## 参考

- [Functional Domain Modeling in a Non-functional language（OSPN.jp）](https://www.youtube.com/@ospn)
- [Type-Driven Design（valery.tech）](https://valery.tech/)
- [Domain Modeling Made Functional](https://pragprog.com/titles/swdddf/domain-modeling-made-functional/)
- [Functional DDD](../fcis/functional-ddd.md)
- [型レベルのDDD](type-level.md)
- [型レベルプログラミング](type-level-programming.md)
