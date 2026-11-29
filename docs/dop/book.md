# 書籍のまとめ: Data-Oriented Programming in Java

Chris Kiehl の *Data-Oriented Programming in Java*（Manning）は、Java でデータ中心の設計を実践するための本である。サンプルコードは [chriskiehl/Data-Oriented-Programming-In-Java-Book](https://github.com/chriskiehl/Data-Oriented-Programming-In-Java-Book) に章ごとに置かれている（Gradle、`src/test/java/dop/chapterNN`）。

## 主張

> Data-orientation doesn't replace object orientation. The two work together and enhance each other.

「representation is the essence of programming」。ドメインのデータをうまく捉えられれば、残りのシステムは自然に決まる。目的は**不正な状態を表現できないようにすること**であり、コードが「消える」ことを重視する。

## 章の構成

| 章 | テーマ | この教材との関係 |
| --- | --- | --- |
| 1 | Data Oriented Programming | データ中心の考え方 |
| 2 | Data, Identity, and Values | 同一性と値、record |
| 3 | Data and Meaning | 型に意味を持たせる |
| 4 | Representation is the Essence of Programming | 表現の選択が理解を決める |
| 5 | Modeling Domain Behaviors | 振る舞いを関数として表す |
| 6 | Implementing the domain model | ドメインモデルの実装 |
| 7 | Guiding the design with properties | 性質から設計を導く |
| 8 | Business Rules as Data | 業務ルールをデータにする |
| 9 | Refactoring Towards Data | データ中心へのリファクタリング |
| 10 | Data Oriented Architecture | アーキテクチャ |
| 11 | Data Oriented Testing | テスト |
| 12 | Writing Integration Tests | 統合テスト |

## 読むときのポイント

- 各リストは本の Listing 番号と対応している。Javadoc に番号がある。
- クラス名は本と異なることがある（`ScheduledTask` → `ScheduledTaskV2` など）。Java は同じクラスを何度も再定義できないため。
- UTF-8 の図やコメントが多い。エディタを UTF-8 にする。
- テストは `gradle test --tests 'dop.chapter02.Listings'` のように章単位で実行する。

## この教材への適用

| DOP の考え方 | 本教材の実装 |
| --- | --- |
| record で値を表す | `Order`、`Receipt` |
| sealed + パターンマッチ | `Decision`、`Outcome` |
| 業務ルールをデータにする | `Rules.java` の 4 方式 |
| 不正な状態を排除 | `GroupSize`、`Payment` |
| 純粋関数でテスト | Rust / Go / Python の `decide` |

## 参考

- [書籍のコード](https://github.com/chriskiehl/Data-Oriented-Programming-In-Java-Book)
- [Manning](https://www.manning.com/books/data-oriented-programming-in-java)
- [Data First（Forax）](data-first.md)
