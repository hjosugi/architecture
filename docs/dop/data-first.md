# Data First（Forax）

Rémi Forax の *Data Oriented Programming in Java*（Nantes JUG、2022年12月）は、Java の型機能を使って「データを先に考える」設計を説明する。スライドの主張はシンプルである。

> Data are more important than code. When data change, the compiler helps.

## Java の進化

- Java は OOP（1995）
- 型パラメータ（2004）
- ラムダ（2014）
- record、switch 式、sealed、パターンマッチ、Virtual Threads（近年）

Forax は「API（interface）はコードより重要」と述べる。データの形が API を決め、API が変更の影響範囲を決める。

## record と sealed

```java
interface Vehicle { int price(); }
record Car(int seats) implements Vehicle {
    public int price() { return 10 * seats; }
}
record TowTruck(Vehicle vehicle) implements Vehicle {
    public int price() { return 20 + vehicle.price(); }
}
```

これは OOP 的で、データを先に考えていない。`price` を外部関数にすると、コンパイラは `instanceof` の分岐漏れを検出できない。

```java
sealed interface Vehicle permits Car, TowTruck {}
record Car(int seats) implements Vehicle {}
record TowTruck(Vehicle vehicle) implements Vehicle {}

static int price(Vehicle vehicle) {
    return switch (vehicle) {
        case Car car -> 10 * car.seats();
        case TowTruck truck -> 20 + price(truck.vehicle());
    };
}
```

`sealed` とパターンマッチにより、**サブタイプを追加したときの分岐漏れ**をコンパイルで検出できる。これが Data First の利点である。

## 提案されている機能

- **Deconstructor**: 通常のクラスから値を取り出すパターン
- **Named Pattern**: `Optional.of(var value)` のような名前付きパターン
- **Record Pattern**: `case Car(var seats, var premium)` のようにrecordの成分を分解

これらは Scala / Kotlin の `case class` / `data class`、Standard ML の代数的データ型に由来する。

## Expression Problem

| 拡張 | 得意なスタイル |
| --- | --- |
| 新しいサブタイプを追加 | ポリモーフィズム（OOP） |
| 新しい操作を追加 | パターンマッチ（FP / DOP） |

両方を同時に得ることはできない。どちらが多いかを考えて選ぶ。データの種類が増えるなら OOP、操作が増えるなら DOP が向く。

## 実装

- [forax/dop-examples](https://github.com/forax/dop-examples)
- 本教材の Java 実装: [java/](../languages/java.md)（`Rules.java` の `sealed interface Outcome` が同じ形）

## 注意

スライドは Java の言語機能の提案を含む。Deconstructor や Named Pattern は 2026 年時点で正式仕様とは限らない。本教材は JDK 21 で動く範囲（record、sealed、switch パターン）だけを使う。
