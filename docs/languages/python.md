> このページはリポジトリの [`python/README.md`](https://github.com/hjosugi/architecture/blob/main/python/README.md) をサイト用に整形したものです。

# Python / FastAPIで設計する

FastAPIで取消だけを分けるなら、モジュールレベルの `cancel_order(db, order_id)` をUseCaseにできる。HTTPの入口にはAPIRouter、判断の結果には小さなdataclassを使う。アダプターを差し替える予約機能ではProtocolを使い、SQLiteの具象型を直接受け取る取消と比較できる。

## まず読むファイル

| 業務 | Pythonの入口 | この形にした理由と代価 |
| --- | --- | --- |
| 案内文の編集・検索 | [catalog/notes.py](https://github.com/hjosugi/architecture/blob/main/python/api/catalog/notes.py) | 小さな関数が入力検証とパラメーター化SQLを担当。分岐が育ったら業務判断を抽出する |
| 座席予約 | [booking/rules.py](https://github.com/hjosugi/architecture/blob/main/python/api/booking/rules.py)・[booking/reserve.py](https://github.com/hjosugi/architecture/blob/main/python/api/booking/reserve.py) | 同じ仕様を関数、集約、小さなPortで比較。Protocolは型検査を別途走らせるときに効く |
| 既払い注文の取消 | [tickets/policy.py](https://github.com/hjosugi/architecture/blob/main/python/api/tickets/policy.py)・[tickets/cancel.py](https://github.com/hjosugi/architecture/blob/main/python/api/tickets/cancel.py) | `decide`はUTCの時刻と不変の入力だけで結果を返す。ルーターとDB処理は同じスライスに収めた |
| 予約集計 | [reporting/projection.py](https://github.com/hjosugi/architecture/blob/main/python/api/reporting/projection.py) | 遅延を許容してイベントから集計を構築。配信と適用の間で停止し得るのでイベントIDを記録する |
| 模擬決済サービス | [payment-provider/app.py](https://github.com/hjosugi/architecture/blob/main/python/payment-provider/app.py) | 本体とは別プロセス・別SQLite。応答喪失を再現できる分、起動・観測する対象は増える |

## Mockを減らす場所

`Order(State.PAID, 1001, placed)` と `placed + timedelta(days=1)` を `decide` に渡すと `Approve(800)` が返る。FastAPIもClockのMockも不要。HTTPの型やタイムゾーン情報は境界で検証し、純粋関数にはタイムゾーン付き時刻を渡す。`frozen=True`は入れ子のすべてを不変にする指定ではないため、この例の入力は列挙値・整数・datetimeに限った。[純粋関数のテスト](https://github.com/hjosugi/architecture/blob/main/python/api/tests/test_cancellation.py)・[FastAPIのルーター](https://fastapi.tiangolo.com/tutorial/bigger-applications/)

副作用側は `BEGIN IMMEDIATE` の中で注文を読み、台帳に追記し、状態を変更する。既に取消済みなら既存台帳を読む。SQLiteは他の注文への書き込みも待たせるので、多数の独立注文を並行処理する性能は別のDBで測る。ストアクレジットの記帳後、注文更新で例外を発生させるテストでは、両方がロールバックされることを実DBで確認する。[SQLiteトランザクション](https://www.sqlite.org/lang_transaction.html)・[テスト](https://github.com/hjosugi/architecture/blob/main/python/api/tests/test_cancellation.py)

## 操作の順番もテストする

金額の境界値テストに加え、`取消`、`応答を受け取らず同じ処理を終える`、`DBハンドルを作り直す`の長さ3の操作列を全列挙する。2種類の注文で計54履歴。各ステップで簡単な参照モデルとDBの状態・台帳の金額および件数を比較する。注文を再送したときだけ二重返金する変更は、最初の1リクエストのテストでは発見できない。この実験は単一プロセスで接続を再作成する。別プロセスの停止・再起動はcheckoutで検証する。[モデルベースのテスト](https://github.com/hjosugi/architecture/blob/main/python/api/tests/test_cancellation_sequences.py)・[Hypothesisのstateful testing](https://hypothesis.readthedocs.io/en/latest/stateful.html)

## 再現する

リポジトリルートからPython 3.12以上で実行する。サンプルのテストでは標準のunittestを使う。

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r python/api/requirements.txt
(cd python/api && python -m unittest discover -s tests -v)
python qa/verify.py python
```

手動で試すときは `(cd python/api && python -m uvicorn app:app --host 127.0.0.1 --port 8000)` で起動し、別端末で `curl -s -X POST http://127.0.0.1:8000/ticket-orders/late/cancel`。レスポンスはJavaと同じ `{"orderId":"late","refundYen":800}`。
