# Strategic DDD

Strategic Domain-Driven Design（戦略的DDD）は、コードを技術レイヤーではなく**業務の概念**で整理し、ドメインエキスパートと同じ言葉でモデルを作る。Petter Holmström（Vaadin）の [DDD Part 1: Strategic Domain-Driven Design](https://vaadin.com/blog/ddd-part-1-strategic-domain-driven-design) は、Evans と Vernon の本を実務向けに整理している。

## ドメインとサブドメイン

ドメインは「組織が行う活動と、その知識、環境」の全体。広すぎるのでサブドメインに分ける。

| 種類 | 意味 | 開発の優先度 |
| --- | --- | --- |
| Core domain | 組織を他と差別化する中核。ここが弱いと事業が成り立たない | 最優先。内製する |
| Supporting subdomain | 必要だが中核ではない。組織向けの調整が要る | 既存製品を拡張して始める |
| Generic subdomain | どこでも同じ。差別化にならない | 既製品を使う |

同じサブドメインでも組織によって分類が変わる。ID 管理は、ID 管理会社にとっては core、CRM 会社にとっては generic である。

EMR（電子カルテ）の例では、患者記録が core、予約が差別化ポイントなら予約も core、ファイル保管と ID 管理は generic になる。

## 問題空間と解決空間

- **問題空間**: どんな業務問題を解くか。サブドメインはここに属する。
- **解決空間**: どう解くか。より技術的で、Bounded Context がここに属する。

## ユビキタス言語

ドメインエキスパートと開発者が一貫して使う言葉。用語集、業務フロー図、状態遷移図、コードの命名に現れる。うまく説明できない概念があれば、言語とモデルに欠けがあるサイン。ドメインエキスパートの積極的な参加が必須。

## Bounded Context

ユビキタス言語の一部（方言）が常に一貫する境界。1 つのサブドメインに複数の Bounded Context があることも、1 つの Context が複数のサブドメインにまたがることもある。

実装はマイクロサービスでもよいが、モノリス内のモジュールでもよい。この教材の `orders`、`inventory`、`shipping`、`notification`、`checkout` は、モノリス内の Bounded Context と見なせる。

## 上流と下流

Context 間の関係は、上流（upstream）と下流（downstream）で表す。上流は下流に影響を与え、下流は上流に依存する。同じ Context が相手によって上流にも下流にもなる。

## Context Map と統合パターン

| パターン | 関係 |
| --- | --- |
| Partnership | 両チームが協力し、インターフェースを共同で進化させる |
| Shared Kernel | 小さな共通コードを共有する。変更は相談し、CI で守る |
| Customer-Supplier | 上流が supplier、下流が customer。上流は下流の要望を考慮する |
| Conformist | 下流が上流のモデルにそのまま従う |
| Anticorruption Layer | 下流が変換層を置き、上流の変更から自分を守る |
| Open Host Service | 安定したプロトコルで外部に公開する |
| Published Language | 文書化された言語（XML など）で入出力する |
| Separate Ways | 統合しない。下流が必要な機能を自前で持つ |

## なぜ戦略的DDDが重要か

- 境界を作れる。スコープクリープを防ぎ、小さな部分に集中できる。
- すべてを説明する巨大なモデルを探さなくてよい。複数の小さなモデルを認める。
- 価値の大きい core domain に投資できる。

## 注意

サブドメインや Bounded Context を見つけること自体が目的になると、存在しない境界を探してしまう。まず **1 つの core domain と 1 つの Bounded Context** から始め、モデリングを丁寧に行う。必要なら後から分かれる。

## この教材との対応

| 戦略的DDD | このリポジトリ |
| --- | --- |
| サブドメイン | 予約、注文、在庫、決済、配送、通知 |
| Bounded Context | `booking`、`orders`、`inventory`、`shipping`、`notification`、`checkout` |
| Context Map | [機能の分割と合成](../composition.md) の依存表 |
| 統合パターン | 公開 API、イベント、別プロセスの決済（ACL 相当） |
| ユビキタス言語 | `PAID`、`APPROVED`、`SCHEDULED` を Context ごとに区別 |

## 参考

- [Vaadin: DDD Part 1](https://vaadin.com/blog/ddd-part-1-strategic-domain-driven-design)
- Eric Evans, *Domain-Driven Design*
- Vaughn Vernon, *Implementing Domain-Driven Design*
- [機能の分割と合成](../composition.md)
