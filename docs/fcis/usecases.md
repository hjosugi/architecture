# UseCase と命名

「Service か UseCase か」は名前の問題ではなく、**何を 1 つの変更単位として扱うか**の問題である。全部に UseCase を置くとファイルだけが増える。複雑になったパッケージだけに置く方がよい。

## interface であることを名前で示すか

Java には「これは interface です」と示す統一的な接尾辞はない。`IOrderService` や `OrderServiceInterface` より、**アーキテクチャ上の役割**を名前に出す方が有益である。

| 接尾辞 | 典型 | 意味 |
| --- | --- | --- |
| `Api` | `OrderApi` | モジュールが公開する契約 |
| `Port` | `PaymentPort` | 外部依存との境界 |
| `Spi` | `PaymentSpi` | 拡張実装者向けの契約 |
| `Service` | `OrderService` | 業務処理・調整 |
| `Adapter` | `StripePaymentAdapter` | 外部システムの実装 |
| `Controller` | `OrderController` | HTTP の入口 |
| `Repository` | `OrderRepository` | 永続化 |
| `Client` | `PaymentClient` | 外部 API 通信 |
| `Policy` | `CancellationPolicy` | 業務上の判断（副作用なし） |
| `Calculator` | `PriceCalculator` | 計算（副作用なし） |
| `Validator` | `OrderValidator` | 検証 |
| `Decider` | `BookingDecider` | 状態とコマンドから結果を決める |
| `Reducer` | `OrderReducer` | イベントから次の状態を返す |
| `Transformer` | `ReceiptTransformer` | データ変換 |
| `Planner` | `CheckoutPlanner` | 実行計画の生成 |
| `Executor` | `CheckoutExecutor` | 計画の実行 |
| `Request` / `Response` | `CreateOrderRequest` | 入出力のデータ |
| `Result` | `OrderResult` | 処理結果 |
| `Event` | `OrderPaid` | 発生した事実 |
| `Command` | `CancelOrder` | 状態変更の指示 |
| `Query` | `OrderSummaryQuery` | 検索条件・検索処理 |

## interface と実装の組み合わせ

| interface | 実装 | 使いどころ |
| --- | --- | --- |
| `OrderService` | `OrderServiceImpl` | 一般的な実装分離 |
| `OrderApi` | `OrderService` | モジュールの公開 API |
| `CreateOrderUseCase` | `CreateOrderService` | ユースケースの契約 |
| `PaymentPort` | `StripePaymentAdapter` | Hexagonal |
| `PaymentGateway` | `HttpPayments` | 外部連携 |
| `PricingStrategy` | `SeasonalPricingStrategy` | アルゴリズムの交換 |

`Impl` は実装の特徴を何も伝えない。複数実装があるなら `JdbcOrderRepository`、`StripePaymentAdapter` のように**方式**を名前に含める。

## Service と UseCase の責務

| 接尾辞 | 責務 | 副作用 |
| --- | --- | --- |
| `Service` | モジュールの公開処理・オーケストレーション | あり |
| `UseCase` | 特定の業務フローの実行 | あり得る |
| `Policy` | 業務上の判断 | 原則なし |
| `Calculator` | 計算 | なし |
| `Validator` | 検証 | 原則なし |
| `Decider` | 状態や処理内容の決定 | なし |
| `Reducer` | 状態遷移 | なし |
| `Transformer` | データ変換 | なし |
| `Planner` | 実行計画の生成 | 原則なし |
| `Executor` | 計画の実行 | あり |

`OrderService` を公開窓口（Facade）にし、複雑な処理を各 UseCase に委譲できる。ただし委譲だけの層を増やさない。公開窓口が不要なら Controller から UseCase を直接呼んでよい。

```java
@Service
class OrderService {
    private final CreateOrderUseCase createOrder;
    private final CancelOrderUseCase cancelOrder;

    OrderResult create(CreateOrderRequest request) {
        return createOrder.execute(request);
    }

    void cancel(long orderId) {
        cancelOrder.execute(orderId);
    }
}
```

## 設計の成熟度を機能ごとに変える

すべての機能を同じ構成にする必要はない。

| レベル | 例 | 構成 |
| --- | --- | --- |
| 1. 単純な CRUD | `category/` | Controller + Service + Repository |
| 2. 業務ルールが増加 | `pricing/` | `PriceCalculator`、`DiscountPolicy` を抽出 |
| 3. ユースケースが複雑化 | `order/cancel/` | `CancelOrderUseCase` + `CancellationPolicy` |
| 4. 高度なドメイン設計 | `payment/` | Api + internal（domain / port / adapter） |

```
order/
├── OrderApi.java
└── internal/
    ├── OrderService.java
    ├── create/
    │   ├── CreateOrderUseCase.java
    │   └── OrderValidator.java
    └── cancel/
        ├── CancelOrderUseCase.java
        ├── CancellationPolicy.java
        └── CancellationDecision.java
```

[実装の Java](../languages/java.md) では、取消だけが専用の UseCase を持つ。案内文の CRUD には UseCase を置いていない。この非対称が意図である。

## どの問題にどの設計を入れるか

| 発生している問題 | 導入する設計 |
| --- | --- |
| 単純な CRUD | Controller + Service + Repository |
| Service の条件分岐が増加 | Functional Core |
| 計算ロジックが複雑 | Calculator・純粋関数 |
| 業務上の判断が複雑 | Policy・Decider |
| Mock が多すぎる | Logic と Effect の分離 |
| 無関係な依存が増加 | UseCase 分割 |
| Service が巨大化 | Vertical Slice |
| 状態遷移が複雑 | State Machine・Reducer |
| 外部サービスの交換が必要 | Port・Adapter |
| ドメインモデルが複雑 | DDD |
| 複数機能の組み合わせ | Orchestration |
| 長時間処理・補償処理 | Workflow・Saga |

判断基準は「設計の複雑性をビジネスの複雑性に比例させる」こと。先に純粋関数で抜けないかを試し、それでもフローが複雑なら UseCase を置く。
