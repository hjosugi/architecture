# 論文・企業事例から何を採用するか

確認日 2026年11月29日。2026年の学会・ジャーナルから、設計判断に結び付く観測結果、比較条件、限界を選んだ。先行研究は発表年を明記する。対象はアプリケーションの分割、変更、障害回復であり、文献の選定は系統的レビューではない。企業の導入例は記事に書かれたチームと用途に帰属させる。

## 論文を実装の判断に結び付ける

| 年・出典 | 何を対象に何が分かったか | この設計への適用 | 限界 |
| --- | --- | --- | --- |
| 2026年11月14日オンライン公開、Information and Software Technology『Domain-Driven Design in practice』 | GitHubの候補11,742件から2,502リポジトリを選別。LayeredとCleanが多く、25.3%で業務文脈がメタデータ・文書に明記されていなかった | フォルダー形状の模倣より先に「誰の、どの業務か」をREADMEと受入例に書く | 公開OSSの採掘、ラベル付けにLLMを使用。採用頻度・継続年数からDDDの生産性効果や適用割合は導けない。[出版社](https://www.sciencedirect.com/science/article/pii/S0950584926003812)・[著者所属大学](https://research.wur.nl/en/publications/domain-driven-design-in-practice-a-large-scale-empirical-characte/) |
| 2026年、ECSA Research『Multi-View Evaluation of Microservice Decompositions via Bounded Context and Data Ownership Metrics』 | 3システムで各約250分割案を評価。文脈の混在を測るBCAと、トランザクショナルなデータ所有違反を測るDOは、結合度等では捉えにくい別の特徴を示す | Modulithの依存検証と「誰がどのテーブルを書くか」の表を併用する | 3システムと専門家判断による初期評価。パッケージ間依存の最小化だけで最適境界を決められない。[学会発表](https://conf.researchr.org/details/ecsa-2026/ecsa-2026-technical-track/32/Multi-View-Evaluation-of-Microservice-Decompositions-via-Bounded-Context-and-Data-Own) |
| 2026年、ECSA Research『Exploring the Deployment Design Space of Microservice Applications』 | 固定負荷での基準実行から呼び出し関係を重み付きグラフ化。境界を越える通信と、同居時の資源競合を比較。一つの代表アプリで通信負荷時の遅延傾向を観察 | 決済先を切り出す前に、1注文あたりの往復回数と独立スケールの必要性を測る | 代表アプリ1件・特定負荷。特定の配置やレイテンシを他製品へ転用できない。[学会発表](https://conf.researchr.org/details/ecsa-2026/ecsa-2026-technical-track/27/Exploring-the-Deployment-Design-Space-of-Microservice-Applications) |
| 2026年、Software: Practice and Experience『Developing a Framework for the Quality-Driven Migration to Microservices』 | アーキテクチャ品質目標を起点にした移行手法を、実務者19人と産業事例2件で評価 | 独立配備、失敗範囲、変更リードタイムなど、移行前に達成条件を一つ決めて検証する | 手法の有用性に関する評価と少数事例。共通の投資対効果を実証した実験ではない。[論文](https://doi.org/10.1002/spe.70062) |
| 2026年、CIDR『Consistency and Correctness in Data-Oriented Workflow Systems』 | Stonebrakerらが、永続実行とワークフロー全体の整合性を分析。試作システムのEC負荷では低競合でトランザクショナル方式、競合や長い工程ではSagaに利点 | 即時一貫性が必要な在庫と、DB外の決済を待つ部分を区別する。補償・再開は別々にテストする | 試作システムと指定負荷での結果。任意の外部決済やメールのexactly-onceを保証するものではない。[論文・実験概要](https://www.vldb.org/cidrdb/2026/consistency-and-correctness-in-data-oriented-workflow-systems.html) |
| 2026年、OSDI『Distributed Speculative Execution for Resilient Cloud Applications』 | LiらのlibDSEは永続化を一部先送りし、障害時に修復する。永続化待ちが支配的な対象で既存方式よりエンドツーエンド遅延を最大約1桁低減 | 本番で永続化待ちが支配的かを計測する。この教材は状態を継続保存する通常の方式を採用 | 最大値であり、全アプリ平均や一般のRDB更新速度ではない。研究ランタイムの導入には実装と運用の評価が必要。[USENIX](https://www.usenix.org/conference/osdi26/presentation/li-tianyu) |
| 2026年、ICST『Systematic API Testing Through Model Checking and Executable Contracts』 | RibeiroらがTLA+でAPIの状態を記述し、IcePickで操作列を生成。EvoMasterベンチマークで複数操作を経て現れる不具合を検出 | 取消→再送で返金台帳が1件であることを参照モデルで確認。教材は標準ライブラリで小さな履歴を全列挙する | 対象は構築したモデルの状態空間。モデルが省いた業務規則は検証できない。[学会発表](https://conf.researchr.org/details/icst-2026/icst-2026-research/43/Systematic-API-Testing-Through-Model-Checking-and-Executable-Contracts)・[著者版](https://arxiv.org/abs/2604.08633) |
| 2025年、Frattini・Frattini『Adopting Use Case Descriptions for Requirements Specification』 | グローバル企業1社の業務要件1,188件、ユースケース1,192件を調査し、定型記述273件を手作業で評価。実務と教科書の差があり、実務上の影響が確認された観点は限られた | テンプレート記入量より、応答不明・重複・在庫不足を関係者が判断できる例を書く | 1社の観察研究。すべてのユースケース記法の優劣は決まらない。[大学の掲載情報](https://research.chalmers.se/en/publication/548959)・[著者版](https://arxiv.org/abs/2506.13303) |
| 2024年、SATrends『Modular Monolith: Is This the Trend in Software Architecture?』 | Su・Liが実務者資料を系統的に調べ、3フレームワークと4事例を特定 | 単一配備と論理モジュールの独立を組み合わせる選択肢の歴史的位置を理解する | グレー文献のレビュー。普及率やマイクロサービスに対する因果的な性能優位を示すデータではない。[大学リポジトリ](https://oulurepo.oulu.fi/handle/10024/51815)・[著者版](https://arxiv.org/abs/2401.11867) |

## Google・Netflix・Shopifyが実際に解いた問題

| 組織・公表時点 | 導入・公開された範囲 | 取り入れられる判断 | 導入コスト・読み取りの限界 |
| --- | --- | --- | --- |
| Google、Zanzibar、USENIX ATC 2019 | Googleの複数製品が使う共通認可。論文では3年間の本番運用でp95が10ms未満、可用性99.999%超と報告 | 複数製品で同じポリシーと一貫性が求められる能力には、独立サービス化の動機がある | 認可に特化したデータモデル・整合性・運用能力が前提。Googleの全業務APIがDDDやHexagonalを採用する根拠にはならない。[USENIX](https://www.usenix.org/conference/atc19/presentation/pang) |
| Google、Service Weaver、2023 | Googleチームが公開したGo向けフレームワーク。コンポーネントを1バイナリに記述し、配備時の配置を選ぶ | ソースコードの境界とプロセスの境界を別々に考える。教材では多数のモジュールを一つのSpringアプリに含める | フレームワークの公開・設計提案。Google全社の標準やSpring/FastAPI向け製品という意味はない。[Google公式](https://opensource.googleblog.com/2023/03/introducing-service-weaver-framework-for-writing-distributed-applications.html?m=0) |
| Google、API Improvement Proposals | AIP-121が公開APIのリソース指向設計を定義。APIの利用者にとって安定したリソースと操作を表現 | 受付番号・取得できる状態・再送応答を利用者から見た契約にする。内部は変更可能 | APIの設計指針は内部の集約やディレクトリを規定しない。この教材のAPIはAIP準拠を宣言していない。[公式仕様](https://google.aip.dev/121) |
| Netflix、Studio Workflows、2020 | 制作管理アプリがgRPC、JSON API、GraphQL等に分散したデータを利用。既存データ源の入れ替えに備えHexagonalを採用 | 変更が見えている境界に意味のあるポートを置く。本例なら決済先の応答とドメイン状態の変換 | アダプターの実装・契約テストが必要。動画再生基盤全体での採用という主張はできない。[Netflix TechBlog](https://netflixtechblog.com/ready-for-changes-with-hexagonal-architecture-b315ec967749) |
| Netflix、SpinnakerのCloud Operations、2025年12月 | Temporal採用の経緯を公開。対象の一時的なデプロイ失敗率が4%から0.0001%に低下したと報告 | 外部状態の変更・進捗確認・再試行を明示する。台帳確定後の応答喪失を試験する | Netflixチームによる特定システムの改善値。一般APIの失敗率、全社の障害率、Temporal単体の普遍的効果ではない。[Netflix TechBlog](https://netflixtechblog.com/how-temporal-powers-reliable-cloud-operations-at-netflix-73c69ccb5953) |
| Shopify、コアモノリス、2019・2020 | 単一コードベースを業務コンポーネントに分け、Packwerkの静的参照チェックをPRに組み込んだ | 境界を説明したら、壊したときにテストも落ちるようにする。本例のSpring ModulithとPython import検査が対応 | 静的参照だけで動的アクセスや共有DBまで守れない。記事は当時の移行経過。[設計の背景](https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity)・[移行の経過](https://shopify.engineering/shopify-monolith) |

## 2026年の更新で実装に関係する点

Spring Boot 4.2.0とSpring Modulith 2.2.0は2026年11月19日に正式公開された。Modulith 2.2では既定でリスナーの業務変更とイベント完了マークが同じリスナーTXに参加し、失敗と再試行を打ち切った状態も区別できる。外部のメール・決済事業者はこのDBトランザクションに参加しない。実装はJDK 21、Boot 4.2.0、Modulith 2.2.0に固定した。[Bootの発表](https://spring.io/blog/2026/11/19/spring-boot-4-2-0-available-now/)・[Modulithの発表](https://spring.io/blog/2026/11/19/spring-modulith-2-2-ga-2-1-3-and-2-0-10-released/)

FastAPIは0.165.0を使用。APIRouterでfeatureごとにHTTP入口を構成する。ルーターはコード整理の仕組みで、各機能が他の機能のDBを直接操作することまでは制限しない。[配布版](https://pypi.org/project/fastapi/0.165.0/)・[公式ガイド](https://fastapi.tiangolo.com/tutorial/bigger-applications/)

Next.jsは16.4.6、Reactは19.3.1を使用。App RouterのServer Componentがバックエンドから直接読み、Server Actionがフォーム更新を受ける。Server Componentから自アプリのRoute Handlerを経由するとHTTP往復が増える。ブラウザー以外にも独立したHTTP契約を公開したい場合にRoute Handlerが候補になる。[Next.jsリリース](https://github.com/vercel/next.js/releases/tag/v16.4.6)・[BFFガイド](https://nextjs.org/docs/app/guides/backend-for-frontend)・[更新処理](https://nextjs.org/docs/app/getting-started/mutating-data)

DDD、Hexagonal、Saga、ユースケース駆動には長い歴史がある。近年の違いは、境界をテストできる道具、データ所有と配置条件を測る研究、障害後の再実行を支える仕組みに表れている。この教材で試せるのはローカルでの動作と障害回復であり、上記研究の性能再現や企業規模の負荷試験は含まない。
