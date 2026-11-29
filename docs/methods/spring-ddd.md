# SpringでDDDを実装する（Walkowiak）

Maciej Walkowiak の *Implementing Domain Driven Design with Spring*（Spring I/O 2024）は、Spring で DDD を実装するときの具体的な判断をまとめている。教材の [Java 実装](../languages/java.md) と重なる点が多い。

## 戦略と戦術

- ドメインを理解する（人に聞く）
- 大きなドメインをサブドメインに分ける
- ユビキタス言語を作り、ドメインエキスパートとコードの距離を縮める
- ドメインモデルを作り、実装の詳細から分離する

ドメインモデルがカプセル化するもの: ドメイン知識、ルール、プロセス、制約、振る舞い、状態変化。

戦術的設計: Entity、Value Object、Domain Service、Factory、Aggregate、Repository。同心円状のアーキテクチャ（Onion / Hexagonal / Clean）と組み合わせることが多い。

## Anemic モデルとの違い

伝統的な技術レイヤーでは、Service が業務ロジックを持ち、Entity は単なるデータクラス（anemic）になる。小さいうちはよいが、大きくなると Service の責務が不明確になり保守しづらい。

## Demo での判断

- `spring-modulith` を使う。
- `Repository` を `domain` パッケージに置く。
- ドメイン Entity を JPA から純粋に保つ方法は 2 つある。
  1. `infrastructure` に `BookEntity` を置き、ドメイン Entity と相互変換する。
  2. ドメイン Entity に JPA アノテーションを付ける（`@EmbeddedId`、`@Embedded`、`@AttributeOverride`）。Hibernate 用に引数なしコンストラクタ（package-private）が必要になるのは受け入れる。
- `BookService` のような巨大 Service ではなく、UseCase クラス（`RegisterBook`）で業務ロジックを実行する。
- ドメイン Entity の生成時に Repository を渡し、状態を検証する。

```java
public Loan(Copy copyId, UserId userId, LoanRepository loanRepository) {
    Assert.isTrue(loanRepository.isAvailable(copyId), "Not available");
}
```

## モジュール間の連携

`spring-modulith` のテストで、パッケージ間の違反（強い結合）を検出する。パッケージをまたぐ呼び出しには、`AbstractAggregateRoot<>` でイベントを登録し、Entity 更新時に発行する方法がある。

```java
@ApplicationModuleListener
public void handle(LoanCreated event) {
    Copy copy = copyRepository.findById(new Copy(event.copyId().id()));
    copy.makeUnavailable();
    copyRepository.save(copy);
}
```

注意点:

- イベントは別トランザクションになるため、結果整合性になる。
- 受信側はイベント型（`LoanClosed`、`LoanCreated`）に依存する。
- イベントは `registerEvent` の直後ではなく、`repository.save` の後に発行される。

## この教材との対応

| Walkowiak の判断 | このリポジトリ |
| --- | --- |
| UseCase クラス | `CancelTicketOrder`、`CreateOrderUseCase` |
| Repository をドメインに近く | `JdbcBookings`、`Orders` |
| モジュール検証 | `ModuleTest`（`ApplicationModules.verify()`） |
| イベントで連携 | `CheckoutCompleted`、`Confirmations` |
| 純粋な判断 | `CancellationPolicy.decide` |

## 参考

- [発表（YouTube）](https://youtube.com/watch?v=VGhg6Tfxb60)
- [サンプルコード](https://github.com/maciejwalkowiak/implementing-ddd-with-spring-talk)
- [スライド](https://speakerdeck.com/maciejwalkowiak/implementing-domain-driven-design-with-spring)
- ノート: [l-lin/technical-notes](https://l-lin.github.io/programming-languages/java/spring/DDD-with-spring)
