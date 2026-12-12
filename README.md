# sleep-candy-planner

[ポケスリ育成プランナー](https://ozupc.github.io/sleep-candy-planner/)

[イベント配分](https://ozupc.github.io/sleep-candy-planner/event.html)では複数匹でブースト枠を分け、必要なアメとかけらを集計できます。名前付きプランは同じブラウザで保存・再編集できます。

## 種族一覧の更新

GitHub Actions が毎日 08:17（日本時間）を目安に[攻略・検証 Wiki のポケモン一覧](https://wikiwiki.jp/poke_sleep/ポケモンの一覧)を確認します。新しい種族・姿は、個別ページに必要EXPタイプが掲載された段階で追加します。取得の障害や形式の変更で確認できない場合は、公開済みのデータを維持します。

[Update species and publish](https://github.com/ozupc/sleep-candy-planner/actions/workflows/pages.yml) から手動で確認・公開できます。公開リポジトリで60日間活動がないと、[GitHubが定期実行を停止する場合があります](https://docs.github.com/ja/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。

イベント配分の種族・姿別タイプと進化系統のデータは [nitoyon/pokesleep-tool](https://github.com/nitoyon/pokesleep-tool)（[MITライセンス](THIRD_PARTY_POKESLEEP_TOOL.txt)）をもとに更新します。
ポケモンスリープのアメ・ゆめのかけら育成プランナー
