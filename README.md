# アプリケーション設計の比較

Java / Spring、Python / FastAPI、TypeScript / Next.jsで、研修予約・教材の注文・取消を実装した。単純なCRUD、業務判断、複数モジュールの調整に、それぞれどの程度の設計が必要かを実行して比べられる。調査日 2026年11月29日。[GitHub Pagesで読む](https://hjosugi.github.io/architecture/)

## 言語から選ぶ

| 言語・フレームワーク | 実装で確かめること |
| --- | --- |
| [Java / Spring](java/README.md) | JdbcClientから始め、返金判断だけを純粋関数にする。Spring Modulithで境界を検証し、checkoutで別プロセスの決済を再開する |
| [Python / FastAPI](python/README.md) | APIRouter、dataclass、関数のUseCase。SQLiteでロールバック、並行再送、モデルに基づく54履歴を試す |
| [TypeScript / Next.js](typescript/README.md) | Server Actionで取消を送り、unionで確定・拒否・結果不明を描画。実ブラウザーから両方のAPIに接続する |

## 設計から選ぶ

| 読みたいこと | 資料 |
| --- | --- |
| CRUDから独立デプロイまで、10のユースケース | [手法別のメリットとデメリット](docs/choices.md) |
| 在庫、注文、決済、配送、通知を組み合わせる | [機能の分割と合成](docs/composition.md) |
| 取消だけにUseCaseを置く、Mockを減らす、関数型を導入する | [FCISと追加の設計手法](docs/functional.md) |
| Google・Netflix・Shopifyの事例、2025〜2026年の論文と限界 | [研究と企業事例](docs/evidence.md) |
| 同時実行、再送、障害復旧、ブラウザーE2E | [起動・検証手順](docs/lab.md) |

最短でAPIを試すには以下を実行する。各方式に一時DBを作る。シミュレーターの課金とストアクレジット返金はローカルで完結する。

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r python/api/requirements.txt
python qa/verify.py python
```

調査サイトは静的HTMLで、バックエンドの起動は不要。Pagesに掲載するHTMLの再生成は [サイトの更新](docs/publishing.md) を参照。
