# Functional Core / Imperative Shell

Functional Core, Imperative Shell（FCIS）は、**判断と計算**を副作用のない純粋関数に閉じ込め、**入出力・状態変更・通信**を外側の Shell に押し出す設計です。Gary Bernhardt の *Boundaries* に由来し、Google の Testing Blog も 2025 年 10 月にテスト容易性の手法として紹介している。

中心の問いは「Service をどう分けるか」ではなく、**「この処理のうち、どの部分が値を入力に値を返すだけか」**である。FCIS は言語に依存しない。Java、Python、TypeScript、Rust、Go のどれでも同じ境界を引ける。

## 2つの層

| Functional Core | Imperative Shell |
| --- | --- |
| 業務ルール、金額計算、状態遷移の判定 | DB の読み書き、HTTP、ファイル、メール |
| 入力検証（値への変換） | 現在時刻・乱数の取得 |
| 不変データの変換 | トランザクション、ロック、再試行 |
| 純粋関数 | 副作用の実行と結果の永続化 |
| Mock 不要の単体テスト | Integration Test と最小限の Mock |

```
Shell:   データを読む（DB / API / 時計）
             │
Core:    純粋関数で判断する（Order + now → Decision）
             │
Shell:   判断に従って永続化・通知する
```

Shell は Core を呼ぶが、Core は Shell を知らない。依存の向きは常に内側（Core）へ向かう。

## なぜ Mock が減るのか

注文取消を、判断と副作用が混ざった Service で書くと、返金額を 1 つ確かめるだけで Repository、決済 API、在庫 API、通知 API、Clock の 5 つを用意することになる。

判断を純粋関数にすると、入力は `Order` と `Instant` だけになる。時刻を引数で受け取るため Clock の Mock も要らない。DB も Spring Context も起動しない。

```java
sealed interface Decision {
    record Approve(long refundYen) implements Decision {}
    record Reject(String reason) implements Decision {}
    record AlreadyCancelled() implements Decision {}
}

static Decision decide(Order order, Instant now) {
    if (order.state() == State.CANCELLED) return new AlreadyCancelled();
    if (order.state() == State.SHIPPED) return new Reject("already_shipped");
    var elapsed = Duration.between(order.placedAt(), now);
    if (elapsed.compareTo(Duration.ofHours(24)) < 0) {
        return new Approve(order.amountYen());
    }
    return new Approve(order.amountYen() * 80 / 100);
}
```

同じ判断を Python、Rust、Go でも書ける。どれも **時計・DB・HTTP を引数に取らない**。

```python
@dataclass(frozen=True)
class Approve:
    refund_yen: int

@dataclass(frozen=True)
class Reject:
    reason: str

@dataclass(frozen=True)
class AlreadyCancelled:
    pass

def decide(order: Order, now: datetime) -> Approve | Reject | AlreadyCancelled:
    if order.state is State.CANCELLED:
        return AlreadyCancelled()
    if order.state is State.SHIPPED:
        return Reject("already_shipped")
    elapsed = now - order.placed_at
    if elapsed < timedelta(hours=24):
        return Approve(order.amount_yen)
    return Approve(order.amount_yen * 80 // 100)
```

```rust
pub fn decide(order: &Order, now_secs: i64) -> Decision {
    match order.state {
        OrderState::Cancelled => Decision::AlreadyCancelled,
        OrderState::Shipped => Decision::Reject { reason: Rejection::AlreadyShipped },
        OrderState::Paid if now_secs - order.placed_at_secs < DAY_SECS =>
            Decision::Approve { refund_yen: order.amount_yen },
        OrderState::Paid =>
            Decision::Approve { refund_yen: order.amount_yen * 80 / 100 },
    }
}
```

実装は [Java](../languages/java.md)、[Python](../languages/python.md)、[Rust](../languages/rust.md)、[Go](../languages/go.md) にある。

## 境界はどこに引くか

| 副作用 | Core に渡す形 | Shell が行うこと |
| --- | --- | --- |
| 現在時刻 | `Instant` / `time.Time` | 時計から取得して引数にする |
| 乱数・ID | 生成済みの値 | UUID や連番を発行する |
| DB | 読み込んだ不変データ | ロック、読み書き、トランザクション |
| 外部 API | 結果（成功・拒否・不明） | 呼び出し、タイムアウト、再送、照合 |
| 設定 | 値 | 環境変数や Config から解決する |

境界を間違えると FCIS は失敗する。よくあるのは次の 3 つ。

- **Shell が太る**: Core に渡す前に大量のデータを組み立てると、判断に必要な文脈が Shell に漏れる。Core に渡す値を小さく保ち、何が必要かを先に決める。
- **時刻を Core で取る**: `Instant.now()` を Core で呼ぶとテストが不安定になる。必ず引数にする。
- **並行性まで Core に入れる**: 残席の同時更新、ロック、トランザクション分離は Shell の責務。純粋関数は「この値ならどう判断するか」だけを返す。

## 従来の Service との比較

| 観点 | 判断と副作用が混在した Service | Functional Core + Shell |
| --- | --- | --- |
| テストに必要なもの | Repository、API、Clock の Mock | 値だけ |
| Spring の起動 | 必要 | 不要 |
| テスト実行 | 依存の準備が要る | 即座に実行できる |
| 変更の影響 | 判断の変更が I/O の都合に引きずられる | 判断だけを独立して変えられる |
| 並行性 | Service 全体で考える | Shell に局所化できる |

ただし Shell 側の DB 更新、外部 API、トランザクションの正しさは別に検証する。FCIS は Integration Test を不要にしない。**単体テストの対象を減らし、統合テストの焦点を副作用に絞る**設計である。

## 実装との対応

| 題材 | Core | Shell | テスト |
| --- | --- | --- | --- |
| 注文取消 | `CancellationPolicy.decide` / `ticket::decide` | 台帳更新、ロック、再送 | [functional.md](../functional.md) |
| 座席予約 | `decide(remaining, limit, seats)` | 条件付き UPDATE、受付キー | [lab.md](../lab.md) |
| 注文確定 | 状態遷移関数 | 在庫・決済・配送の調整 | [composition.md](../composition.md) |

## 原典と解説

- Gary Bernhardt, *Boundaries*（FCIS の原典）
- [Google Testing Blog: Simplify your code with Functional Core, Imperative Shell](https://testing.googleblog.com/2025/10/simplify-your-code-functional-core.html)（2025年10月20日）
- [functional-architecture.org](https://functional-architecture.org/)（FCIS の解説）
- [モチヤ株式会社: ロジックは内、副作用は外](https://www.mochiya.ad.jp/)（日本語の実践解説）
- [Zenn: TypeScript で実践する FCIS](https://zenn.dev/denwaya/articles/fcis-typescript)（TypeScript の例）

次は [UseCase と命名](usecases.md)、[関数型の道具](toolbox.md)、[Functional DDD](functional-ddd.md) を読むと、どこに何を置くかが決めやすい。
