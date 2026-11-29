> このページはリポジトリの [`typescript/README.md`](https://github.com/hjosugi/architecture/blob/main/typescript/README.md) をサイト用に整形したものです。

# TypeScript / Next.jsで設計する

取消画面が所有するのは「何を送信し、どの結果を利用者に伝えるか」。24時間の返金規則はSpringまたはFastAPIが所有する。フロントエンドに同じ80%の式を書くと、ポリシーの変更日に表示と実際の台帳が食い違う。

## 画面でのVertical Slice

| 場所 | 責務 | 利点と代価 |
| --- | --- | --- |
| [cancellations/page.tsx](https://github.com/hjosugi/architecture/blob/main/typescript/app/cancellations/page.tsx) | 取消ページの外枠をServer Componentで返す | 初期HTMLに説明を載せられる。送信と再送は操作可能な子に渡す |
| [cancellations/form.tsx](https://github.com/hjosugi/architecture/blob/main/typescript/app/cancellations/form.tsx) | 注文選択、送信中、返金済み、拒否、結果不明を表示 | 判別可能なunionで各状態の表示を追える。UIの状態から返金の成功は推測できない |
| [cancellations/actions.ts](https://github.com/hjosugi/architecture/blob/main/typescript/app/cancellations/actions.ts) | Server Actionで注文IDを検証し、固定されたAPIホストにPOST | 接続先をサーバー側に置ける。タイムアウト時は同じ注文IDで再送する |
| [cancellations/result.ts](https://github.com/hjosugi/architecture/blob/main/typescript/app/cancellations/result.ts) | 実行時には未知のJSONを受け、HTTPステータス・注文ID・整数円を検査し表示用のunionを返す | 表示判断のテストをfetchのMockなしで書ける。サーバーのI/Oは別に確かめる |
| [dashboard/page.jsx](https://github.com/hjosugi/architecture/blob/main/typescript/app/dashboard/page.jsx) | Server Componentで読み取りモデルを表示 | クエリの形を画面に合わせられる。集計更新までは受付済みの予約が見えない |

新規の取消スライスはTypeScript。既存の予約・集計画面はJavaScript/JSXで、同じApp Router内で併用する。Server Actionにも外部入力が届くので、公開アプリにする際は利用者・注文所有権の検証を置く。ローカル教材では認証を省き、公開サイトには調査とソースを掲載する。[Next.jsの更新処理](https://nextjs.org/docs/app/getting-started/mutating-data)・[Next.jsのBFF](https://nextjs.org/docs/app/guides/backend-for-frontend)

## どのテストをどこで書くか

| ケース | 確認するもの |
| --- | --- |
| 金額が0円 / 別注文のレシート / 不正な金額 | 純粋関数に値を渡す。0を正当な金額として受け取り、別注文の応答を結果不明にする |
| 確定後に応答が途切れる | Server Actionは確定を断言せず、同じ注文で再送できると伝える。元の金額の復元・二重記帳防止はバックエンドで検証する |
| SpringからFastAPIへの接続先変更 | 同じPlaywrightシナリオを両方に実行。予約、集計更新、取消の800円表示、発送済みの拒否をブラウザーで操作する |

[表示判断の単体テスト](https://github.com/hjosugi/architecture/blob/main/typescript/test/cancellation.test.mjs)・[ブラウザーE2E](https://github.com/hjosugi/architecture/blob/main/typescript/test/web-e2e.mjs)

## 再現する

Node.js 24で検証した。リポジトリルートから次を実行する。起動済みAPIを `BOOKING_API_URL` で指定し、`http://127.0.0.1:3000/cancellations` を開く。Springならポートは8080。

```bash
cd typescript
npm ci
npm test
npm run build
BOOKING_API_URL=http://127.0.0.1:8000 npm start
```
