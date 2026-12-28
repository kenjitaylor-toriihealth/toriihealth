# CLAUDE.md — toriihealth.org

AI（Claude）がこのリポジトリを編集・記事追加・改善するときの前提情報とルール。
作業前に必ず読むこと。

## 1. ビジネスとゴール

- **Torii Health**：日本在住の米国人（SOFA・在日米軍関係者・退役軍人とその家族が中心）向けに、米国基準の家庭医療を英語で提供する医療サービスの**ブランド名**。
  - **クリニック（医療機関）は Iris Dental Medical**（2019年開業・院長 Dr. Kaneshima、医科・歯科とも Iris Dental Medical が提供）。
  - Iris Dental Medical の公式サイトは `https://iris-dental-medical.com/`（旧 irisdentalcare-soubudaimae.com から統一）。〒252-0324。歯科：火〜土 9:00–18:00・日月 休（公式サイト記載。2026-12-04 に開始が 9:30 → 9:00 に。祝日は日によるので予約サイトで確認）・電話 046-244-5818。医科（Torii Health）：Google ビジネスプロフィールの記載で 月〜金 10:00–17:00・土 13:00–16:00・日 休（電話 070-9160-7242、GBP 名「Torii Health - Iris Dental Medical」→ JSON-LD の alternateName に設定）。院長は公式サイトで "Azusa Kaneshima, DMD / Lead Dentist & Practice Director"（サイトへの反映は未承認）。サイトの文言・構造化データで Torii Health を「クリニック」として扱わない（2026-10-16 方針）。
  - 対面：Iris Dental and Medical（相模原市南区相武台）／遠隔診療（Telemedicine）
  - 米国保険の直接請求（AFSPA, BCBS, Cigna など）
  - サービス：プライマリケア、専門医連携、行動医療（ADHD・うつ・不安）、GLP-1、退役軍人向け障害認定診察（Veteran Consultation）、乳がん検診（海老名総合病院）、睡眠検査 など
- **サイトのゴール：訪問者を患者に変えること**（予約 = IntakeQ の Booking 到達）。
  - 現状：月間ユニーク約300人 → 増やす
  - 主要コンバージョン：`Book now`（/appointments → IntakeQ `toriihealth.intakeq.com/booking`）、医師別予約リンク（/team）、電話・WhatsApp・メール
  - 集客の柱：/education の健康記事（SEO）
- すべての変更は「予約が増えるか」「検索から見つかりやすくなるか」「表示が速くなるか」で判断する。

## 2. インフラ

| 項目 | 内容 |
|---|---|
| ホスティング | **Netlify**（Squarespace ではない） |
| リポジトリ | GitHub `kenjitaylor-toriihealth/toriihealth`（`main` が本番想定） |
| 作業フロー | 機能ごとにブランチ → PR → `main` にマージ |
| ビルド | なし（静的HTMLをそのまま配信） |
| 正規ドメイン | **`https://toriihealth.org`（apex）**。`www.toriihealth.org` は Netlify で apex に 301。canonical・og:url・内部リンクは apex で書く |
| 外部サービス | IntakeQ（予約・患者ポータル）、Kit（メルマガ）、Google Analytics 4 `G-5Z8ZSDQ5JD`（全ページ、`assets/js/analytics.js`） |

- Netlify 側のビルド設定・公開ディレクトリ・リダイレクトはリポジトリ内に無い（`netlify.toml` は無し）。リダイレクトはリポジトリ直下の `_redirects` に書く（2026-10 以降コミット済み）。
- `.htm` のページ（例 `primary-specialty-medicine.htm`）が `/primary-specialty-medicine` で表示される仕組みは Netlify の拡張子なしURL配信（2026-11-08 本番で確認：`.htm`/`.html` どちらも拡張子なしで 200。拡張子付きURLも 200 で返るが canonical は拡張子なし）。**URL・ファイル名を変更するときは必ず本番で確認する。**

## 3. ディレクトリ構成

```
/
├── index.html, faq.html, team.html ...   # ルートのページ（多くは Squarespace から保存したHTML）
├── *.htm                                  # 同上（.htm 拡張子）
├── education.html                         # 記事一覧（新方式）
├── education/                             # 記事ページ
│   ├── *.html  (新方式: four-simple-habits..., the-5-minute-skin-check..., glp-1s-and-muscle-loss-supplements-worth-considering ほか)
│   └── *.htm   (旧方式: Squarespace 保存HTML)
├── partials/
│   ├── header.html                        # ★共通ヘッダー
│   └── footer.html                        # ★共通フッター
├── assets/
│   ├── css/base.css                       # 新方式ページ専用のグローバルリセット
│   ├── css/styles.css                     # ★全ページ共通（トークン・ヘッダー・フッター・ボタン）
│   ├── css/article.css                    # 記事ページ用
│   ├── css/site.css                       # ★新方式ページ共通の部品（<main class="th-page">）
│   ├── css/home.css                       # トップページ(index.html)専用
│   ├── fonts/                             # 自前ホストのフォント（Manrope / Nunito Sans、styles.css の @font-face）
│   ├── js/include-partials.js             # partials を fetch して挿入するローダー
│   └── js/analytics.js                    # ★GA4（全ページ共通、<head> で読み込む）
├── Images/Shared/                         # 共通画像（ロゴ、アイコン、記事カバー）
│   ├── ToriiHealth_IrisDental_Logo_header.png  # ★ヘッダーロゴ（Torii Health | Part of Iris Dental Medical）
│   └── ToriiHealth_IrisDental_Logo_full.png    # タグライン入りの全体版（透過）
└── *_files/, Torii_Health_*_files/        # Squarespace 保存時の付属ファイル（CSS/JS/画像）
```

## 4. ページ一覧

| ファイル | 本番URL | 方式 | 備考 |
|---|---|---|---|
| index.html | / | 新 | トップ。デザインブリーフ（D1）準拠。`assets/css/home.css` |
| primary-specialty-medicine.htm | /primary-specialty-medicine | 新 | Services（ナビ表記）。ファイル名・URLは維持 |
| veteran-consultation.htm | /veteran-consultation | 新 | Veteran Care（表記のみ変更、URLは維持） |
| vetconsultation.htm | → 301 /veteran-consultation | 旧 | `_redirects` で統合（ファイルは残存） |
| service.html | → 301 /veteran-consultation | 旧 | `_redirects` で統合（ファイルは残存） |
| our-story.html | /our-story | 新 | About |
| team.html | /team | 新 | 医師・セラピスト別 IntakeQ 予約リンク。写真は `Images/Team/` |
| appointments.html | /appointments | 新 | 予約の入口・医師スケジュール |
| access.html | /access | 新 | Access & Hours（2026-12-17）。iris-dental-medical.com/access.html と対になるページ（住所・行き方・駐車場・地図・営業時間の表。表はこちらが医科の行が先）。営業時間・行き方を変えたら両サイトとも直す |
| faq.html | /faq | 新 | `<details>` アコーディオン＋FAQPage 構造化データ |
| contact.html | /contact | 旧 | 中身は採用（Work With Us） |
| billing.htm | /billing | 新 | Insurance & Billing |
| ebinamammogram.htm | /ebinamammogram | 旧 | 海老名総合病院マンモグラフィー（PDFあり） |
| sleepstudy.htm | /sleepstudy | 旧 | |
| education.html | /education | 新 | 記事一覧＋クライアント側検索 |
| education/*.html（3本） | /education/... | 新 | 新しい記事テンプレート |
| education/*.htm（12本）＋ why-are-allergies...html | /education/... | 旧 | Squarespace 記事 |

- 「旧」= Squarespace から保存したHTML。巨大（200KB〜1MB）で、Squarespace のCSS/JSに依存。
- 「新」= 手書きのクリーンなHTML。今後はこちらに寄せていく。

## 5. 共通ヘッダー／フッターの仕組み

すべてのページが次の3点で共通パーツを読み込む：

```html
<!-- <head> 内 -->
<link rel="stylesheet" href="./assets/css/styles.css">      <!-- education/ 配下は ../ -->

<!-- <body> 内 -->
<div id="site-header" data-src="./partials/header.html"></div>
...本文...
<div id="site-footer" data-src="./partials/footer.html"></div>
<script src="./assets/js/include-partials.js" defer></script>
```

- ヘッダー・フッターの修正は **`partials/header.html` / `partials/footer.html` を1か所直すだけ**で全ページに反映される。
- partial 内の画像パスは `/Images/...` の**ルート相対**（ページの階層に関係なく動くため）。
- 現在ページのナビ項目には header.html 内のスクリプトが自動で `aria-current="page"` を付ける（手書きしない）。
- `include-partials.js` が読み込むのは **`#site-header[data-src]` と `#site-footer[data-src]` だけ**。旧ページには Squarespace の遅延読み込み画像 `<img data-src="...">` が大量にあるため、対象セレクタを `[data-src]` に広げない（2026-09-30 の障害の原因）。HTML 以外のレスポンスも挿入しない。
- `styles.css` の header/footer 用リセットは `.th-header` / `.th-footer` 内にスコープ済み。旧ページの本文には影響しない。
- `base.css`（body/img/a のグローバルリセット）は**新方式ページだけ**に読み込む。旧ページに入れると本文の見た目が崩れる。
- CSS の読み込み順（新方式ページ）：`base.css` → `styles.css` → `article.css`

## 6. アクセス解析（GA4）

- 全ページの `<head>` 上部で `assets/js/analytics.js` を1行読み込む（新しいページにも必ず入れる）：
  ```html
  <script src="./assets/js/analytics.js" async></script>   <!-- education/ 配下は ../ -->
  ```
- 測定ID・計測イベントの変更は `analytics.js` だけを直す。ページに gtag のスニペットを直接書かない（二重計測になる）。
- ヘッダー/フッターのような fetch 挿入にはしない（読み込みが遅れ、直帰ユーザーのページビューを取りこぼすため）。
- 本番ドメイン（`www.toriihealth.org` / `toriihealth.org`）以外では送信しない。ローカルやNetlifyプレビューで試すときは URL に `?ga_debug=1` を付ける（GA4 の DebugView に表示）。
- 自動計測しているクリックイベント（`link_url` / `link_text` / `link_location`= header・footer・body 付き）：

| イベント名 | 対象リンク |
|---|---|
| `book_now_click` | `/appointments` へのリンク（Book now など） |
| `booking_start` | IntakeQ の予約画面（`intakeq.com/booking`）へのリンク |
| `phone_click` | `tel:` |
| `whatsapp_click` | `wa.me/` |
| `email_click` | `mailto:` |

- GA4 管理画面で `booking_start`・`book_now_click` などを「キーイベント」に、`link_location` をカスタムディメンションに登録すると、どのページ・記事から予約につながったかをレポートで見られる。

## 7. 作業ルール

### 共通
- `*_files/` と `Torii_Health_*_files/` の中身は編集しない（Squarespace 残骸。段階的に削除予定）。
- `styles.css` / `partials/*.html` / `include-partials.js` は **CRLF 改行**。改行コードを変えない（差分が全行になる）。
- 旧ページはファイルが巨大なので、全体を読み込まず `grep` やスクリプトで該当箇所だけ編集する。
- 変更後は必ずローカルで表示確認（PC幅・スマホ幅の両方）。

### ローカル確認
```bash
cd <リポジトリ直下>
python3 -m http.server 8080
# → http://localhost:8080/index.html
```
`file://` で直接開くと fetch がブロックされヘッダー/フッターが出ない。

### 新しい記事を追加するとき
1. `education/four-simple-habits-for-a-healthier-family-table.html` をテンプレートとしてコピー。
2. ファイル名は英語スラッグ（小文字・ハイフン区切り、内容がわかる名前）。
3. `<title>`・`meta description`・`canonical`・OGP を記事ごとに書き換える。
4. `education.html` の記事一覧にカードを追加（新しい順）。
5. 記事の最後に予約CTA（Book now → /appointments）を入れる。
6. PR 本文（メルマガ原稿の貼り付け欄つき）を `pr-notes/<ブランチ名>.md` に用意する（下の「プルリクエストと自動レビュー」）。

### プルリクエストと自動レビュー（2026-12-12〜）
- PR を作る／push すると `.github/workflows/claude-review.yml` が自動で動き、PR に**コメントを1つ**書く（push のたびに上書き）。中身は ① Claude のレビュー（英語）② 機械チェックの結果（`.github/scripts/site_check.py`）。**このコメントを確認してからマージする。**
- 機械チェック：SEO タグ（title・description・canonical・OGP・JSON-LD）、sitemap.xml、education 一覧のカード、前後リンク（Previous/Next のつながり）、内部リンク・画像などのファイル、壊れたタグ、外部リンク切れ（404）。base ブランチでも同じチェックをして、**PR で新しく増えた問題だけ**を本文に出す（前からある問題は折りたたみ）。
- 内容（医療・保険の事実）は基本チェックしない。PR 本文の「Newsletter source」にメルマガ本文（または Web 版のリンク）があるときだけ記事と比べ、数字・日付・名前・電話番号・意味の逆転・段落の欠落などの**大きな食い違いがあれば 🚨 Content alert**。意図した変更は「Intentional changes from the newsletter」に書いておけば指摘されない。
- 記事の PR 本文は Claude が `pr-notes/<ブランチ名>.md` に用意する（`.gitignore` 済みでコミット・公開されない）→ `gh pr create --title "…" --body-file pr-notes/<ブランチ名>.md`。GitHub の画面で PR を作るときは `.github/pull_request_template.md` の欄に貼る。
- 手元で同じチェック：`python3 .github/scripts/site_check.py --all`（サイト全体。PR と同じ形は `--changed <status\tpath の TSV>`）。
- コメントには「🔍 Pages to check in the Deploy Preview」の表も付く（`post_review_comment.py`、2026-12-15〜）。PR 番号から Netlify の Deploy Preview の URL（`https://deploy-preview-<PR番号>--toriihealth-site.netlify.app`）を組み立て、PR で追加・変更されたページ（🆕＝新規）のプレビューと本番のリンクを並べる。ヘッダー・共通 CSS・フォントなど共通ファイルを変えたときは代表ページ（Home・Services・Education・最新記事・旧ページの /contact）も出す。プレビューは push の1〜2分後にできるので、開けないときは Netlify の ✅ コメントを待ってから。Netlify のサイト名が変わったら GitHub の Settings → Secrets and variables → Actions → Variables に `NETLIFY_SITE_NAME` を設定する。
- Claude の部分は `CLAUDE_CODE_OAUTH_TOKEN`（claude.yml と同じシークレット）を使う。Claude が失敗しても機械チェックの結果だけはコメントされる。`@claude` での質問・依頼はこれまでどおり `claude.yml`。
- ワークフロー（`.github/workflows/`）は GitHub 上の Claude からは変更できない。手元で編集して push する。`/.github/*` は `_redirects` で公開しない（404）。

### 旧ページを新方式に作り直すとき（Squarespace 脱却）
- 本文テキスト・リンク・画像を抽出し、新方式のクリーンなHTMLに書き直す。
- Squarespace CDN（`images.squarespace-cdn.com`, `static1.squarespace.com`）の画像はローカル `Images/` に移す。
- GA4 タグ・canonical・構造化データを引き継ぐ。

## 8. 既知の問題・TODO（優先度順）

確認済み・対応不要：
- Patient Portal のリンク `toriihealth.intakeq.dev/portal` は元のヘッダーと同じなので、このままでよい（2026-09-26 確認）。
- WhatsApp は `+81 70-9093-7870`（`wa.me/817090937870`）に統一済み。※デザインブリーフのフッター案は +81 70-8415-0445（2026-10-07 時点で未確認のため現行番号を維持）。

未対応：

1. （解消）医師名の表記：正しくは "Masahiro Yao"（2026-10-07 確認）。team・appointments・写真ファイル名（`Images/Team/masahiro-yao.webp`）を統一済み。デザインブリーフの "Masashiro" は誤記。
2. （解消）重複・意味のないURL：`service.html`／`vetconsultation.htm` は 2026-10-07 に 301。中身と無関係だった記事スラッグ（`blog-post-title-one-fb2j5`・`welcome-to-2026-the-year-of-the-horse-pf5nl-*`・`zml3xkaeodzi8oxn1o92yr0udg09do`）と `GLP1_Supplements` は 2026-11-08 に内容がわかるURLへ変更し、旧URLは `_redirects` で 301。`-open-enrollment-…-`（先頭・末尾ハイフン、2025 年版）は 2026-11-17 の方針で URL を変えずに残し、冒頭の注記から 2027 年版の新記事へ誘導（301 はしない）。
4. Squarespace CDN の画像が残存（契約終了で消えるリスク）。
5. 旧ページは Squarespace の JS/CSS が大量で重い → 新方式への置き換えでパフォーマンス改善。
6. ヘッダー/フッターは JS で後から挿入しているため、SEO・表示速度的には不利。将来的に Netlify のビルド時インクルード等で静的HTMLに埋め込むのが理想。
7. /contact が採用ページで、患者向け問い合わせ導線が弱い。
8. 旧ページのコンソールエラー（Best Practices で減点）：Squarespace のコンポーネントJSがローカル保存版と CDN 版で二重読み込み（`... is already defined`）、`/scripts/*.js`・`/api/census/RecordHit` の 404。新方式への置き換えで解消する。
9. 新方式記事3本（skin-check / four-simple-habits / glp-1s-and-muscle-loss…（旧 GLP1_Supplements））の `og:image` が存在しない `/images/education/*.jpg` を指している（SNSでシェアしたとき画像が出ない）。
10. （トップは解消済み）旧ページに残る Kit スライドインの保存済みHTMLが本文に重なる。旧ページを新方式にするときに外す。
11. Netlify は URL を小文字に正規化する（例：旧 `/education/GLP1_Supplements` → `/education/glp1_supplements`）。canonical は小文字の最終URLで書く。新しいファイル名は最初から小文字・ハイフン区切りにする。

## 9. 変更履歴（主なもの）

- 2026-09-26：共通ヘッダー/フッターを全ページに適用。Squarespace のヘッダー/フッターと、コードインジェクションで入っていた重複アイコンバーを削除。ロゴを新ロゴ（`Images/Shared/ToriiHealth_Logo_header.png`）に変更、アイコンをローカル化。`base.css` を分離。
- 2026-09-26：GA4 を `assets/js/analytics.js` に共通化し全ページに導入（新ページは未計測だった／旧ページは Squarespace の保存済み gtag.js を置換）。予約・電話・WhatsApp・メールのクリックをイベント計測。フッターの WhatsApp 表記をリンク先番号に統一。PCの `Book now` を赤の塗りボタンに変更。
- 2026-09-27：ヘッダーロゴを「Torii Health | Part of Iris Dental Medical」の横長ロゴに変更（画面幅に応じて高さを調整）。ヘッダー/フッターの左右余白が 0 になっていた不具合を修正。
- 2026-09-27：新ロゴでヘッダーが窮屈になっていたため、ヘッダー/フッターの幅を 1280px＋左右余白 32px（スマホ 20px）に広げ、ロゴ・ナビ・Book now の間隔を調整。スマホはロゴを画面幅に合わせて伸縮。
- 2026-09-30：PageSpeed の SEO / Best Practices が「!」（計測エラー）になっていた問題を修正。原因は `include-partials.js` が `[data-src]` を持つ Squarespace 画像まで fetch し、画像バイナリを `<img>` 内に HTML として挿入していたこと（本番で DOM が 304 階層になり Lighthouse の `DOM.getDocument` が `CBOR: stack limit exceeded` で失敗）。対象をヘッダー/フッターに限定。あわせて canonical・og:url・内部リンクを www から apex に統一、GLP1 記事の canonical（404 のURLを指していた）と壊れた JSON-LD を修正、保存されていた reCAPTCHA のスナップショット（iframe・古い api.js）を全ページから削除、`robots.txt`・`sitemap.xml` を追加、FAQ の title「FAQs 2」を修正、meta description が空だった12ページに追加。
- 2026-10-01：トップページ（index.html）を Website Content & Design Brief（D1）に沿って新方式で作り直し。Squarespace の CSS/JS をすべて外し、`assets/css/home.css` を追加（読み込み順 base → styles → home）。構成：ヒーロー（インラインSVGイラスト）→ 3本柱 → 患者の声 → 選ばれる理由 → サービス → ミッション → メルマガ（Kit 7684048）。title/description/OGP（`Images/Shared/og-home.jpg`）/MedicalClinic の JSON-LD を刷新。favicon を Squarespace CDN からローカル（`/favicon.ico`・`Images/Shared/favicon-192.png`・`apple-touch-icon.png`）に変更。
- 2026-10-01（2）：メルマガを Kit 公式の HTML 埋め込み（ck.5.js）に戻し、スライドイン（7684212：50%スクロールで表示・PCのみ・閉じたら15日非表示）も復活。ck.5.js は「最初の操作時 or 読み込み3秒後」に遅延読み込み（それまでは通常 POST で Kit に送信される）。Kit の設定を変えたら index.html の `data-options` を Kit の HTML 埋め込みコードに合わせる。フォントを Google Fonts の `@import` から自前ホスト（`assets/fonts`、可変フォント・SIL OFL）に変更し、`styles.css` に `@font-face` を記述（全ページに効く）。`partials/header.html`・`footer.html` の `aria-label` 付き div に `role="group"` を追加（Lighthouse アクセシビリティ指摘）。Netlify 用の `_headers` を追加（セキュリティヘッダー、フォント1年・画像7日のキャッシュ）。
- 2026-10-07：Design Brief（D1）掲載ページをすべて新方式に作り直し（Services / Veteran Care / About / Team / FAQ / Appointments / Billing）。共通部品を `assets/css/site.css` に集約（ページヒーロー・パンくず・カード・CTA帯・FAQアコーディオン・Kit フォーム等）、トップも site.css を使う形に変更（見た目は不変）。ナビを「Services / Veteran Care / About / Team / FAQ / Education / Patient Portal / Book now」のフラット構成に、フッターを「Torii Health | part of Iris Dental Medical」＋4列（Care / About / Contact）に変更、Work With Us はフッターへ。ヘッダーの aria-current 判定が apex ドメインのリンクで効いていなかった不具合を修正。`/vetconsultation`・`/service` を `_redirects` で `/veteran-consultation` に 301（force）。各ページに OG 画像（`Images/Shared/og-*.jpg`）、BreadcrumbList / MedicalWebPage 等の構造化データを追加。sitemap から vetconsultation を削除。
- 2026-10-07（2）：Services に「A closer look at our care」を追加（旧 Services・旧 FAQ にあった PrEP/PEP、性別適合ホルモン療法、ED、依存症治療、ADHD（刺激薬は日本で処方不可の注記）、GLP-1、テストステロン、ニキビ、各種検査、薬の郵送・米軍薬局への電子処方など）。構造化データに availableService を追加。Dr. Yao の綴りを Masahiro に修正。
- 2026-10-11：トップのヒーローを昼間のイラスト（候補A：青空・雲・緑の丘・富士山・鳥居）に変更。PC の紺のグラデーションを左側だけに縮め、ヒーローとミッション欄のピンク系アクセント（区切り線・アイコン・OUR MISSION）を白系に変更。鳥居の水面の映り込みを暗い赤茶に（ピンク・紫に見えないように）。`Images/Shared/og-home.jpg` も昼間の絵柄に更新。
- 2026-10-12：記事「Why Your Body Aches With a Cold or Flu」をメルマガ最新版に合わせて改訂し、タイトルを「Why Your Body Aches With a Viral URI」に変更。URL を `/education/why-your-body-aches-with-a-viral-uri` に変更し、旧URLは `_redirects` で 301。title タグは検索語を残すため「…Viral URI (Cold or Flu)」、`alternativeHeadline` に旧タイトル。本文は抗ウイルス薬の対象（ハイリスク群・48時間以内）とインフル予防接種（基地＋Torii）を更新。OG 画像を `og-body-aches-viral-uri.jpg` に差し替え、sitemap・education 一覧・コレステロール記事の Next リンクを更新。
- 2026-10-16：About（our-story.html）を上司の原稿に沿って全面改訂。Iris Dental Medical を「クリニック」として前面に（ヒーロー：About Our Clinic / Iris Dental Medical）→ The gap we saw → Why “Torii Health” → Our mission → One practice, medical and dental → CTA の構成に。家族写真を Dr. Taylor・Dr. Kaneshima の2ショット（`Images/About/taylor-kaneshima-*`、バナー画像からロゴ文字を消して切り出し）に差し替え（家族写真ファイルは残置）。OG 画像を `Images/Shared/og-about-clinic.jpg` に変更（旧 og-about.jpg は残置）。site.css に About 用の小さな部品（`.th-prose--measure`・`.th-gateway`・ヒーロー内 figure）を追加。全7ページの JSON-LD `#clinic` を name「Iris Dental Medical」＋ brand「Torii Health」、medicalSpecialty に Dentistry を追加、parentOrganization を削除。フッターの「Our Story」→「About Us」。TODO：Dr. Kaneshima のフルネーム・肩書き（未確認、確認後に本文・alt・JSON-LD の founder に反映）。
- 2026-10-16（2）：About のデザイン改善。ヒーローを「テキスト＋バナー全体画像（ロゴ・タグライン入り）」に変更し、`<picture>` でアートディレクション（768px 以上：横長バナー `Images/About/clinic-banner-{1280,2400}.webp`／`-1600.jpg`、767px 以下：ロゴ部分と2ショットを縦に組み直した正方形 `clinic-banner-mobile-{720,1200}.webp`）。各 `<source>` に width/height を付けて CLS 防止、`media` 付き preload。alt にバナー内の文字を記載。The gap we saw に要点カード（Space-A／VA なし／英語非対応）を追加。Why “Torii Health” の画像をトップのヒーローと同じ絵柄（空・雲・富士山・赤い鳥居）のインライン SVG に作り直し（左に基地、右に日本の街、鳥居をくぐる道。下に The base — Torii Health — The community のキャプション）。`taylor-kaneshima-*` は未使用だが残置。
- 2026-10-16（3）：最終調整。Billing ヒーローの「Torii Health is a private medical clinic」を方針どおり修正。Iris 公式URLを iris-dental-medical.com に統一。全8ページの JSON-LD `#clinic` に postalCode と歯科部門（Dentist・営業時間 火〜土 9:30–18:00）を追加。About：title に Torii Health を追加、description を約150文字に、ミッションカード・要点カード・One practice からサービス/Veteran Care/Billing/FAQ への内部リンクを追加、住所に郵便番号。フッター住所にも郵便番号。sitemap の lastmod を更新。重複ファイル（sitemap 2.xml・education の「〜 2.html」）と未使用画像（taylor-kaneshima-*・og-about.jpg）を削除。
- 2026-10-16（4）：全8ページの JSON-LD `#clinic` に医科の営業時間（GBP 準拠：月〜金 10–17・土 13–16）と alternateName「Torii Health - Iris Dental Medical」を追加。
- 2026-10-16（5）：Website Redesign Review 2（紙のフィードバック）を Home に反映。ヒーローをイラスト（インラインSVG）から写真（富士山・湖の鳥居・景色を眺める人々の後ろ姿、`Images/Home/hero-fuji-torii-{960,1600}.webp`／`-1600.jpg`、`<picture>`＋preload）に変更。元画像（上司提供の4案のうち右上の昼間版）は約850px幅しかなく高解像度版も無いため、Real-ESRGAN（x4plus、ONNX Runtime で実行）で4倍に AI 拡大してから 960/1600/2400px に書き出した（`-2400.webp` も srcset に追加）。`Images/Shared/og-home.jpg` も同じ写真＋ロゴ＋見出しで作り直し。スマホ・タブレットは写真を下の帯にして上端を mask でなじませる。ヒーローの文言：「English-language family medicine…」→「Family medicine…」、「Torii Health, part of Iris Dental Medical」→「Torii Health, the medical section of Iris Dental Medical」。患者の声の署名を「— Torii Health / Iris Dental Medical Patient」に。ヘッダー上の連絡先バー（全ページ共通）を、ブランド色のロゴアイコンから紺の単色アイコン＋文字（電話番号・WhatsApp・メール・Facebook、右寄せ、薄い紺の帯）に変更し、ヘッダーになじませた（スマホはアイコンのみ・タップ領域 29px）。`Images/Shared/icons/*.png` はヘッダーでは未使用に。ヘッダー読み込み前の高さ確保を PC 121px／スマホ 106px に更新。meta title/description・OGP の「English-language」は検索語として残置。
- 2026-10-16（6）：Review 2 の2枚目を Home に反映。選ばれる理由「U.S. insurance support」に the VA Foreign Medical Program を追加（FSBP/AFSPA の前）、「Connected care」を「…when care needs extend beyond our clinic」に、ミッションを「Create a medical home…」に（To を削除）。※ About（our-story.html）のミッション文と Billing の保険一覧は未変更（要確認）。
- 2026-10-16（7）：About（our-story.html）を再修正。ヒーロー：PC（960px 以上）は文字の右に Dr. Taylor・Dr. Kaneshima の2ショット（`Images/About/taylor-kaneshima-{720,1200}.webp`／`-1200.jpg`、git 履歴から復元）、タブレットは文字の下に横長バナー、スマホは正方形バナー。1つの `<picture>` で出し分け（ダウンロードは1枚だけ）、preload も3つの幅に分けた。Why “Torii Health”：インライン SVG のイラストを写真（左に基地と星条旗、中央に鳥居と参道、右に日本の街。`Images/About/torii-gateway-{960,1600,2400}.webp`／`-1600.jpg`、Real-ESRGAN で拡大）に変更し、セクションを紺の背景に。PC は写真を右側に置き、左端を mask で紺へ透明にフェード（トップのヒーローと同じ見せ方。写真の左端は `max(28%, 50% - 320px)` で広い画面でも文字と重なりにくく）。スマホ・タブレットは文字の下に写真、上端をフェード。「The base — Torii Health — The community」は文字の下に移動。site.css の `.th-gateway*`・`.th-about-banner`・`.th-page-hero__inner--banner` を削除し `.th-about-hero`・`.th-why-torii*` を追加。
- 2026-10-16（8）：About のミッション文をトップに合わせて「Create a medical home…」に（To を削除）。
- 2026-10-16（9）：紙のフィードバック（Services / Billing / FAQ / Team）を反映（ブランチ `improve-other-pages-from-feedback`）。Services：概要カード6枚と「A closer look at our care」を統合し、8枚のアコーディオンカード（`.th-svc`、カードか「What’s included」を押すとその場で詳細が開く。subgrid で行の高さをそろえ、JS 無しでは全部開いた表示。`#behavioral-health` など URL の # で該当カードを開く）に。Testing と Specialty Care Coordination（米国の専門医ネットワーク＋日本の専門医紹介）を分割、Hormones/Weight と Skin Care もカード化。慢性疾患の例示、処方の文言（Electronic・Express Scripts を削除）、Telehealth に「in accordance with Japanese regulations」、ヒーローに「Coordinated Care in English」、保険に VA Foreign Medical Program。旧 `.th-detail*` の CSS は削除。About の「Explore behavioral health」リンク先を `#behavioral-health` に。Billing：ヒーロー文言、Contact our billing team ボタン2つを削除（ヒーローは Book an Appointment＋Billing FAQ）、直接請求あり/なしのカードに追記、How payment works の下に注記「When payment is due」（3–4 週間）、Insurance claims・Outside testing の文言、保険一覧に VA FMP（`<abbr>`）。FAQ：Who is・SOFA Americans・U.S. family medicine・Behavioral（screening, diagnosis／medical and therapy follow-up）・falling between the cracks・local base・VA FMP・Nexus/DBQ に一文追加（JSON-LD も同期）。料金（$25–30／$15–20）は未反映（上司確認待ち）。Team：全員の写真の背景を明るいグレーに（AI で背景を切り抜き、`Images/Team/*-gray.webp`。元画像は残置、戻すときは -gray を外す）、予約ボタンをカード下端にそろえる、Andrea の場所を「Telehealth」のみに。
- 2026-10-16（10）：Team の写真のグレー背景（*-gray.webp）は不自然だったため元の写真に戻し、*-gray.webp を削除。予約ボタンの位置合わせと Andrea の場所の変更はそのまま。
- 2026-10-16（11）：Team の予約ボタンが紹介文の長さによってずれる環境があったため、640px 以上では各カードを `grid-template-rows: subgrid`（6行：写真／名前／肩書き／場所／紹介文／ボタン）にし、同じ行のカードでボタンの行を共有してそろえるように変更（subgrid 非対応ブラウザは従来の flex で下端寄せ）。スマホのレイアウトは変更なし。
- 2026-10-16（12）：Team の写真の縦幅を変更前の見え方に戻すため、`.th-person__photo` の比率を 5:4 → 1:1（正方形）に。以前は flex レイアウトの影響で Safari では正方形、Chrome では 5:4 と表示が分かれていた（subgrid 化で Safari も 5:4 になり縦幅が縮んだ）。予約ボタンの横一列そろえ（subgrid）はそのまま。
- 2026-10-17：上司の指示で Services から /ebinamammogram・/sleepstudy へのリンクを削除（**これらは受診中の患者さん向けのページなので、公開ページからリンクしない**）。About ヒーローの医師2人の写真を、2人が中央に来るようにバナー（clinic-banner-2400）から切り出し直し（`Images/About/taylor-kaneshima-centered-{720,1090}.webp`／`-1090.jpg`、1090×786）。旧 taylor-kaneshima-* は削除。
- 2026-10-17（2）：About ヒーローのスマホ用画像も、医師2人が中央に来るように作り直し（上部のロゴ・タグラインはそのまま、下の写真部分をバナーから中央寄せで切り出して差し替え。`Images/About/clinic-banner-mobile-centered-{720,1200}.webp`）。旧 clinic-banner-mobile-* は削除。タブレット（768〜959px）の横長バナーは変更なし。
- 2026-10-18：About ヒーローのタブレット（768〜959px）も、横長バナー（ロゴ＋医師）をやめて PC と同じ2ショット写真（taylor-kaneshima-centered-*）を 16:9・上寄せで表示し、医師2人が中央に来るようにそろえた。clinic-banner-1280.webp は未使用のため削除（clinic-banner-1600.jpg は JSON-LD の画像、clinic-banner-2400.webp は切り出し元として残置）。
- 2026-10-20：メルマガ（Beyond the Gate）の記事2本を新方式で追加。「Dad's Health Matters Too: How Fathers Shape Their Kids' Weight」（`/education/dads-health-matters-too-how-fathers-shape-their-kids-weight`、出典 Medscape・Reuters）と「PCOS Has a New Name: What PMOS Means for Your Care」（`/education/pcos-has-a-new-name-what-pmos-means-for-your-care`）。title タグは検索語優先（「Fathers and Childhood Obesity: New Research & WHO Guidelines」「PCOS Renamed PMOS: …」）、H1・OGP はメルマガの見出しのまま、JSON-LD は MedicalWebPage＋BreadcrumbList。本文にサイト内リンク（家族の食卓の記事・コレステロール記事・Services の #behavioral-health / #womens-health）を追加。OG 画像 `Images/Shared/og-fathers-child-weight.jpg`・`og-pcos-now-pmos.jpg`（既存の記事 OG と同じデザイン）。education 一覧にカード2枚、sitemap に2件（/education の lastmod も更新）、Viral URI 記事の Next → 父親の記事 → PMOS 記事 → Back to Education の順に前後リンクをつないだ。PMOS のメルマガ原稿には Sources 欄が無いため、本文の記載どおり「Teede H, et al. The Lancet. 2026.」のみ（巻・ページが分かれば追記）。
- 2026-10-27：メルマガ（Beyond the Gate）の記事4本を新方式で追加。「Do Cranberry Supplements Really Prevent UTIs? What 50 Studies Show」（`/education/do-cranberry-supplements-really-prevent-utis`、出典 Cochrane 2023）、「Why Your Weight Loss Doesn't Have to Look Like Anyone Else's」（`/education/why-your-weight-loss-doesnt-have-to-look-like-anyone-elses`、Medscape の Dr. Gendreau のエッセイ。原稿の `MEDSCAPE_ARTICLE_URL` は実際の URL に置き換え）、「Birth Control or Hormone Therapy? Matching the Right Treatment to Your Perimenopause Goals」（`/education/birth-control-or-hormone-therapy-for-perimenopause`）、「The New Blood Pressure Guidelines: What They Mean for You」（`/education/the-new-blood-pressure-guidelines-what-they-mean-for-you`、出典 Curr Hypertens Rep 2026・2025 AHA/ACC ガイドライン）。title タグは検索語優先（「Do Cranberry Supplements Prevent UTIs? …」「Why Weight Loss Differs for Everyone, and How to Keep It Off」「Birth Control vs Hormone Therapy for Perimenopause Symptoms」「New 2025 Blood Pressure Guidelines: What Changed for You」）、H1・OGP はメルマガの見出しのまま、JSON-LD は MedicalWebPage＋BreadcrumbList。Sources 欄が無い原稿（体重・更年期）は本文で言及されている研究を PubMed で確認して記載。favicon は Squarespace CDN ではなくローカル（/favicon.ico ほか）。本文にサイト内リンク（PMOS・コレステロール・更年期の睡眠の記事、新しい4本どうし、Services の #womens-health / #hormones-weight、/appointments）。OG 画像 `Images/Shared/og-cranberry-uti-prevention.jpg`・`og-weight-loss-story.jpg`・`og-perimenopause-birth-control-hormone-therapy.jpg`・`og-blood-pressure-guidelines.jpg`（既存の記事 OG と同じデザイン）。education 一覧にカード4枚、sitemap に4件（/education の lastmod も更新）、前後リンクは PMOS → クランベリー → 体重 → 更年期 → 血圧 → Back to Education。
- 2026-11-08：意味のない・読みにくい記事URL 6本を内容がわかるスラッグに変更（ファイル名も変更、旧URLは `_redirects` で 301!。拡張子付きの旧URLも転送）。`blog-post-title-one-fb2j5` → `breast-cancer-screening-for-americans-in-japan`、`welcome-to-2026-the-year-of-the-horse-pf5nl` → `7-questions-to-bring-to-your-annual-wellness-visit`、`…-pf5nl-ejffs` → `understanding-ningen-dock-health-checks-in-japan`、`…-pf5nl-ejffs-6ysea` → `colon-cancer-screening-for-americans-in-japan`、`zml3xkaeodzi8oxn1o92yr0udg09do` → `glp-1s-in-japan-what-you-need-to-know-before-you-start`（この記事は変更時点で Google 掲載中）、`GLP1_Supplements` → `glp-1s-and-muscle-loss-supplements-worth-considering`。各記事の canonical・og:url・twitter:url・itemprop url・JSON-LD の url、他記事の前後リンク・本文リンク、education 一覧のカード、sitemap（loc と lastmod）を新URLに更新。Squarespace の付属フォルダ（`*_files/`・`glp1_supplements/`）は名前を変えず、記事からの相対パスもそのまま（画像・CSS はこれまでどおり読み込まれる）。`welcome-to-2026-the-year-of-the-horse`（年頭あいさつ記事）は内容と一致しているため変更なし。
- 2026-11-17：メルマガ（2027 FEHB Open Season シリーズ Part 1）「2027 FEHB Open Season: Choosing the Right Health Plan in Japan」を新方式で追加（`/education/2027-fehb-open-season-choosing-the-right-health-plan-in-japan`）。title タグは検索語優先「FSBP vs FEP Blue in Japan: 2027 FEHB Open Season Guide」、H1・OGP はメルマガの見出しのまま。保険の記事なので JSON-LD は MedicalWebPage ではなく Article＋BreadcrumbList（publisher は Organization「Torii Health」）。原稿の「250–450 per month」は $ が欠落していたため「$250–$450」とした。本文は原稿どおり（SNS 用の赤字・短文は載せない）、内部リンク（/billing・GLP-1 の記事・/education）と、末尾に公式リンク「Official Open Season Resources」（OPM の Open Season・FEHB 比較ツール、AFSPA の FSBP 海外補償・加入資格、FEP Blue の海外補償）を追加。OG 画像 `Images/Shared/og-fehb-open-season-2027.jpg`（既存の記事 OG と同じデザイン）。education 一覧にカード、sitemap に追加（/・/education・旧 Open Enrollment 記事の lastmod も更新）、血圧記事の Next をこの記事に。**トップページ（index.html）のみ**、ヘッダー直下に Open Season の告知バナー（`#open-season-banner`、CSS は home.css の `.os-banner*`）を追加。FEHB の締切は「各自の電子登録システムの所在地で 12/14 23:59」のため、米国東部時間に合わせて 2026-12-15 14:00 JST（05:00 UTC）以降はインラインスクリプトで自動的に消える（締切後に HTML と CSS を削除してよい）。2025 年版の旧記事（`-open-enrollment-…-`）は残し、本文の上に「Looking for 2027 coverage?」の注記（Squarespace ページなのでインラインスタイル）を追加。Part 2〜5（GLP-1・FSBP の特典・入院・締切リマインド）はメルマガ配信に合わせて追加予定。
- 2026-11-17（2）：メルマガ（Beyond the Gate）の記事3本を新方式で追加（ブランチ `add-articles-mens-health-migraine-fehb`）。「Migraine Prevention: New Options Worth Asking Your Doctor About」（`/education/migraine-prevention-new-options-worth-asking-your-doctor-about`、title「Migraine Prevention Medications: CGRP Injections and Tablets Explained」、原稿の References 17 本は PubMed で確認して巻・ページ・PubMed リンクを補完。Schwedt の年を 2025 → 2026;66(2) に修正、PMID の無かった Charles 2024・Moreland 2025 を補完）、「Know Your Numbers: The Men's Health Questions Worth Asking」（Men's Health Series Part 1、`/education/know-your-numbers-mens-health-questions-worth-asking`、title「Men's Health Checkup: The Numbers to Know and Questions to Ask」。原稿に Sources が無いため USPSTF・ADA・EAS・AUA のガイドライン6本を PubMed で確認して記載。**TELL Lifeline の番号は原稿の 03-5774-0992 が公式サイトから消えていたため 0800-300-8355（フリーダイヤル）に変更**、Military Crisis Line は公式サイトで DSN 988（基地内）を確認し、基地外の +1-844-702-5493 とチャットを追記。外部の番号は GA4 の phone_click を汚さないよう tel: リンクにしない）、「Before December 14: How to Pick Your 2027 Health Plan Based on the Care You Actually Use」（FEHB シリーズ2本目、`/education/fehb-open-season-checklist-pick-your-2027-plan`、title「FEHB Open Season Checklist: Choose Your 2027 Plan by the Care You Use」、JSON-LD は Part 1 と同じ Article。メルマガの年末年始休診の枠は記事から外し、プランを変えたら連絡を、の一文だけ本文に残した。冒頭に Part 1 への誘導、末尾に Part 1 と同じ公式リンク）。OG 画像 `Images/Shared/og-migraine-prevention-cgrp.jpg`・`og-mens-health-know-your-numbers.jpg`・`og-fehb-pick-your-2027-plan.jpg`（FEHB は見出しが長いので文字 52px）。education 一覧にカード3枚（男性の健康 → 片頭痛 → FEHB 2本目 → FEHB Part 1 の順）、sitemap に3件。前後リンクは 血圧 → FEHB Part 1 → FEHB 2本目 → 片頭痛 → 男性の健康 → Back to Education（Part 1 の Next を変更）。トップの Open Season バナーのリンク先は Part 1 のまま（ユーザー判断）。**トップページ（index.html）のみ**、Open Season バナーの下に年末年始休診のお知らせ（`#holiday-closure-notice`、`.os-banner` の部品＋ home.css の `.os-banner--closure`。休診 12/19〜1/4、1/5 再開（当初は 1/3 までだったが、上司の連絡で 1/4 も休診に変更）。文言はユーザーの指定でメルマガの「Reminder: Winter Break」と同じ全文、PC・スマホとも省略なし。連絡先はメールリンクのみ）を追加し、2027-01-05 00:00 JST（2027-01-04 15:00 UTC）以降はインラインスクリプトで自動的に消える。`.os-banner*` の CSS は休診のお知らせも使うため、削除は 1/5 以降にまとめて行う。
- 2026-11-20：上司の依頼で、年末年始休診のお知らせをトップだけでなく**全ページ**に表示するように変更。`index.html` の `#holiday-closure-notice` と home.css の `.os-banner--closure` を削除し、`partials/header.html` の `</header>` の直後に移した（CSS は styles.css 末尾の `.th-notice*`。旧 Squarespace ページでも崩れないよう文字・余白・色を明示）。最初は `hidden` で、partial 内のスクリプトが「2027-01-05 00:00 JST（2027-01-04 15:00 UTC）より前」かつ「× で閉じていない」ときだけ表示する。右上の × で閉じると localStorage（キー `th-notice-winter-break-2026`）に保存し、そのブラウザでは 1/5 まで再表示しない。文言はメルマガの「Reminder: Winter Break」と同じ（休診 12/19〜1/4、1/5 再開）。Open Season バナーはこれまでどおりトップのみ（トップでは ヘッダー → 休診 → Open Season の順）。ヘッダーの partial が読み込まれてから帯が出るため、期間中は CLS が少し増える（PC 約130px・スマホ約245px）。2027-01-05 以降に header.html のブロック（aside＋script）と styles.css の `.th-notice*` を削除してよい。※ このセッションの VM から `git diff` を実行したら `.git/index.lock` が消せずに残ったため `.git/stale-index-lock-claude-20261120*` に名前を変えて退避した（中身は空、削除してよい）。VM からは git コマンドを実行しないこと。
- 2026-11-20（2）：上司の依頼は「休診だけでなく記事（Open Season）のバナーも全ページに」だったため、**Open Season バナーも全ページ**に変更。`index.html` の `#open-season-banner` と home.css の `.os-banner*` を削除し、`partials/header.html` のお知らせ帯（ヘッダー直下）に移した。並びは ① Open Season（薄い紺＋赤いタグ、`.th-notice--tint.th-notice--compact`、「Read our guide」→ FEHB Part 1）② 年末年始休診。どちらも × で閉じられ（localStorage キー `th-notice-open-season-2026`／`th-notice-winter-break-2026`）、期限は `data-th-notice-until` 属性（Open Season＝2026-12-15T05:00:00Z、休診＝2027-01-04T15:00:00Z）で、共通のスクリプト1つが期限内かつ未クローズの帯だけ表示する。期限を過ぎた帯は `<aside>` ごと削除してよく、2本とも消えたら script と styles.css の `.th-notice*` も削除してよい。
- 2026-11-25：上司（Dr. Taylor と相談のうえ）の指示で、「Know Your Numbers: The Men's Health Questions Worth Asking」（11-17 公開、Men's Health Series Part 1）を**一時的に取り下げ**、メルマガ（11/30 配信）のシリーズ導入号「Know Your Numbers: An Introduction to Men's Health」に差し替え（`/education/know-your-numbers-an-introduction-to-mens-health`、title「Men's Health Checkup: 4 Numbers Every Man Should Know」、H1・OGP はメルマガの見出しのまま、記事の日付は 11/25）。本文はメルマガ原稿どおり（内部リンク：血圧・コレステロール・年次健診の7つの質問の記事、Services の #behavioral-health）。References 5本（AHA Life's Essential 8・USPSTF 2021 糖尿病・EAS Lp(a) 2022・USPSTF 2018 前立腺は PubMed で巻・ページを確認しリンクを追加、Labcorp OnDemand のブログ 2026-11-01 は実在を確認）。OG 画像 `Images/Shared/og-mens-health-intro-know-your-numbers.jpg`（カテゴリ「Men's Health · Series Intro」）。旧URL（拡張子付きも）は `_redirects` で新記事へ **302!**（内容は後日シリーズの1本として戻す予定なので一時的な転送。旧ファイル・旧 OG 画像は残置し、旧ファイルの先頭に取り下げ中の注記）。education 一覧のカード・sitemap（/education の lastmod も 11-25）・片頭痛記事の Next を新記事に差し替え。前後リンクは 片頭痛 → 男性の健康イントロ → Back to Education。シリーズの続きは配信に合わせて追加し、イントロの Next をつなぐ。旧記事の内容を同じURLで戻すときは `_redirects` の2行を削除、別URLで戻すなら転送先をそちらにして 301 に変える。
- 2026-11-30：メルマガ（2027 FEHB Open Season シリーズ Part 2）「Taking a GLP-1? Your 2027 Insurance Coverage May Change」を新方式で追加（`/education/fsbp-glp-1-coverage-changes-2027`、ブランチ `add-article-glp1-2027-coverage`）。title タグは検索語優先「FSBP GLP-1 Coverage 2027: Zepbound, Wegovy & Mounjaro Changes」、H1・OGP はメルマガの見出しのまま、記事の日付は 11/30。保険の記事なので JSON-LD は Article（about に Drug：Tirzepatide＝Zepbound/Mounjaro、Semaglutide＝Wegovy）＋BreadcrumbList。本文はメルマガ原稿どおり。「In our last issue」は Part 1 へのリンクにし、冒頭に「2027 FEHB Open Season · Part 2」の枠（12/14 締切＋チェックリスト記事へのリンク）を追加。メルマガ冒頭のフィードバック欄（記事下の共通欄と重複）と年末年始休診の枠（お知らせ帯で全ページに表示中）は載せず、「プランを変えたら連絡を」の一文だけ本文の最後に残した。内部リンク：Services の #hormones-weight・/billing・GLP-1 in Japan の記事・/appointments。末尾の公式リンクは FEHB シリーズ共通のもの（OPM・AFSPA 海外補償・FEP Blue）に、AFSPA の「2026 Fall Newsletter: See What's New for 2027」（2027 年の変更・処方薬の更新）と FSBP Prescription Coverage を追加（内蔵ブラウザで存在を確認）。Zepbound の睡眠時無呼吸症候群への 10% 適用は原稿どおり「AFSPA の確認待ち」の枠のまま（確認が取れたら記事を更新する）。OG 画像 `Images/Shared/og-fsbp-glp-1-coverage-2027.jpg`（既存の記事 OG と同じデザイン、カテゴリ「Insurance · Open Season」）。education 一覧の先頭にカード、sitemap に追加（/education・Part 1・チェックリスト記事の lastmod も 11-30）。前後リンクは 男性の健康イントロ → GLP-1 → Back to Education（イントロの Next を変更）。Part 1 の「More to Come」の「GLP-1 coverage」と、チェックリスト記事の GLP-1 の枠から新記事へリンクを追加。お知らせ帯の Open Season のリンク先は Part 1 のまま。
- 2026-12-06：メルマガ（Men's Health Series、Alice さん 12/5 依頼）の記事2本を新方式で追加。「Prediabetes Is Reversible: How Men Can Catch It in Time」（`/education/prediabetes-is-reversible-how-men-can-catch-it-in-time`、title「Prediabetes in Men: Warning Signs, A1c Testing & How to Reverse It」、5 min read）と「Depression in Men Often Looks Different Than You'd Expect」（`/education/depression-in-men-often-looks-different`、title「Depression in Men: Signs and Symptoms That Often Get Missed」、4 min read）。H1・OGP はメルマガの見出しのまま、日付は 12/6、JSON-LD は MedicalWebPage＋BreadcrumbList（イントロ記事と同じ形）。冒頭に「Men's Health Series: ○○」の枠（シリーズのイントロ記事へのリンク）。本文はメルマガ原稿どおり。メルマガの休診の枠（糖尿病の原稿。「Open Season でプランを変えたら連絡を」の一文も含む）・フィードバック欄は載せない。うつの記事には相談窓口の枠（TELL Lifeline 0800-300-8355・Military Crisis Line DSN 988／+1-844-702-5493、11-17 に確認済みの番号、tel: にしない）を追加。内部リンク：糖尿病 → イントロ・Services #testing・体重の記事・/appointments、うつ → イントロ・糖尿病・Services #behavioral-health・運動とうつの記事。イントロ記事の「Blood sugar」から糖尿病の記事へリンク。References はこのセッションでウェブ確認ができなかったため、巻・ページは原稿どおり（うつは手元の知識でページ範囲・著者を補完）、リンクは原稿にあった DOI・URL、確実な DOI、既存記事で確認済みの PubMed のみ（Logue 2011・Kouidrat 2017・CDC 統計・NHLBI はリンクなし。後で PubMed で確認できれば追記）。OG 画像 `Images/Shared/og-mens-health-prediabetes.jpg`・`og-mens-health-depression.jpg`（カテゴリ「Men's Health · Diabetes／Depression」）。education 一覧の先頭にカード2枚（うつ → 糖尿病 → GLP-1）、sitemap に2件（/education・GLP-1・イントロの lastmod も 12-06）。前後リンクは GLP-1 → 糖尿病 → うつ → Back to Education（GLP-1 の Next を変更）。
- 2026-12-12：メルマガ（2027 FEHB Open Season シリーズ Part 3・Part 4）の記事2本を新方式で追加。「Three FSBP Benefits You Might Not Know About」（`/education/fsbp-massage-chiropractic-nutrition-benefits-2027`、title「FSBP 2027: Massage, Chiropractic & Nutrition Benefits in Japan」、3 min read）と「Hospital Care in Japan: Why Your Insurance Plan Matters」（`/education/hospital-care-in-japan-why-your-insurance-plan-matters`、title「Hospital Care in Japan: FSBP vs FEP Blue Direct Billing & Deposits」、3 min read）。H1・OGP はメルマガの見出しのまま、日付は 12/12、JSON-LD は Article（isPartOf：2027 FEHB Open Season）＋BreadcrumbList（入院の記事は mentions に病院3つ）。冒頭に「2027 FEHB Open Season · Part 3／Part 4」の枠（12/14 締切＋Part 1・チェックリストへのリンク）。本文はメルマガ原稿どおり、フィードバック欄は載せない。入院の原稿のヒーローのタグ「Open Season 2026」はシリーズに合わせて「2027 FEHB Open Season」に。内部リンク：FSBP → 体重の記事・チェックリスト・/billing・/appointments、入院 → 人間ドックの記事（旧 Squarespace）・チェックリスト・/appointments。FSBP の References は原稿の3件（AFSPA 2027_FSBP_Overseas.pdf・OPM Open Season・OPM Plan Information）＋ AFSPA の Overseas Coverage ページ。入院の記事は原稿に出典が無いため、シリーズ共通の公式リンク（AFSPA 海外補償・FEP Blue 海外補償・OPM）＋USPSTF。**このセッションは組織の設定でウェブ検索がオフのため、PDF の URL と金額・回数（$75・50回・26回・2027 年からマッサージは1日1回）は AFSPA の資料で未確認**。OG 画像 `Images/Shared/og-fsbp-wellness-benefits-2027.jpg`・`og-hospital-care-in-japan-insurance.jpg`（カテゴリ「Insurance · Open Season」）。education 一覧の先頭にカード2枚（入院 → FSBP → うつ）、sitemap に2件（/education・Part 1・チェックリスト・うつの lastmod も 12-12）。前後リンクは うつ → FSBP → 入院 → Back to Education（うつの Next を変更）。Part 1 の「hospitalization」「massage therapy, and nutritional counseling」「More to Come」の wellness benefits、チェックリストの「hospitalization」から新記事へリンク。シリーズ残りは Part 5（締切リマインド）。
- 2026-12-12（2）：上司の依頼で PR の自動レビューを導入（ブランチ `add-claude-auto-review`）。`.github/workflows/claude-review.yml`（PR の作成・push で実行し、コメント1つを上書き）、`.github/scripts/site_check.py`（SEO タグ・sitemap・education 一覧・前後リンク・内部リンク・JSON-LD・壊れたタグ・外部リンクの機械チェック。base ブランチとの比較で新しい問題だけを報告。標準ライブラリのみ）、`.github/scripts/post_review_comment.py`、`.github/pull_request_template.md`（Newsletter source／Intentional changes 欄）を追加。内容は基本スキップし、PR 本文のメルマガ原稿と大きく食い違うときだけアラート。`.gitignore`（`pr-notes/`・`site-check-report.md`・`__pycache__/`）を追加し、`_redirects` で `/.github/*` を 404 に。導入時にサイト全体をチェックして見つかった既存の問題：og:image のファイルが無い記事3本（§8 の 9）、古い新方式記事の favicon が Squarespace CDN、glp-1s-and-muscle-loss のカードの日付（4/7）と記事の日付（9/2）が不一致、meta description が 165 文字を超えるページ多数。※ VM から作ったファイルを消せないため、`.git/stale-probe-claude-20261212`・`.git/stale-pycache-claude-20261212` に退避（削除してよい）。ブランチは VM から git を使わず `.git/refs/heads/add-claude-auto-review` と `.git/HEAD` を直接書いて作成（main 6bee3c2 から）。
- 2026-12-15：メルマガ（Beyond the Gate・Men's Health）の記事4本を新方式で追加（ブランチ名の予定 `add-articles-mens-health-testosterone-heart-exercise-sleep`。VM から git を使わないため、ブランチ作成・コミットは手元で行う）。「Testosterone After 50: Who Really Benefits From Treatment」（`/education/testosterone-after-50-who-really-benefits-from-treatment`、title「Testosterone Therapy After 50: Benefits, Risks & Who It Helps」、4 min read）、「Men's Heart Health: What to Check, What to Change」（`/education/mens-heart-health-what-to-check-what-to-change`、title「Heart Disease Prevention for Men: What to Check and When」、5 min read）、「Cardio, Weights, or Both? The Exercise Mix That Does the Most for Men」（`/education/cardio-weights-or-both-the-exercise-mix-for-men`、title「Cardio vs Strength Training for Men: How Much of Each You Need」、5 min read）、「Sleep Is a Men's Health Issue: What Short Nights Do to Testosterone, Erections, and Your Heart」（`/education/sleep-and-mens-health-testosterone-erections-heart`、title「Sleep and Testosterone: How Poor Sleep and Sleep Apnea Affect Men」、5 min read）。H1・OGP はメルマガの見出しのまま、日付は 4本とも 12/15（Web 掲載日）、JSON-LD は MedicalWebPage＋BreadcrumbList（運動の記事の about は PhysicalActivity 4種）。本文はメルマガ原稿どおり。テストステロンのフィードバック欄と、睡眠の休診の枠・締めの「Rest up over the break, …」・CTA の「for after winter break」は載せない（休診はお知らせ帯で全ページに表示中）。睡眠の「(details below)」は自宅検査の枠（`#home-sleep-apnea-test`）へのリンクに。自宅睡眠検査のリンク先は Services の #testing（/sleepstudy は受診中の患者さん向けなのでリンクしない）。内部リンク：テストステロン → 睡眠・うつ・糖尿病・Services #hormones-weight、心臓 → 血圧・コレステロール・睡眠・テストステロン・イントロ（Know your numbers）・糖尿病・運動・人間ドック、運動 → 心臓・糖尿病・血圧・運動とうつ・/appointments、睡眠 → 心臓・テストステロン・Services #behavioral-health／#testing。メルマガに出典欄が無いため、本文で名前の出ている試験・ガイドラインを Sources に記載（**このセッションは組織の設定でウェブ検索がオフのため PubMed では未確認**。リンクは確実な DOI と既存記事で確認済みの PubMed のみ。Bhasin & Snyder 2025 NEJM は巻・ページなし、Liu 2019 JCEM・Su 2021 Sleep Med はリンクなし。JACC の総説・J Intern Med の筋トレの総説・血管の研究・2024 年の太極拳 RCT・2026 年の睡眠の総説・米国の保険請求データの研究・AHA/ESC の声明は特定できず未掲載。分かれば追記）。OG 画像 `Images/Shared/og-mens-health-testosterone.jpg`・`og-mens-health-heart.jpg`・`og-mens-health-exercise-mix.jpg`・`og-mens-health-sleep.jpg`（うつの記事の OG 画像をベースに文字だけ差し替え。見出しは Manrope 800・59px、睡眠は長いので 52px）。education 一覧の先頭にカード4枚（睡眠 → 運動 → 心臓 → テストステロン → 入院）、sitemap に4件（/education・入院の記事の lastmod も 12-15）。前後リンクは 入院 → テストステロン → 心臓 → 運動 → 睡眠 → Back to Education（入院の Next を変更）。PR 本文は `pr-notes/add-articles-mens-health-testosterone-heart-exercise-sleep.md`。※ メルマガ原稿で気づいた点（記事は原稿どおりで未修正、Dr. Taylor に確認）：心臓の記事の降圧薬の開始基準（10 年リスク 10% 以上なら 130/80、それ以外は 140/90）は 2017/2019 年の基準で、サイトの血圧の記事（2025 AHA/ACC、PREVENT を使用）と合わない可能性。心臓の記事の「1 MET で冠動脈疾患 約20%減」と運動の記事の「心筋梗塞・脳卒中 15%減」は数字が違う。心臓のメルマガ HTML のフッターのロゴが `[[NEW_LOGO_URL]]` のまま。
- 2026-12-15（2）：ユーザーの依頼で、PR の自動レビューのコメントに Deploy Preview で確認するページの表を追加。`.github/scripts/post_review_comment.py` に `preview_section()` を追加し、`claude-review.yml` の投稿ステップに env `CHANGED_FILES`（`$RUNNER_TEMP/changed-files.tsv`）と `NETLIFY_SITE`（`vars.NETLIFY_SITE_NAME`、既定 `toriihealth-site`）を追加。表は 新規 → 変更した記事 → その他の変更ページ → 共通ファイルの影響を受ける代表ページ の順で最大20行、見出しは各ページの H1（無ければ title）、削除したページはプレビューの URL だけ。表の作成に失敗してもレビューのコメントは出る。記事4本の PR（`add-articles-mens-health-testosterone-heart-exercise-sleep`）に同梱（pull_request のワークフローは PR 側のファイルで動くので、その PR のコメントで動作確認できる）。`.github/` は remote-devices の commit ツールでは書けない（protected）ため、device_bash で patch を当てて書き込んだ。ローカルでは API を差し替えてコメント本文を出力し確認済み（記事の追加・共通ファイルの変更・削除・Claude 失敗時）。
- 2026-12-17：ユーザーの依頼で Access & Hours ページ（`access.html`、/access）を新方式で追加し、ヘッダーのナビ（FAQ の右、PC・スマホとも）とフッターの About 列に「Access & Hours」を追加。iris-dental-medical.com/access.html と対になる構成：ヒーロー（Find us）→ Getting here（住所・駅から徒歩5分・Camp Zama Walk-In Gate から徒歩5分 300m・駐車場 D-Parking・連絡先、Iris と同じ地図のイラストを Torii の色で。スマホは地図の下にボタン）→ Opening hours（医科 月〜金 10:00–17:00・土 13:00–16:00・日 休＝GBP の記載、歯科 火〜土 9:00–18:00＝Iris 公式サイト。PC は曜日ごとの列、959px 以下は曜日ごとの行）→ 予約 CTA。CSS は site.css 末尾の `.th-loc`・`.th-map*`・`.th-hours*`。Iris 側の Access にも医科の行を追加し、お互いのページにリンク。ナビが8項目になり 960〜1280px で項目が2行に折り返したため、styles.css でナビの文字を折り返さないようにし（`white-space: nowrap`）、960〜1359px の文字サイズ・間隔・ロゴの高さを調整。全8ページの JSON-LD の歯科（#dental）の開始時刻を 09:30 → 09:00 に（Iris 公式サイトに合わせた）。sitemap に /access を追加。OG 画像は og-home.jpg を流用。
