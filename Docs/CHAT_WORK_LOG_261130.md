# Chat Work Log

## 2026-12-02

### 2026-12-02 22:11 JST - Codex GPT-5 - 種別: 依頼内容 - [R261202-01] OWL3D Shift の立体視方式分析と品質向上案

```text
★こちらの製品の立体視方法を分析して、現在のアプリ品質の向上の為、取り入れ可能な内容はりますか？
[https://store.owl3d.com/products/owl3d-shift?sca_ref=12577665.NYy6tcBJxnF0](https://store.owl3d.com/products/owl3d-shift?sca_ref=12577665.NYy6tcBJxnF0)

[https://www.youtube.com/watch?v=3tzcJHJmUzM](https://www.youtube.com/watch?v=3tzcJHJmUzM)
```

- 使用モデル予定: Codex GPT-5（実行環境上、動的なモデル切替権限なし）
- 工程・工数見積: 現行実装確認 10〜15分、製品・動画・関連一次情報調査 10〜20分、比較評価と導入案作成 10〜15分、記録・検証 5分
- 理由: 外部製品の表示原理と現行 WebGL / Head-Coupled Perspective 実装を横断して比較するため、設計・ブラウザ互換性の判断に適したモデルを使用する。
- 注記: 指示先頭の `★` は Claude 用フラグだが、現在の実行AIは Codex であるため、原文を保持したうえで Codex として調査する。

### 2026-12-02 22:17 JST - Codex GPT-5 - 種別: 作業結果 - [R261202-01] OWL3D Shift の立体視方式分析と品質向上案

    はい、取り入れられる内容があります。ただし、OWL3D Shiftの決定的な強みである「左右眼へ別画像を送るレンチキュラーパネル」は専用ハードなので、通常のiPhone／PC画面には移植できません。P-3Dで有効なのは、その前後にあるソフトウェア設計です。

    OWL3D Shiftは、ローカルAIによるDepth解析、左右眼用レンダリング、円筒レンチキュラー、単一利用者の両眼追跡を組み合わせています。14インチ4K・60Hzで、3D時は1920×2160、推奨視距離50〜70cmです。[公式製品説明](https://www.owl3d.com/shift)、[公式仕様](https://www.owl3d.com/shift/support)

    紹介動画でも、上部カメラによる眼位置追跡、頭移動に応じたglTFモデルの視点変化、動画・画像・YouTubeのLive 3D化、GPU負荷が確認できます。ただしカメラ撮影では左右眼像が重なって見えるため、実際の裸眼品質は動画だけでは判定できません。[紹介動画](https://www.youtube.com/watch?v=3tzcJHJmUzM)

    | 優先度 | P-3Dへ導入する内容 | 期待効果 |
    |---|---|---|
    | P0 | 顔追跡の複数フレーム再校正、外れ値除去、静止時デッドバンド、一時ロスト保持 | 静止時の揺れ、開始姿勢依存、再取得時のジャンプを低減 |
    | P0 | `Comfort / Standard / Pop`プリセット | 現行の視差量・基準面・前後ズームを安全な組合せで選べる |
    | P1 | 任意実行の端末内Depth自動生成 | 室内・建物・複数人物を中心ガウスではなく画像構造に沿って立体化 |
    | P1 | Depth格子メッシュ＋Off-Axis Projection | 現行UVずらしのゴム状歪みを減らし、遮蔽と透視変化を幾何的に整合 |
    | P2 | Half／Full-SBS出力 | OWL3D Shift、3D TV、VRプレイヤーで両眼立体表示可能 |

    最初に着手すべきは顔追跡安定化です。現行コードは約35ms間隔で、鼻1点をX/Y、両目外端距離をZに使い、最初の有効1フレームを距離基準にしています。描画平滑化はありますが、入力外れ値・静止時微振動・ロスト復帰の専用処理はありません。OWL3Dもv2.3.0で静止時の追跡、60fpsカメラ、再校正、Comfort／More Popを改善しており、同じ品質課題への有効な手本です。[v2.3.0更新内容](https://www.owl3d.com/blog/releasesv230)

    次点は自動Depthです。P-3Dは既に任意Depth Map、人物マスク、3層視差、基準面、擬似背景補完を持つため、Depth Anything V2 Smallなどの結果を既存経路へ接続できます。ただしiPhone SafariではWebGPUを前提にせず、静止画・明示操作・低解像度入力から試し、WASM／WebGLの速度とメモリを実測すべきです。[Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2)、[ONNX Runtime Web対応表](https://onnxruntime.ai/docs/get-started/with-javascript/web.html)

    現段階では、レンチキュラー再現、外部送信が必要なOWL3D Cloud API、Live動画Depth化、glTF Viewer追加、方式が非公開のPhoto 3Dを3D Gaussian Splattingと決めつけた導入は勧めません。今回確認できた公開APIは動画をSBSへ変換するCloud APIで、Shiftの眼追跡・光学weavingを直接制御する公開SDKは確認できません。[Cloud API](https://www.owl3d.com/docs/api)

    詳細な比較、段階導入案、合格基準は [OWL3D_SHIFT_ANALYSIS_261202.md](/Volumes/DATA/XCode_Project/P-3D/Docs/OWL3D_SHIFT_ANALYSIS_261202.md) に記録しました。

    | 回 | 観点・方法 | 使用モデル | 新規指摘 | 解消 | 残 |
    |---|---|---|---|---|---|
    | 1 | 公開仕様・動画字幕と記述の突合 | Codex GPT-5 | 用語誤記1件（低） | 修正済み | 0 |
    | 2 | 現行shader・追跡コード・プロジェクト目的との対応確認 | Codex GPT-5 | 0件 | — | 0 |

    - 検証: `python3 scripts/ci/web_regression_gate.py` は36項目PASS、`js_python_min_iou=0.9615`。Markdown差分検査PASS。
    - 未検証: OWL3D Shift実機の両眼品質、iPhone Safari実機の候補方式、Pages配信は未確認（Private維持のため停止中）。今回は調査のみでアプリコード変更なし。
    - 使用モデル: Codex GPT-5。動的切替なし。概算作業時間10分。
    - コミット／push: 分析本体 `c3a5045` を含め、作業結果ログも `origin/main` へpushし同期確認済み。既存の未追跡QC画像と`Sample1.png`削除は変更・コミットしていない。
    - バージョン変更なし（v2026.10.28 / `live2d-parts r14` のまま）。

### 2026-12-02 22:23 JST - Codex GPT-5 - 種別: 依頼内容 - [R261202-02] OWL3D分析の全改善項目を実装

```text
★すべて対応して
```

- 承認範囲: R261202-01で提案した5項目（追跡安定化・Comfort/Standard/Pop・端末内自動Depth・2.5Dメッシュ＋Off-Axis Projection・SBS出力）のユーザー向け仕様変更と実装。
- 使用モデル予定: Codex GPT-5（実行環境上、動的なモデル切替権限なし）。
- 工程・工数見積: 現行差分・テスト構成確認20〜30分、回帰テスト追加30〜45分、機能別実装60〜120分、ブラウザ・ゲート・レビュー・文書・commit/push 40〜60分。
- 理由: 顔追跡、AI推論、WebGL再投影、出力形式、iPhone Safari互換性を横断する大規模変更のため、設計・実装・FAIL解析・最終検証を同一の上位モデルで行う。
- 注記: 指示先頭の`★`はClaude用フラグだが、現在の実行AIはCodexであるため、原文を保持してCodexとして実装する。

### 2026-12-02 22:41 JST - Codex GPT-5 - 種別: 作業結果 - [R261202-02] OWL3D分析の全改善項目を実装

- 実装: 顔追跡を鼻1点から左右各4点の目中心＋鼻＋両頬へ変更し、18フレーム中央値較正、位置／大きさ外れ値除去、速度適応平滑化、静止デッドバンド、260msロスト保持、中央への減衰復帰、手動中央合わせ、推論時間に応じた18／35ms間隔切替を追加。
- 実装: `Comfort / Standard / Pop / カスタム`を追加し、視差量、空間強調、ゼロ視差面、前後視点、輪郭補正、メッシュ強度、SBS眼間視差を一括設定。個別操作時はカスタムへ移行。
- 実装: 固定コミットのDepth Anything V2 Small量子化ONNX（約27.3MB）を明示操作で取得し、長辺518px以下・14の倍数へ整形、端末内WASM推論、2〜98 percentile正規化を既存Depth textureへ接続。モデル読込90秒／推論120秒のタイムアウトと手動Depthへのフォールバックを追加。
- 実装: 65×65頂点（64×64セル）のDepth格子、ゼロ視差面、エッジ固定、視点X/Yを使う頂点shaderのOff-Axis投影を追加。Depthなし／視差低減設定では強度0。
- 実装: 現在フレームを左右眼別に静止描画して`gl.readPixels`で読み出し、Half-SBS（元幅）／Full-SBS（2倍幅）のPNGとして保存。動画出力ではないことを画面と文書へ明記。
- バージョン: `v2026.12.02 (owl3d-quality r15)`。

| 回 | 観点・方法 | 使用モデル | 新規指摘 | 解消 | 残 |
|---|---|---|---:|---:|---:|
| 1 | 実装差分、手動Depth互換、投影式、非同期失敗境界、較正中挙動 | Codex GPT-5 | 5件（手動Depthのalpha誤変換、透視係数相殺、Depth無期限待機、較正途中の移動、初期化失敗時ボタン表示） | 5 | 0 |
| 2 | 修正後差分、文書整合、全回帰ゲート、ローカル実ブラウザ | Codex GPT-5 | 0件 | — | 0 |

- 修正前回帰: 新しい検査を先に追加し、未実装状態で`FAIL: 端末内Depth自動生成のUIがありません`を確認。
- 自動検証: `python3 scripts/ci/web_regression_gate.py`は全項目PASS。JavaScript構文、Depth percentile正規化、複数ランドマーク顔計測、固定モデルURL、タイムアウト、UI、64×64格子、SBS経路、既存回帰を確認。`js_python_min_iou=0.9615`。`git diff --check` PASS。
- 依存確認: Depthモデル固定URLはRange取得でHTTP 206、1 byte取得を確認。
- ブラウザ検証: `http://127.0.0.1:8765/?p3dTest=1`で初期画像、Standard／Pop切替、Depth自動生成完了、2.5Dメッシュ、Half-SBS PNG保存（870×1304、2.2MB）、60fps、console warn/error 0件を確認。検証PNGはゴミ箱へ移動。
- 未検証: iPhone Safari実機のカメラ権限、顔追跡の実動作・精度、Depth推論時のメモリ、Half／Full-SBS保存、長時間安定性。MacローカルHTTPでは代替しない。GitHub PagesはPrivate維持のため未配信・未確認。
- 使用モデル: Codex GPT-5。動的切替なし。概算作業時間20分。
- コミット／push: 実装・検査・文書を`b340ea5`（`Request: R261202-02`）として`origin/main`へpush済み。既存の`Sample1.png`削除と未追跡QC画像群は変更・コミットしていない。

### 2026-12-02 22:45 JST - Codex GPT-5 - 種別: 依頼内容 - [R261202-03] file://起動でデモ画像が表示されない

```text
デモ画像が表示されない
```

- 使用モデル予定: Codex GPT-5（動的切替なし）。
- 工程・工数見積: file://実ブラウザ再現・原因確認10分、互換起動経路の実装10〜20分、回帰検査・レビュー・文書・commit/push10分。
- 理由: ブラウザのローカルファイル制約、画像テクスチャ、起動導線を横断して原因を確認し、既存HTTP／Pages経路を壊さず修正するため。

### 2026-12-02 22:47 JST - Codex GPT-5 - 種別: 作業結果 - [R261202-03] file://起動でデモ画像が表示されない

- 根本原因: 開かれていたURLが`file:///Volumes/DATA/XCode_Project/P-3D/index.html`だった。`file://`ではローカル画像をCanvas／WebGLテクスチャへ渡す処理がブラウザ制約で拒否される。既存実装・README・ARCHITECTUREにもHTTP配信が前提として明記済みで、アプリコードの回帰ではない。
- 対応: `/Volumes/DATA/XCode_Project/P-3D`を`http://127.0.0.1:8765/`で配信し、Codexのアプリ内ブラウザを`http://127.0.0.1:8765/index.html`へ切り替えてユーザーへ残した。
- 検証: デモ「激烈ゆるキャラ」の画像と立体設定UIが表示され、60fps、画面エラーなし、console warn/error 0件を確認。
- レビュー: 1回目は起動URL・既存起動スクリプト・file制約を照合、2回目はHTTP実表示・fps・consoleを確認。新規指摘0件。
- 未変更: アプリコード・バージョン（`v2026.12.02 / owl3d-quality r15`）。PagesはPrivateのため未使用。既存の`Sample1.png`削除と未追跡QC画像群は変更していない。
- 使用モデル: Codex GPT-5。動的切替なし。概算作業時間2分。
