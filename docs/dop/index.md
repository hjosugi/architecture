# Data-Oriented Programming

Data-Oriented Programming（DOP）は、**データを中心に設計し、データと振る舞いを分離する**考え方である。Chris Kiehl の *Data-Oriented Programming in Java* が Java での実践をまとめている。ゲームエンジンなどで使われるキャッシュ効率重視の Data-Oriented Design とは別物で、こちらは**理解しやすさと変更しやすさ**を目的とする。

## 原則

| 原則 | 内容 |
| --- | --- |
| Data first | コードより先にデータの形を決める。データが変わればコンパイラが影響箇所を教える |
| データと振る舞いの分離 | データは record / struct、振る舞いは独立した関数 |
| 不変性 | 状態を書き換えず、新しい値を作る |
| 代数的データ型 | AND（record）と OR（sealed / enum）で表す |
| 合成を優先 | 継承より小さな値と関数の組み合わせ |
| 不正な状態を作れない | フラグの組み合わせではなく型で表す |

DOP は OOP を置き換えない。Kiehl も「Data-orientation doesn't replace object orientation. The two work together」と書いている。データの表現が上手ければ、残りの設計は自然に決まりやすい。

## OOP と DOP の比較

| 項目 | OOP | DOP |
| --- | --- | --- |
| データ | オブジェクトの内部 | 明示的なデータ型 |
| 状態変更 | メソッドで mutation | 新しい値を生成 |
| 振る舞い | インスタンスメソッド | 独立した関数 |
| テスト | オブジェクトの状態を準備 | 入力と出力を比較 |
| 拡張 | サブタイプ追加 | 操作追加（パターンマッチ） |
| 副作用 | 混ざりやすい | 分離を重視 |

## Java の道具

```java
record Order(long id, long amountYen, Status status) {}

sealed interface Status permits Draft, Paid, Shipped, Cancelled {}
record Draft() implements Status {}
record Paid() implements Status {}
record Shipped() implements Status {}
record Cancelled() implements Status {}

static long refund(Order order) {
    return switch (order.status()) {
        case Cancelled ignored -> 0;
        case Shipped ignored -> 0;
        case Draft ignored -> order.amountYen();
        case Paid ignored -> order.amountYen();
    };
}
```

`record` は値の定義、`sealed` は選択肢の閉锁、`switch` は網羅的な分岐を与える。状態を増やすと、`default` のない `switch` がコンパイルエラーになり、対応漏れが見つかる。

## Java 以外では

- **Rust**: `struct` と `enum`、`match`。所有権により状態遷移後の古い値を使えない。
- **Kotlin**: `data class` と `sealed interface`、`when`。
- **TypeScript**: オブジェクト型と判別可能 union、`switch` の網羅性。
- **Python**: `dataclass(frozen=True)` と `Union`、`match`。
- **Go**: struct と型付き定数、`switch`（網羅性はコンパイラ任せにできない）。

## この教材の実装

| 言語 | DOP の要素 | 場所 |
| --- | --- | --- |
| Java | record、sealed interface、パターンマッチ | [java/](../languages/java.md) |
| Python | frozen dataclass、Union | [python/](../languages/python.md) |
| TypeScript | 判別可能 union | [typescript/](../languages/typescript.md) |
| Rust | struct、enum、match、newtype | [rust/](../languages/rust.md) |
| Go | struct、型付き定数、値渡し | [go/](../languages/go.md) |

詳しくは [Data First（Forax）](data-first.md) と [書籍のまとめ](book.md) を参照。
