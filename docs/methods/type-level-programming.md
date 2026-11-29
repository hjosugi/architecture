# 型レベルプログラミング

型レベルプログラミングは、値ではなく**型**を計算の対象にする。ジェネリクス、条件分岐、再帰、リテラル型などを使い、既存の型から新しい型を作る。目的は、不正な状態やデータの不整合を**実行前**にコンパイルエラーとして検出すること。

DDD との接続は明快である。「注文は確定済みのときだけキャンセルできる」「配列の長さは 3 だけ」「この API は認証済みのときだけ呼べる」といったルールを型に埋め込める。ただし、型パズルになりやすいので、**守る価値のある不変条件だけ**に使う。

## 何ができるか

| 目的 | 例 | 言語 |
| --- | --- | --- |
| 状態の直和 | `Draft \| Confirmed \| Shipped` | TypeScript、Scala 3、Kotlin、Java（sealed） |
| 状態ごとの必須項目 | 確定済みだけ `confirmedAt` を持つ | TypeScript の判別 union、Rust の enum |
| 型レベルの文字列 | `order.created` などのイベント名 | TypeScript の Template Literal Types |
| 配列の長さ | `Vec<3>`、`[i32; N]` | Haskell（DataKinds）、Rust（const generics） |
| 型レベルの計算 | `Elem<Array<String>> = String` | Scala 3 の Match Types、TypeScript の Conditional Types |
| 状態遷移の強制 | 確定済みの値にだけ `confirm` を許す | Rust の typestate、Kotlin の状態別クラス |
| ブランド型 | `UserId` と `OrderId` の取り違え防止 | TypeScript、Rust、Java の newtype |

## TypeScript

判別可能 union で状態を表す。

```ts
type Order =
  | { state: "draft"; id: string }
  | { state: "confirmed"; id: string; confirmedAt: string }
  | { state: "shipped"; id: string; shippedAt: string; tracking: string };

function cancel(order: Order): Order {
  switch (order.state) {
    case "draft":
      return order;
    case "confirmed":
      return { state: "draft", id: order.id };
    case "shipped":
      throw new Error("already_shipped");
  }
}
```

`shipped` のケースを消すと、`switch` の網羅性が崩れて戻り値の型エラーになる（`noImplicitReturns` と組み合わせる）。

Template Literal Types でイベント名を閉じる。

```ts
type Entity = "order" | "invoice";
type EventName = `${Entity}.created` | `${Entity}.updated`;
// "order.created" | "order.updated" | "invoice.created" | "invoice.updated"
```

Conditional / Mapped Types で変換を型にする。

```ts
type Unwrap<T> = T extends Promise<infer U> ? U : T;
type Nullable<T> = { [K in keyof T]: T[K] | null };
```

## Haskell

DataKinds と GADT で、長さを型に持つベクトルを表せる。

```haskell
{-# LANGUAGE DataKinds, GADTs, KindSignatures #-}

data Nat = Z | S Nat

data Vec (n :: Nat) a where
  VNil  :: Vec 'Z a
  VCons :: a -> Vec n a -> Vec ('S n) a
```

`head` が空ベクトルに適用できないことを型で示せる。型族（TypeFamilies）を使えば型レベルの関数も書ける。

## Scala 3

Match Types とリテラル型で型レベルの分岐を書ける。

```scala
type Elem[X] = X match
  case String      => Char
  case Array[t]    => t
  case Iterable[t] => t
```

## Rust

typestate パターンで状態遷移を型に閉じ込める。

```rust
use std::marker::PhantomData;

struct Draft;
struct Confirmed;

struct Order<S> {
    id: u64,
    _state: PhantomData<S>,
}

impl Order<Draft> {
    fn confirm(self) -> Order<Confirmed> {
        Order { id: self.id, _state: PhantomData }
    }
}
```

`Order<Confirmed>` に対して `confirm` を呼ぶとコンパイルエラーになる。const generics は配列の長さを型に持つ。

```rust
fn sum<const N: usize>(xs: [i32; N]) -> i32 {
    xs.iter().sum()
}
```

## Java

Java の型システムは型レベルの計算には弱い。型レベルの自然数や条件分岐は現実的ではない。代わりに、`sealed` + `record` + パターンマッチで**状態の直和**と**網羅性**を表す。

```java
sealed interface Payment permits Pending, Paid, Cancelled {}
record Pending() implements Payment {}
record Paid(String transactionId) implements Payment {}
record Cancelled(String reason) implements Payment {}
```

`switch` に `default` を置かなければ、状態を増やしたときに分岐漏れがコンパイルエラーになる。これは型レベルプログラミングの実用的な部分集合である。

## 使うときの注意

- **型パズルにしない**: チームが読めない型は、正しさより理解コストが上回る。業務上の不変条件（状態、単位、ID の区別）に絞る。
- **エラーメッセージ**: 条件型や型族の誤りは長く読みにくい。小さな型から組み立て、テストで補う。
- **コンパイル時間**: 再帰的な型計算は深さ制限やコンパイル時間に影響する。
- **実行時検証は消えない**: 外部入力は結局パースする。型は「通過した後の値」を守る。
- **言語の差**: TypeScript / Haskell / Scala 3 / Rust は強力。Java / Go は限定的で、sealed・enum・テストで補う。

## この教材での対応

| 型レベルの考え方 | 実装 |
| --- | --- |
| 状態の直和と網羅性 | Java `sealed Decision`、Rust `enum Decision` |
| 状態ごとの別型 | Kotlin の `sealed interface Order`（[型レベルのDDD](type-level.md)） |
| 取り違え防止（newtype） | Rust `OrderId`、Java `record Quantity` |
| 非空リスト | `NonEmptyList` |
| 全域関数 | `GroupSize::new`、`NonZeroInt` |
| 判別 union | TypeScript の取消結果 |

## 参考

- [型レベルプログラミングとは？（Zenn）](https://zenn.dev/michiharu/articles/0a5b1a0a6f3f5b)
- [Type-Level TypeScript](https://type-level-typescript.com/)
- [Haskellでの型レベルプログラミング](https://lab.miz-ar.info/haskell-type-level/)
- [Rust typestate pattern](https://docs.rust-embedded.org/book/static-guarantees/typestate-programming.html)
- [型レベルのDDD（OOPのための関数型DDD）](type-level.md)
