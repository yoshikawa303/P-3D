#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "index.html"
AUTO_MANIFEST = ROOT / "assets" / "demos" / "auto-demos.js"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def displayed_aspect_after_contain_uv(screen_aspect: float, image_aspect: float) -> float:
    """Return the physical aspect produced by the shader's contain transform."""
    ratio = screen_aspect / image_aspect
    if ratio > 1.0:
        normalized_width, normalized_height = 1.0 / ratio, 1.0
    else:
        normalized_width, normalized_height = 1.0, ratio
    return screen_aspect * normalized_width / normalized_height


def extract_js_function(html: str, name: str) -> str:
    match = re.search(
        rf"^function {re.escape(name)}\(.*?^\}}",
        html,
        re.DOTALL | re.MULTILINE,
    )
    require(match is not None, f"JavaScript関数を取得できません: {name}")
    return match.group(0)


def main() -> int:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_demo_manifest.py")],
        cwd=ROOT,
        check=True,
    )
    html = INDEX.read_text(encoding="utf-8")

    require(
        "if(ratio>1.0) p.x*=ratio;" in html,
        "横長画面では画像UVのX軸を補正し、縦横比を保持してください",
    )
    require(
        "else p.y/=ratio;" in html,
        "縦長画面では画像UVのY軸を補正し、縦横比を保持してください",
    )
    for screen_aspect, image_aspect in [
        (2.0, 1.0),
        (0.5, 1.0),
        (16.0 / 9.0, 4.0 / 3.0),
        (9.0 / 19.5, 688.0 / 922.0),
    ]:
        actual_aspect = displayed_aspect_after_contain_uv(screen_aspect, image_aspect)
        require(
            abs(actual_aspect - image_aspect) < 1e-9,
            f"contain補正後の画像比率が不正です: {screen_aspect=} {image_aspect=} {actual_aspect=}",
        )

    require('id="effectMode"' in html, "立体表現モードの選択UIがありません")
    for demo_path in [
        "assets/demos/demo-mascot.jpg",
        "assets/demos/demo-mascot-background.jpg",
        "assets/demos/demo-mascot-foreground.png",
        "assets/demos/demo-heroine.jpg",
        "assets/demos/demo-heroine-background.jpg",
        "assets/demos/demo-heroine-foreground.png",
        "assets/demos/demo-fluffy.jpg",
        "assets/demos/demo-fluffy-background.jpg",
        "assets/demos/demo-fluffy-foreground.png",
        "assets/demos/standee-stage.jpg",
        "assets/demos/demo-standee-girl-celestial.png",
        "assets/demos/demo-standee-girl-celestial-thumb.png",
        "assets/demos/demo-standee-girl-cyber.png",
        "assets/demos/demo-standee-girl-cyber-thumb.png",
        "assets/demos/demo-standee-man-royal.png",
        "assets/demos/demo-standee-man-royal-thumb.png",
        "assets/demos/demo-standee-man-street.png",
        "assets/demos/demo-standee-man-street-thumb.png",
        "assets/demos/demo-mascot-standee-thumb.png",
        "assets/demos/demo-fluffy-standee-thumb.png",
    ]:
        require((ROOT / demo_path).is_file(), f"デモ画像がありません: {demo_path}")
        require(demo_path in html, f"デモ画像がUIから参照されていません: {demo_path}")
    for element_id, label in [
        ("demoNext", "デモ画像切替ボタン"),
        ("demoGallery", "デモ画像ギャラリー"),
        ("backgroundLayerFile", "背景レイヤー個別読込"),
        ("foregroundLayerFile", "前景レイヤー個別読込"),
        ("characterScale", "読込キャラ表示倍率"),
        ("characterOffsetX", "読込キャラ左右位置"),
        ("characterOffsetY", "読込キャラ上下位置"),
        ("resetCharacterPlacement", "読込キャラ配置初期化"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}がありません")
    require("const DEMO_ASSETS=[" in html, "デモ画像のプリセット定義がありません")
    require('src="assets/demos/auto-demos.js"' in html, "自動デモマニフェストが読み込まれていません")
    require("...(window.P3D_AUTO_DEMOS||[])" in html, "自動デモがプリセットへ統合されていません")
    require("function appendAutoDemoCards()" in html, "自動デモのギャラリー表示処理がありません")
    manifest = AUTO_MANIFEST.read_text(encoding="utf-8")
    require("window.P3D_AUTO_DEMOS=" in manifest, "自動デモマニフェストが生成されていません")
    auto_demos = json.loads(manifest.split("=", 1)[1].rstrip(";\n"))
    require(len(auto_demos) >= 7, "背景分離済みの自動デモが7件ありません")
    for demo in auto_demos:
        for key in ("src", "background", "foreground"):
            require((ROOT / demo[key]).is_file(), f"自動デモ素材がありません: {demo[key]}")
    require("function loadDemo(index" in html, "デモ画像を読み込む処理がありません")
    require("uniform sampler2D u_backgroundTex;" in html, "デモ背景の独立テクスチャがありません")
    require("uniform sampler2D u_foregroundTex;" in html, "透過立ち絵の独立テクスチャがありません")
    require("uniform float u_hasLayeredDemo;" in html, "2層デモの切替uniformがありません")
    require("uniform float u_characterScale;" in html, "読込キャラ表示倍率uniformがありません")
    require("uniform vec2 u_characterOffset;" in html, "読込キャラ位置uniformがありません")
    require("vec2 characterSourceUV(vec2 displayUV)" in html, "前景だけへ適用するキャラ配置座標変換がありません")
    require("foregroundUV=characterSourceUV(foregroundUV);" in html, "キャラ配置が前景UVへ適用されていません")
    require("vec4 sourceColorAt(vec2 uv)" in html, "背景と透過立ち絵の合成処理がありません")
    require(
        'src:"assets/demos/demo-heroine.jpg",background:"assets/demos/demo-heroine-background.jpg",foreground:"assets/demos/demo-heroine-foreground.png"' in html,
        "美少女キャラデモが背景と透過キャラの2層構成ではありません",
    )
    require(html.count("data-demo-index=") >= 9, "背景なしゆるキャラ／モフモフを含む9種類以上のデモがありません")
    require("ゆるアクスタ（透過）" in html, "背景なしゆるキャラのアクスタデモがありません")
    require("モフモフアクスタ（透過）" in html, "背景なしモフモフ動物のアクスタデモがありません")
    for element_id, label in [
        ("autoMotion", "アクスタ自動モーション切替"),
        ("motionStrength", "簡易重力モーション強度"),
        ("motionStyle", "動きの大きさ"),
        ("windStrength", "風・なびき"),
        ("expression", "表情"),
        ("talkMode", "会話口パク"),
        ("blinkRate", "瞬き回数"),
        ("blinkSpeed", "瞬きの速さ"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    for uniform in [
        "uniform float u_autoRigEnabled;",
        "uniform vec2 u_bodyMotion;",
        "uniform vec2 u_headMotion;",
        "uniform vec2 u_materialMotion;",
        "uniform vec2 u_propMotion;",
        "uniform vec4 u_rigCenters;",
        "uniform vec4 u_rigRadii;",
        "uniform vec4 u_materialRegion;",
        "uniform float u_standeeMode;",
    ]:
        require(uniform in html, f"アクスタ疑似リグのshader uniformがありません: {uniform}")
    require("function stepRigSpring(" in html, "簡易重力ばねの更新処理がありません")
    require("const rigSprings=" in html, "部位別の独立ばね状態がありません")
    require("for(const part of activeRigParts)" in html, "追加部位を含む独立ばね更新がありません")
    require("rigMotionTarget(part,seconds,strength)" in html, "部位別アルゴリズムをばねへ反映していません")
    require("vec2 riggedForegroundUV(vec2 uv)" in html, "部位別の微小UV変形がありません")
    require("float acrylicSweep=" in html, "アクスタ内側の透明素材表現がありません")
    require("acrylicRim" not in html, "アクスタへ常時着色する輪郭反射が残っています")
    require(
        "abs((base.x+base.y*0.24)-(0.16+mod(u_time*0.075,1.28)))/0.13" in html,
        "アクスタ反射帯を0〜1へ収める幅正規化がありません",
    )
    require("function alphaBounds(source,width=192)" in html, "透過輪郭の自動認識がありません")
    require("const bounds=alphaBounds(source,512);" in html, "アクスタ接地位置を512px幅で測っていません（192px縮小では足先が浮きます）")
    require("function inferRigProfile(source)" in html, "人物／動物／物体の共通リグ推定がありません")
    require("function prepareStandeeForStage(source,demo)" in html, "展示背景へアクスタを自動配置できません")
    # 回転台の透明天板は画像高さ0.769（奥の縁）〜0.824（手前の縁）。中心0.797以下だと奥の縁へ乗って浮いて見える。
    contact_match = re.search(r"const STANDEE_STAGE_CONTACT_Y=(0\.\d+);", html)
    require(contact_match is not None, "回転台上面の接地線が定義されていません")
    require(0.80 <= float(contact_match.group(1)) <= 0.82, "アクスタの足元が回転台天板の手前側（0.80〜0.82）にありません")
    require("targetBottom=demo.stageBottom||STANDEE_STAGE_CONTACT_Y" in html, "アクスタの足元が回転台上面へ揃いません")
    require("targetBottom=demo.stageBottom||0.84" not in html, "古い回転台前縁の接地線が残っています")
    require("activeRigProfile=prepared?.rig||inferRigProfile(displayedForeground)" in html, "背景付きデモ全体の認識結果を自動リグへ使用していません")
    require("activeRigProfile&&hasLayeredDemo&&$(\"#autoMotion\").checked" in html, "アクスタ以外でLive2D風モーションが無効です")
    require("activeRigProfile&&activeStandee&&hasLayeredDemo" not in html, "アクスタ限定の旧モーション条件が残っています")
    require("uniform vec4 u_live2dMotion;" in html, "瞬き・口元・呼吸のLive2D風uniformがありません")
    require("uniform vec4 u_bodyRegion;" in html, "胴体領域を独立認識していません")
    require("uniform float u_groundAnchor;" in html, "背景内の接地基準がありません")
    require("uniform vec2 u_motionRange;" in html, "背景内の許容稼働範囲がありません")
    require("float anchoredMotionWeight(vec2 uv)" in html, "足元へ向けて前景視差を減衰できません")
    require("mix(backgroundOffset,foregroundOffset,anchoredMotionWeight(base))" in html, "背景と足元の共通座標がありません")
    require("vec2 portalPivot=vec2(0.5,displayGroundAnchor());" in html, "背景透視変形が接地点を中心にしていません")
    require("float displayGroundAnchor()" in html and "float sourceAnchoredMotionWeight(vec2 uv)" in html, "キャラ配置変更後の接地点を表示座標へ変換していません")
    require("(1.0-anchoredMotionWeight(base))*u_hasLayeredDemo" in html, "ポータル背景が接地点で固定されていません")
    require("clamp(offset,-u_motionRange,u_motionRange)" in html, "前景と背景の稼働範囲制限がありません")
    require("float eyeBand=" in html and "float mouthBand=" in html, "顔領域の自動モーションがありません")
    require("naturalBlinkPulse(now,autoRigActive)" in html and "const breathMotion=" in html, "不規則な自動瞬き・呼吸がありません")
    require("nextBlinkAt=now+nextBlinkInterval(rate)" in html and "Math.exp(0.5*gaussianRandom())" in html, "瞬き間隔が固定周期のままです（対数正規の揺らぎがありません）")
    require("blinkQueued" in html and "blinkPeak=Math.random()<0.15" in html, "二度瞬き・浅い瞬きがありません")
    require("const closeEnd=0.38" in html or "closeEnd=0.38" in html, "瞬きの閉じ速度と開き速度が非対称ではありません")
    for control_id in ("motionStyle", "windStrength", "expression", "talkMode", "blinkRate", "blinkSpeed"):
        require(f'id="{control_id}"' in html, f"表情・動きの大きさ操作 {control_id} がありません")
    for style in ("calm", "lively", "dynamic"):
        require(f'value="{style}"' in html, f"動きの大きさ {style} がありません")
    for expr in ("normal", "smile", "serious"):
        require(f'value="{expr}"' in html, f"表情 {expr} がありません")
    for part_id in ("eye-left", "eye-right", "mouth", "cloth"):
        require(f'id:"{part_id}",role:"feature"' in html, f"特徴部位 {part_id} が部位リストにありません")
    require(all(name in html for name in ("u_eyeL", "u_eyeR", "u_mouthR", "u_clothR", "u_featureGain", "u_legacyFace")), "目・口・服の個別範囲ユニフォームがありません")
    require("talkingMouthOpen" in html and "drift:.17" in html, "会話の口パク・視点の自動ゆらぎがありません")
    require("naturalMouthPulse(now,autoRigActive)" in html and "const mouthMotion=" in html and "nextMouthAt=now+3000+Math.random()*5000" in html, "口の自動開閉が不規則間隔ではありません（周期的な口パク禁止）")
    require("const respiration=Math.sin(seconds*1.38);" in html, "体幹と胸で共有する呼吸位相がありません")
    require('id="motionStrength" type="range" min="0" max="1" step="0.01" value="0.75"' in html, "Live2D風モーションの初期強度が視認可能な値ではありません")
    require("*0.00135*scale" in html and "*0.00620" in html, "ON/OFF差を視認できる部位別振幅がありません")
    require("足元は背景の接地点へ保持します" in html, "接地保持のUI説明がありません")
    for tab_id, label in [
        ("image", "画像"),
        ("live2d", "Live2D"),
        ("lighting", "照明"),
        ("effects", "立体"),
        ("device", "入力"),
    ]:
        require(f'id="tab-{tab_id}"' in html, f"設定タブがありません: {label}")
        require(f'data-tab-panel="{tab_id}"' in html, f"設定タブ画面がありません: {label}")
    require('id="settingsTabs"' in html, "設定タブのタブリストがありません")
    require('id="tab-crop"' not in html and 'id="contourCrop"' in html, "切抜UIは画像タブへ統合し、独立タブは廃止します")
    require("function switchSettingsTab(" in html, "設定タブの切替処理がありません")
    require(
        html.index('id="file"') < html.index('id="demoGallery"'),
        "画像選択ボタンをデモ画像の前へ配置してください",
    )
    for element_id, label in [
        ("rigDebug", "Live2D解析デバッグ切替"),
        ("debugShowBackground", "背景素材レイヤ切替"),
        ("debugShowCharacter", "キャラ素材レイヤ切替"),
        ("debugShowMask", "認識マスクレイヤ切替"),
        ("debugShowDepth", "奥行き認識範囲レイヤ切替"),
        ("debugShowWireframe", "部位ワイヤーフレーム切替"),
        ("debugShowBones", "ボーン切替"),
        ("debugShowTags", "認識タグ番号切替"),
        ("rigPartList", "常時表示の編集対象部位リスト"),
        ("rigPartName", "部位名編集"),
        ("addRigPart", "部位追加"),
        ("deleteRigPart", "部位削除"),
        ("partMotionEnabled", "部位モーションON/OFF"),
        ("partMotionPreset", "部位モーションアルゴリズム"),
        ("partMotionStrength", "部位モーション強度"),
        ("partGravity", "部位重力"),
        ("partStiffness", "部位ばね"),
        ("partDamping", "部位減衰"),
        ("partParent", "親部位選択"),
        ("partInheritMotion", "親モーション継承ON/OFF"),
        ("partInheritAmount", "親モーション継承量"),
        ("resetRigPart", "部位自動推定復元"),
        ("duplicateRigPart", "部位複製"),
        ("bonePointList", "ボーンポイント一覧"),
        ("addBoneRoot", "ボーン起点追加"),
        ("addBoneChild", "ボーン子ポイント追加"),
        ("deleteBonePoint", "ボーンポイント削除"),
        ("bonePointName", "ボーンポイント名編集"),
        ("bonePointType", "ボーンポイント種別"),
        ("bonePointParent", "ボーン親ポイント"),
        ("bonePointPart", "ボーン追随部位"),
        ("boneFollowAmount", "ボーン追随率"),
        ("boneRigStatus", "ボーン構造検証表示"),
        ("splitBoneSegment", "選択ボーン分割"),
        ("exportRig", "リグJSON保存"),
        ("rigProjectFile", "リグJSON読込（選択で自動読込）"),
        ("rigProjectFile", "リグJSON入力"),
        ("resetRig", "リグ全体リセット"),
        ("rigDebugStatus", "解析状態表示"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    for uniform in [
        "uniform float u_debugLayerMode;",
        "uniform float u_debugShowBackground;",
        "uniform float u_debugShowCharacter;",
    ]:
        require(uniform in html, f"元素材レイヤ分離表示のshader uniformがありません: {uniform}")
    require("function drawRigDebug(" in html, "Live2D解析結果のoverlay描画がありません")
    require("function rigPartDisplayState(" in html, "部位ガイドを実モーションへ追随させる座標処理がありません")
    require(
        "設定を閉じても、部位範囲とボーンを画像上で直接編集できます" in html,
        "iPhone／iPadで設定画面を閉じて編集する案内がありません",
    )
    require('id="rigPartList" size="6"' in html, "編集部位はドロップダウンでなく一覧選択にしてください")
    for old_id in ["rigPartSelect", "rigPartX", "rigPartY", "rigPartRadiusX", "rigPartRadiusY"]:
        require(f'id="{old_id}"' not in html, f"直接操作へ置き換えた旧部位スライダが残っています: {old_id}")
    require("const MAX_RIG_PARTS=24;" in html, "目・眉・口・首・服と腕脚分割を含む24部位上限がありません")
    require('length>12)issues.push("追加部位は12件までです")' in html, "追加12部位の構造検証上限が更新されていません")
    require("u_extraRegion11" in html and "u_extraMotion11" in html and "u_extraLayer3" in html and 'role==="custom").slice(0,12)' in html, "シェーダの追加部位枠が12件に拡張されていません")
    for part_id in ("forearm-left", "forearm-right", "shin-left", "shin-right"):
        require(f'id:"{part_id}",role:"custom"' in html, f"腕・脚の上下分割部位 {part_id} がありません")
    for part_id in ("brow-left", "brow-right", "neck"):
        require(f'id:"{part_id}",role:"feature"' in html, f"特徴部位 {part_id} がありません")
    require("u_featureMotion0" in html and "u_featureMotion3" in html and "const ownMotion=" in html, "特徴部位のばね（重力・ばね・減衰）が描画へ反映されていません")
    require('$("#partMotionPreset").disabled=part.role==="feature"' in html, "特徴部位の種類セレクトが固定されていません")
    require('($("#viewInputMode").value==="pointer"?1:0)' in html, "視点の自動ゆらぎが視線／傾き追従モードで抑止されていません")
    require("gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,px)" in html, "検証用 snapshot が描画バッファを読めません（preserveDrawingBuffer:false）")
    require("browL:brow(300,336,334)" in html and "browR:brow(70,107,105)" in html, "顔ランドマークによる眉の実測がありません")
    for human_part in ["頭", "二の腕 左", "二の腕 右", "前腕 左", "前腕 右", "手 左", "手 右", "上半身", "太もも 左", "太もも 右", "膝下 左", "膝下 右", "首", "眉 左", "眉 右"]:
        require(f'label:"{human_part}"' in html, f"人物向けLive2D部位がありません: {human_part}")
    require("function buildHumanRigParts(" in html, "人物向け部位の初期リグ生成がありません")
    require("function buildHumanBoneRig(" in html, "人物向け人体ボーン生成がありません")
    require("const POSE_MODEL_URL=" in html, "人物姿勢モデルが固定されていません")
    require("async function inferHumanPoseProfile(" in html, "人物姿勢ランドマーク認識がありません")
    require("profile.poseLandmarks" in html, "人物リグへ姿勢ランドマークを渡していません")
    require("return [name,[Math.max(.01,Math.min(.99,x)),Math.max(.01,Math.min(.99,y)),value[2]]]" in html, "人物姿勢ランドマークを名前付き座標として保持していません")
    require("uniform vec4 u_corePartAngles;" in html, "方向付き人物部位をshaderへ渡せません")
    require("uniform vec4 u_extraPartAngles;" in html, "追加人物部位の方向をshaderへ渡せません")
    require(html.count('rigType:"human"') >= 5, "人物デモが人物向けリグ種別へ分類されていません")
    require(
        "左／右はキャラクター本人基準" in html,
        "人物部位の左右基準が画面へ明記されていません",
    )
    require("function addRigPart(" in html, "部位追加処理がありません")
    require("function deleteSelectedRigPart(" in html, "部位削除処理がありません")
    require("function effectiveRigMotion(" in html, "親子モーションの合成処理がありません")
    require("function wouldCreateRigCycle(" in html, "循環する親子関係を防止していません")
    for preset, label in [
        ("face", "顔（微細追従）"),
        ("eyes", "目（瞬き・視線）"),
        ("mouth", "口（開閉）"),
        ("hair", "髪（柔体）"),
        ("hand", "手（安定追従）"),
        ("chest", "胸部弾性（2軸遅延）"),
        ("hips", "腰・臀部（低周波）"),
        ("propRigid", "小物（剛体移動）"),
        ("tail", "尻尾（しなり）"),
    ]:
        require(f'value="{preset}">{label}' in html, f"部位別モーションがありません: {label}")
    require("float rigRigidAt(" in html, "小物を形状変形させない剛体範囲移動がありません")
    require("uniform vec4 u_corePartRigid;" in html, "標準部位の剛体フラグがありません")
    require("uniform vec4 u_extraPartRigid;" in html, "追加部位1〜4の剛体フラグがありません")
    require("uniform vec4 u_extraPartRigid2;" in html, "追加部位5〜8の剛体フラグがありません")
    require('chestMotion:true' in html, "既知の女性デモへ胸部モーション許可が明示されていません")
    require('chestMotion:false' in html, "男性デモで胸部モーションを禁止していません")
    require("profile.chestMotion===true" in html, "胸部自動追加が明示メタデータだけに限定されていません")
    require("uniform vec4 u_corePartEnabled;" in html, "削除／無効化した標準部位をshaderへ反映できません")
    for index in range(8):
        require(f"uniform vec4 u_extraRegion{index};" in html, f"追加部位{index + 1}のshader領域がありません")
        require(f"uniform vec2 u_extraMotion{index};" in html, f"追加部位{index + 1}のshaderモーションがありません")
    require("function applyRigPartControls(" in html, "部位ごとのモーション編集処理がありません")
    require("function resetSelectedRigPart(" in html, "編集部位を自動推定へ戻せません")
    require("const MAX_BONE_POINTS=24;" in html, "ボーンポイント数の安全上限がありません")
    for bone_type, label in [("root", "起点"), ("joint", "関節"), ("branch", "分岐"), ("end", "終点")]:
        require(f'<option value="{bone_type}">{label}</option>' in html, f"ボーン種別がありません: {label}")
    require("function buildBoneRigFromParts(" in html, "初期ボーン構造を生成できません")
    require("function addBonePoint(" in html, "ボーンポイントを追加できません")
    require("function deleteSelectedBonePoint(" in html, "ボーンポイントを削除できません")
    require("function applyBonePointControls(" in html, "ボーンポイントを編集できません")
    require("function bonePointDisplayState(" in html, "ボーンポイントが実モーションへ追随しません")
    require("function wouldCreateBoneCycle(" in html, "ボーンの循環参照を防止していません")
    require("function validateRigDefinition(" in html, "リグ構造の検証処理がありません")
    require("function duplicateSelectedRigPart(" in html, "部位を複製できません")
    require("function exportRigProject(" in html, "リグJSONを保存できません")
    require("async function importRigProject(" in html, "リグJSONを読み込めません")
    require("function resetRigDefinition(" in html, "リグ全体を自動推定へ戻せません")
    require("rigParts:" in html[html.index("function captureEditState()") :], "部位編集がUndo／Redo状態へ含まれていません")
    require("bonePoints:" in html[html.index("function captureEditState()") :], "ボーン編集がUndo／Redo状態へ含まれていません")
    edit_controls = html[html.index("const EDIT_CONTROL_IDS=") : html.index("function captureEditState()")]
    for control_id in ["characterScale", "characterOffsetX", "characterOffsetY"]:
        require(f'"{control_id}"' in edit_controls, f"{control_id}がUndo／Redo状態へ含まれていません")
    require('id="bgLayerStrength"' in html, "背景3層視差の強度スライダがありません")
    require('"bgLayerStrength"' in edit_controls, "背景3層視差がUndo／Redo状態へ含まれていません")
    require("vec2 backgroundLayerUV(" in html and "backgroundUV=backgroundLayerUV(base,backgroundUV);" in html, "背景3層視差がshaderへ適用されていません")
    require("gl.uniform1f(U.u_bgLayerStrength," in html and '"u_bgLayerStrength"' in html, "背景3層視差のuniformが転送されていません")
    require("function characterDisplayPoint(" in html, "配置後のキャラ座標へガイドを変換できません")
    require("function characterSourcePoint(" in html, "ガイド編集位置をキャラ元座標へ戻せません")
    require("characterDisplayPoint(x,y)" in html, "部位またはボーンガイドがキャラ配置へ追従しません")
    require("characterSourcePoint(requestedX,requestedY)" in html, "配置後の直接編集が元座標へ反映されません")
    require('guideDragTarget.startsWith("rig:")' in html, "ワイヤーフレーム中心を直接ドラッグ編集できません")
    require('guideDragTarget.startsWith("resize:")' in html, "ワイヤーフレーム範囲を直接リサイズできません")
    require('guideDragTarget.startsWith("bone:")' in html, "ボーンポイントをプレビュー上で直接移動できません")
    require('guideDragTarget.startsWith("rotate:")' in html, "部位楕円をプレビュー上で回転できません")
    require('return `bone-segment:${bone.id}`' in html, "ボーン線を選択できません")
    require("function splitSelectedBoneSegment(" in html, "選択ボーンを中点分割できません")
    require("guideHandles.rotations" in html, "部位楕円の回転ハンドルがありません")
    require("function boneSelectionScale(" in html, "高解像度画面に応じたボーン強調倍率がありません")
    require('id="debugShowTags" type="checkbox">タグ番号' in html, "認識タグ番号が初期OFFではありません")
    require('id="stopCamera"' in html and "function stopCamera(" in html, "デバイスタブからカメラを停止できません")
    require("float cleanLayerAlphaAt(vec2 uv)" in html, "透過立ち絵の低alpha色かぶりを除く境界処理がありません")
    require("float displacedForegroundMask=softSubjectMaskAt(foregroundUV);" in html, "移動後マスクを最終合成へ使用していません")
    require("foregroundMask=displacedForegroundMask;" in html, "移動前マスクが最終合成へ残る可能性があります")
    require("vec2 shadowUV=mix(base,foregroundUV,u_hasLayeredDemo);" in html, "背後影が移動前輪郭へ残ります")
    require("float groundBand=1.0-smoothstep" in html, "背後影が足元以外の全輪郭へ回り込みます")
    require("loadDemo(0,{hidePanel:false,recordHistory:false});" in html, "初回表示でデモ画像を鑑賞できません")
    require('aria-pressed="false"' in html, "デモ選択状態のアクセシビリティ属性がありません")
    for value, label in [
        ("0", "標準"),
        ("1", "ホログラム"),
        ("2", "簡易ポップ3D"),
        ("3", "振動3D（背景固定）"),
        ("4", "Depth多層3D"),
        ("5", "トリックポータル3D"),
    ]:
        require(
            f'<option value="{value}">{label}</option>' in html,
            f"立体表現モードがありません: {label}",
        )
    require('id="effectStrength"' in html, "効果強度の設定UIがありません")
    require("uniform float u_effectMode;" in html, "立体表現モードのshader uniformがありません")
    require("uniform float u_effectStrength;" in html, "効果強度のshader uniformがありません")
    require("vec3 hologramColor(float phase)" in html, "ホログラム色のshader処理がありません")
    for element_id, label in [
        ("combineEffects", "複合処理切替"),
        ("enableHologram", "ホログラム合成"),
        ("enableRelief", "ポップ3D合成"),
        ("enableVibration", "振動3D合成"),
        ("enableDepthLayers", "Depth多層3D合成"),
        ("enableTrickPortal", "トリックポータル3D合成"),
        ("hologramStrength", "ホログラム個別強度"),
        ("reliefStrength", "ポップ3D個別強度"),
        ("vibrationStrength", "前景微振動個別強度"),
        ("vibrationHorizontal", "前景微振動の横幅"),
        ("vibrationVertical", "前景微振動の上下幅"),
        ("vibrationSpeed", "前景微振動の速さ"),
        ("depthLayerStrength", "Depth多層個別強度"),
        ("trickPortalStrength", "トリックポータル個別強度"),
        ("edgeCleanup", "共通輪郭ぼかし"),
        ("hologramNearSuppression", "近景ホログラム抑制"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    require("function effectFlags()" in html, "単独モードと複合処理を統合する処理がありません")
    require("function effectStrengths()" in html, "複合処理ごとの独立強度を統合する処理がありません")
    for uniform in [
        "uniform float u_enableHologram;",
        "uniform float u_enableRelief;",
        "uniform float u_enableVibration;",
        "uniform float u_enableDepthLayers;",
        "uniform float u_enableTrickPortal;",
        "uniform float u_hologramStrength;",
        "uniform float u_reliefStrength;",
        "uniform float u_vibrationStrength;",
        "uniform vec3 u_vibrationTuning;",
        "uniform float u_depthLayerStrength;",
        "uniform float u_trickPortalStrength;",
        "uniform float u_edgeCleanup;",
        "uniform float u_hologramNearSuppression;",
    ]:
        require(uniform in html, f"複合／輪郭処理のshader uniformがありません: {uniform}")
    require("subjectBoundaryAt" not in html, "輪郭だけを抽出して再着色する処理が残っています")
    require("vec2(0.0024*u_vibrationTuning.x,0.0008*u_vibrationTuning.y)" in html, "前景微振動の安全な縦横上限がありません")
    require("u_time*mix(20.0,34.0,u_vibrationTuning.z)" in html, "前景微振動の速度調整がありません")
    require("softBlurAt" not in html, "元の合成画像を再サンプルする輪郭ぼかしが残っています")
    require("applyCommonCleanup" not in html, "移動前背景を境界へ混ぜる共通輪郭処理が残っています")
    require("float hologramDepthAttenuation=" in html, "Depthに応じたホログラム強度制御がありません")
    require("u_hologramNearSuppression" in html, "近景ホログラム抑制値をshaderで利用していません")
    for use in [
        "float hologramStrength=clamp(u_hologramStrength",
        "float reliefStrength=clamp(u_reliefStrength",
        "float vibrationStrength=clamp(u_vibrationStrength",
        "float depthLayerStrength=clamp(u_depthLayerStrength",
        "float trickPortalStrength=clamp(u_trickPortalStrength",
    ]:
        require(use in html, f"個別強度をshaderで利用していません: {use}")
    require("float portalInteriorAt(vec2 uv)" in html, "トリックポータル内側の領域判定がありません")
    require("float portalFrameAt(vec2 uv)" in html, "トリックポータルの額縁判定がありません")
    require("vec2 trickPortalBackgroundUV(vec2 uv,float strength)" in html, "背景の透視変形がありません")
    require("portalScene=mix(portalScene,foregroundColor.rgb,foregroundMask);" in html, "前景が額縁を越える合成順序になっていません")
    require("float portalAmount=clamp(u_enableTrickPortal*u_trickPortalStrength" in html, "背後影へポータル強度が反映されていません")
    for element_id, label in [
        ("depthFile", "Depth Map入力"),
        ("subjectMaskFile", "人物／物体マスク入力"),
        ("autoPerson", "端末内人物分離"),
        ("layerFromMask", "一枚絵の背景補完2層化"),
        ("clearMaps", "マップ解除"),
        ("mapStatus", "マップ状態表示"),
        ("lightX", "疑似光源X"),
        ("lightY", "疑似光源Y"),
        ("lightingStrength", "光・陰影強度"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    for uniform in [
        "uniform sampler2D u_depthTex;",
        "uniform sampler2D u_subjectMaskTex;",
        "uniform float u_hasDepthMap;",
        "uniform float u_hasSubjectMask;",
        "uniform vec2 u_viewNear;",
        "uniform vec2 u_viewMid;",
        "uniform vec2 u_viewFar;",
        "uniform vec2 u_lightDirection;",
        "uniform float u_lightingStrength;",
    ]:
        require(uniform in html, f"Depth多層描画のshader uniformがありません: {uniform}")
    require("float sampledDepthAt(vec2 uv)" in html, "任意Depth Mapの参照処理がありません")
    require("float subjectMaskAt(vec2 uv)" in html, "人物／物体マスクの参照処理がありません")
    require("vec3 depthNormalAt(vec2 uv)" in html, "Depth勾配から疑似法線を求める処理がありません")
    require("float fresnel=" in html, "ホログラムの視点依存Fresnel反射がありません")
    require("vec3 chromaticSample=" in html, "ホログラムの色収差視差がありません")
    require("layeredView=mix(u_viewFar,u_viewMid" in html, "遠景／中景の視差遅延合成がありません")
    require("layeredView=mix(layeredView,u_viewNear" in html, "近景の視差遅延合成がありません")
    require(
        "vec2 backgroundOffset=constrainMotionOffset(u_viewFar*u_depth*layeredBackgroundDisparity" in html,
        "背景Depthの遠景相対視差がありません",
    )
    require("float whiteHighlight=" in html, "人物／物体の入射光による白飛びがありません")
    require("float surfaceShadow=" in html, "光源と反対側の陰影がありません")
    require("float aerialDepth=" in html, "背景空間の遠方減衰がありません")
    for element_id, label in [
        ("enableSpatial", "裸眼3D強調切替"),
        ("spatialStrength", "空間強調"),
        ("zeroParallax", "ゼロ視差面"),
        ("viewDepth", "前後視点"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    for uniform in [
        "uniform float u_spatialEnhance;",
        "uniform float u_spatialStrength;",
        "uniform float u_zeroParallax;",
        "uniform float u_viewZ;",
    ]:
        require(uniform in html, f"裸眼3D強調のshader uniformがありません: {uniform}")
    require("float depthDisparityAt(float depth)" in html, "ゼロ視差面を基準にした奥行き視差がありません")
    require("depth-u_zeroParallax" in html, "手前と奥を逆方向へ分ける相対視差がありません")
    require("float contactShadowAt(vec2 uv)" in html, "視点連動の被写体背後影がありません")
    require("float spatialWindowShadeAt(vec2 uv)" in html, "画面面を固定する空間ウィンドウ陰影がありません")
    require("float softSubjectMaskAt(vec2 uv)" in html, "移動した被写体輪郭のソフト化がありません")
    require("const leftEye=lm[33],rightEye=lm[263]" in html, "顔サイズから前後位置を求めていません")
    require("faceScaleBaseline" in html and "targetZ=" in html, "顔の接近／離反追跡がありません")
    require("function smoothingFactor(rate,deltaSeconds)" in html, "更新レート非依存の視点追従がありません")
    require("1-Math.exp(-rate*deltaSeconds)" in html, "視点追従が経過時間で正規化されていません")
    require("selfie_multiclass_256x256/float32/1" in html, "固定版の人物部位分離モデルがありません")
    require("ImageSegmenter.createFromOptions" in html, "端末内人物分離の初期化がありません")
    require("function depthForPersonPart(category)" in html, "人物部位別Depth割当がありません")
    require("result.categoryMask.getAsUint8Array()" in html, "人物カテゴリマスクをテクスチャ化していません")
    require("function pseudoInpaintBackground(" in html, "人物除去領域の端末内擬似背景補完がありません")
    require("async function createLayeredSceneFromMask(" in html, "一枚絵を背景と透過前景へ分離する処理がありません")
    require("function pushPullFill(" in html and "pushPullFill(image.data,hole,width,height)" in html, "周囲背景から滑らかに連続させるpush-pull背景補完がありません")
    require("multiSourceFill(" not in html, "境界色の方向伝播による格子状の補完が残っています")
    require("function dilateHoleByDistance(" in html, "人物マスク外周を距離で広げる背景補完範囲がありません")
    require(
        "dilateHoleByDistance(hole,width,height,Math.max(3,Math.round(Math.max(width,height)*MARGIN_RATIO)))" in html
        and "MARGIN_RATIO=0.008" in html,
        "背景側へ人物の輪郭が残らず、ぼけた帯も広げない補完範囲(画像長辺の0.8%)がありません",
    )
    require(
        "function refinedSubjectAlpha(" in html and "function boxBlurFloat(" in html
        and html.count("refinedSubjectAlpha(guideSource,maskSource") >= 2,
        "粗い人物マスクを画像エッジへ吸着させるガイデッドフィルタ精密化が前景・背景補完の両方で使われていません",
    )
    require(
        "function detectGraphicOverlay(" in html and "function personMaskWithOverlay(" in html
        and "function combinePersonMasks(" in html and "function overlayFrontCanvas(" in html,
        "人物の手前にかかる文字・図形を検出して手前レイヤーへ分離する処理がありません",
    )
    require(
        "personMaskWithOverlay(sourceImage," in html and "buildLayerSet(sourceImage,subjectMaskCanvas,currentSubjectOverlay)" in html,
        "人物自動分離が手前レイヤー分離(personMaskWithOverlay/buildLayerSet)へ接続されていません",
    )
    require(
        "uniform sampler2D u_frontTex;" in html and "texture2D(u_frontTex,backgroundUV)" in html and "u_hasFront" in html,
        "手前レイヤーを人物の上へ重ねるshaderがありません",
    )
    require("function addFillDetail(" in html and "addFillDetail(image.data,original,hole,width,height)" in html, "補完背景の質感移植がありません")
    require("function decontaminateEdgeColors(" in html and "decontaminateEdgeColors(image.data,alpha,width,height" in html, "人物の縁の色（背景混じり）の除去がありません")
    require("function smoothMaskShape(" in html and "smoothMaskShape(filled,width,height" in html, "人物マスクの開閉処理がありません")
    require("function detectFaceFeatures(" in html and "runningMode:\"IMAGE\",numFaces:1" in html and "measured?.eyeL||" in html, "顔ランドマークによる目・口の実測配置がありません")
    require("async function detectFaceFeatures(source,faceHint=null)" in html and "detectFaceFeatures(source,faceHint)" in html and "頭部を拡大しても未検出" in html, "全身写真向けの頭部切り出し再検出（顔ランドマーク）がありません")
    require("Number.isFinite(testMotionOverride?.boost)" in html and "Number.isFinite(testMotionOverride?.blink)" in html, "テストフック未指定項目の既定値復帰（NaN描画消失の防止）がありません")
    require("min(abs(qL)*(1.0+(qL>0.0?4.5:0.9)*closeL),1.15)" in html, "瞬きの閉じ量（上まぶた4.5倍・下まぶた0.9倍の縦圧縮）が不足しています")
    require("const blend=boxBlurFloat(" in html, "補完範囲の縁を元画素へなじませる処理がありません")
    require("生成AIではなく端末内の近傍色補完" in html, "擬似背景補完と生成AIの違いが画面へ明記されていません")
    require("await createLayeredSceneFromMask()" in html, "人物自動分離の結果が2層立体化へ接続されていません")
    require("uniform float u_time;" in html, "フレーム同期時刻のshader uniformがありません")
    require("uniform vec2 u_texelSize;" in html, "輪郭検出用texelサイズのshader uniformがありません")
    require("uniform float u_motionScale;" in html, "視差低減用のshader uniformがありません")
    require("imageEdgeAt" not in html, "輪郭再強調に使われる画像エッジ検出が残っています")
    require(
        "backgroundUV=base;" in html,
        "振動3Dで背景を固定サンプリングしていません",
    )
    require(
        "float proceduralMask=smoothstep(0.42,0.72,proceduralDepthAt(uv));" in html,
        "Depth Map未使用時も前景マスクの裾が背景領域へ残らないようにしてください",
    )
    require(
        "const reduceMotion=window.matchMedia(\"(prefers-reduced-motion: reduce)\")" in html,
        "振動3Dが視差低減設定を参照していません",
    )
    require(
        "gl.uniform1f(U.u_motionScale,reduceMotion.matches ? 0 : 1)" in html,
        "視差低減設定をshaderへ渡していません",
    )
    require("requestAnimationFrame(render)" in html, "表示更新が画面リフレッシュへ追従していません")
    require(
        'gl.uniform1f(U.u_effectMode,parseFloat($("#effectMode").value))' in html,
        "立体表現モードをshaderへ渡していません",
    )
    require(
        'gl.uniform1f(U.u_effectStrength,parseFloat($("#effectStrength").value))' in html,
        "効果強度をshaderへ渡していません",
    )

    require('id="guide"' in html, "編集対象を示すガイドcanvasがありません")
    require("function drawGuides()" in html, "中心・範囲・光源・認識領域の動的ガイドがありません")
    require('id="showGuides"' in html, "編集ガイドの表示切替がありません")
    require('!$("#showGuides").checked' in html, "編集ガイドが初期状態で画像へ重なります")
    require("const size=384;" in html, "認識ガイドの輪郭解像度が低すぎます")
    require("function updateRecognitionGuide(source" in html, "認識マスクから編集ガイドを作成していません")
    require("function guideDragTargetAt(event)" in html, "画像上の編集ハンドル判定がありません")
    guide_hit_test = extract_js_function(html, "guideDragTargetAt")
    require(
        "const rigEditing=rigOverlayEditingActive();" in guide_hit_test,
        "設定画面を閉じた状態のLive2Dリグ編集可否を判定していません",
    )
    require(
        "(!panelVisible&&!rigEditing)" in guide_hit_test,
        "解析デバッグONでも設定画面を閉じるとリグを直接編集できません",
    )
    require("function updateGuideDrag(event)" in html, "画像上のガイドドラッグ編集がありません")
    require('stage.addEventListener("pointerdown",beginGuideDrag,true)' in html, "ガイドの直接ドラッグ開始処理がありません")
    for element_id, label in [
        ("contourCrop", "人物／物体輪郭トリミング"),
        ("cropFeather", "トリミング輪郭ぼかし"),
        ("undoEdit", "アンドゥ"),
        ("redoEdit", "リドゥ"),
        ("resetDefaults", "初期値へ戻す"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    for removed in ['id="cropLeft"', 'id="cropRight"', 'id="cropTop"', 'id="cropBottom"', "uniform vec4 u_cropRect;"]:
        require(removed not in html, f"矩形トリミングが残っています: {removed}")
    require("uniform float u_contourCrop;" in html, "輪郭トリミングのshader uniformがありません")
    require("uniform float u_cropFeather;" in html, "トリミング輪郭ぼかしのshader uniformがありません")
    require("float contourCropMaskAt(vec2 uv)" in html, "人物／物体輪郭トリミングのshader処理がありません")
    require("subjectMaskAt(" in html[html.index("float contourCropMaskAt") :], "入力マスク／透過立ち絵輪郭をトリミングへ利用していません")
    require("c.rgb*=contourCropMaskAt(foregroundUV);" in html, "最終描画を人物／物体輪郭で切り抜いていません")
    require("function syncContourCropAvailability()" in html, "マスク有無に応じた輪郭トリミング制御がありません")
    require(
        "function filterSubjectComponents(categories,width,height)" in html,
        "人物自動分離の微小な孤立誤検知を除去する処理がありません",
    )
    require(
        "function isPersonCategory(category)" in html,
        "人物自動分離で非人物カテゴリを除外する判定がありません",
    )
    require(
        "const filteredSubject=filterSubjectComponents(categories,width,height);" in html,
        "連結領域フィルタが人物マスク生成に適用されていません",
    )
    require("function fillEnclosedSubjectHoles(" in html, "人物輪郭内部の分類抜けを補修できません")
    require("function includeAttachedOtherRegions(" in html, "人物へ接する小物カテゴリを救済できません")
    require("const attachedSubject=includeAttachedOtherRegions(filteredSubject,categories,width,height);" in html, "人物へ接する小物カテゴリの救済が適用されていません")
    require("const filledSubject=fillEnclosedSubjectHoles(attachedSubject,width,height);" in html, "人物マスクへ内部穴補修が適用されていません")
    require("const core=new Uint8Array(total);" in html, "細い誤接続を分離するマスク収縮がありません")
    require(
        "labels[nextY*width+nextX]===largestLabel" in html,
        "主被写体以外の孤立領域が人物マスクへ残ります",
    )
    require("function captureEditState()" in html, "編集状態の取得処理がありません")
    require("function applyEditState(state)" in html, "編集状態の復元処理がありません")
    require("function pushEditHistory()" in html, "アンドゥ／リドゥ履歴処理がありません")
    for removed in ['id="sample1"', 'id="sample2"', '$("#sample1")', '$("#sample2")']:
        require(removed not in html, f"削除対象のサンプルUI／処理が残っています: {removed}")

    require("@mediapipe/tasks-vision@0.10.22" not in html, "存在しないMediaPipe 0.10.22参照が残っています")
    require(
        "@mediapipe/tasks-vision@1.0.1/vision_bundle.mjs" in html,
        "検証済みMediaPipe moduleの固定URLがありません",
    )
    require("@mediapipe/tasks-vision@1.0.1/wasm" in html, "MediaPipe WASMの固定URLがありません")
    require("window.isSecureContext" in html, "Secure Context検査がありません")
    require("navigator.mediaDevices.getUserMedia" in html, "getUserMedia呼び出しがありません")
    for element_id, label in [
        ("cameraDevice", "カメラ選択"),
        ("cameraFacing", "前面／背面カメラ選択"),
        ("cameraBackground", "カメラ背景切替"),
        ("viewInputMode", "視点入力モード"),
        ("startTilt", "端末傾き開始"),
        ("calibrateTilt", "端末傾き中央合わせ"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    require("navigator.mediaDevices.enumerateDevices" in html, "PCを含むカメラ一覧取得がありません")
    require("function cameraConstraints(" in html, "指定カメラ／前面／背面の制約生成がありません")
    require("deviceId:{exact:selectedDevice}" in html, "選択したカメラをgetUserMediaへ指定していません")
    require('facingMode:facingExact?{exact:facing}:{ideal:facing}' in html, "前面／背面カメラ指定がありません")
    # Macの連係カメラ（USB接続iPhone）は背面カメラしか提供しない。フロント指定時に黙って背面映像を出さず理由を表示する。
    require("function cameraFacingNotice(" in html and "連係カメラはiPhoneの背面カメラだけを提供" in html, "連係カメラでフロント指定した場合の説明がありません")
    require("cameraConstraints({facingExact:true})" in html, "方向指定時に厳密なfacingModeを先に試していません")
    require("async function cameraDeviceForFacing(" in html, "ラベルから方向に合うカメラを選ぶ処理がありません")
    require("cameraMirrorActive(activeFacing)" in html, "実際のカメラ向きから鏡像表示を決めていません")
    require("function handleDeviceOrientation(" in html, "端末傾きの視点入力処理がありません")
    require("DeviceOrientationEvent.requestPermission" in html, "iOSの端末傾き権限要求がありません")
    require("uniform sampler2D u_cameraBackgroundTex;" in html, "カメラ背景用テクスチャがありません")
    require("function updateCameraBackgroundTexture(" in html, "カメラ映像を背景テクスチャへ更新できません")
    require('delegate:"GPU"' in html, "GPU初期化がありません")
    require("retrying with CPU" in html, "GPU失敗時のCPUフォールバックがありません")

    start_match = re.search(
        r"async function startFace\(\)\{(?P<body>.*?)\n\}\n\$\(\"#camera\"\)",
        html,
        re.DOTALL,
    )
    require(start_match is not None, "startFace関数を取得できません")
    start_body = start_match.group("body")
    require(
        start_body.index("await startCamera(session)") < start_body.index("await createFaceLandmarker()"),
        "カメラ要求は顔検出モジュール初期化より先に実行してください",
    )
    require("カメラは起動しましたが、顔検出の準備に失敗しました" in start_body, "失敗境界の表示がありません")
    require("顔追跡を再試行" in start_body, "顔追跡だけを再試行する導線がありません")

    for icon_id in ("cameraToggle", "rigDebugToggle", "moveCharacter", "demoNext", "panelToggle"):
        m = re.search(r'<button id="%s"[^>]*>(.*?)</button>' % icon_id, html, re.S)
        require(bool(m) and "<svg" in m.group(1), f"右上ボタンがアイコン化されていません: {icon_id}")
        require("aria-label=" in m.group(0), f"右上アイコンボタンにaria-labelがありません: {icon_id}")
    require('$("#cameraToggle").addEventListener("click"' in html and "syncCameraToggle()" in html, "カメラON/OFFアイコンの処理がありません")
    require('$("#rigDebugToggle").addEventListener("click"' in html and "syncRigDebugToggle()" in html, "解析レイヤON/OFFアイコンの処理がありません")
    require('panelToggle.textContent' not in html and '$("#moveCharacter").textContent' not in html, "アイコンボタンのtextContent上書きが残っています")
    require("grid-template-columns:76px minmax(0,1fr) auto" in html and "white-space:nowrap" in html.split(".row output{")[1].split("}")[0], "スライダー値の出力欄が折り返されます")
    require("function rigStateMatches(" in html and "++rigSessionId" in html, "個別読込・自動分離後のリグ履歴復元が画像世代で区別されていません")
    require('const available=Boolean(part&&$("#rigDebug")' not in html and 'const available=Boolean(point&&$("#rigDebug")' not in html, "部位・ボーン編集が解析表示トグルに依存しています")
    require('id="panelToggle"' in html, "設定パネルの切替ボタンがありません")
    require('aria-controls="mainMenu"' in html, "メニュー切替のaria-controlsがありません")
    require('aria-expanded="false"' in html, "設定パネル切替の初期aria-expandedが不正です")
    require('id="panel" class="is-hidden" aria-hidden="true"' in html, "設定パネルが初期非表示ではありません")
    require('panel.classList.toggle("is-hidden",!visible)' in html, "設定パネルの表示切替処理がありません")
    require('panel.setAttribute("aria-hidden",String(!visible))' in html, "設定パネルのaria-hidden更新がありません")
    require('panelToggle.setAttribute("aria-expanded",String(visible))' in html, "切替ボタンのaria-expanded更新がありません")
    require("p3d.settingsPanelVisible.v1" in html, "設定パネルの表示状態保存がありません")
    require("prefers-reduced-motion:reduce" in html, "視差低減設定への対応がありません")

    # 2層合成の不自然表示（2026-10-22報告）: 頭の残像、足横の灰色帯、背景光源と無関係な影・色味。
    fragment_match = re.search(r"const fs=`(?P<body>.*?)`;", html, re.DOTALL)
    require(fragment_match is not None, "fragment shaderを取得できません")
    fragment = fragment_match.group("body")
    glsl_reserved = {
        "asm", "cast", "class", "union", "enum", "typedef", "template", "this", "packed", "goto", "switch", "default",
        "inline", "noinline", "volatile", "public", "static", "extern", "external", "interface", "flat", "long", "short",
        "double", "half", "fixed", "unsigned", "superp", "input", "output", "hvec2", "hvec3", "hvec4", "dvec2", "dvec3",
        "dvec4", "fvec2", "fvec3", "fvec4", "sampler1D", "sampler3D", "sampler1DShadow", "sampler2DShadow",
        "sampler2DRect", "sampler3DRect", "sampler2DRectShadow", "sizeof", "namespace", "using",
    }
    used_reserved = sorted(word for word in set(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", fragment)) if word in glsl_reserved)
    require(not used_reserved, f"GLSL ES予約語を識別子に使うとshaderがコンパイルできず画面が表示されません: {used_reserved}")
    require(
        "if(u_enableTrickPortal>0.5&&u_hasLayeredDemo<0.5){" in fragment,
        "2層素材へトリックポータルの額縁・外壁を重ねています（灰色の半透明帯・移動前人物の残像の原因）",
    )
    portal_block = fragment.split("if(u_enableTrickPortal>0.5&&u_hasLayeredDemo<0.5){", 1)[1].split("\n  }\n", 1)[0]
    require("sourceColorAt(base)" in portal_block, "単一画像のポータル外壁処理が失われています")
    require(
        "shiftedForeground" in fragment and "shiftedBackground" in fragment,
        "2層素材のホログラム色収差が合成済み画像を単一UVで読み、人物の二重像を作ります",
    )
    require(
        "*(1.0-u_debugLayerMode)*(1.0-u_hasLayeredDemo);" in fragment,
        "2層素材でシルエットを平行移動した旧接地影（足横の灰色の影）が残っています",
    )
    shadow_index = fragment.find("backgroundColor.rgb*=1.0-groundShadowAt(backgroundUV);")
    composite_index = fragment.find("c=mix(backgroundColor,foregroundColor,foregroundMask);")
    require(0 <= shadow_index < composite_index, "接地影は前景合成前に背景だけへ落としてください（人物まで暗くなります）")
    require("float groundShadowAt(vec2 sceneUV)" in fragment and "footLimit" in fragment, "背景光源方向の投影影と足ごとの接触影がありません")
    require("foregroundColor.rgb=harmonizeForeground(foregroundColor.rgb,foregroundUV);" in fragment, "前景を背景の光の色・明るさへなじませていません")
    require("vec2 mirroredBackgroundUV=" in fragment, "2層背景の画面外参照が端の縞（clamp伸び）になります")
    require(html.count("applySceneLook(") >= 4, "デモ・個別レイヤー・一枚絵2層化の各経路で背景光源を解析していません")
    require("applySceneLook(background,foreground,{sceneMatched:true});" in html, "同じ写真から分離した2層へ不要な色調整・追加影を掛けています")
    for element_id in ("sceneHarmonize", "sceneShadow", "sceneLookStatus", "moveCharacter"):
        require(f'id="{element_id}"' in html, f"背景なじませ／キャラ移動UIがありません: {element_id}")
    require("function applyCharacterDrag()" in html and 'canvas.addEventListener("wheel"' in html, "キャラを画面上でドラッグ／ピンチ／ホイール配置できません")
    # 主要テキストのフォントサイズ統一。説明文（.hint）以外の操作系は共通変数を使う。
    for selector in (".row{", ".check{", ".checks{", "button,.filelabel{", ".compactButtons button{", ".tripleButtons button{", ".settingsTabs button{", ".sectionTitle{"):
        rule = re.search(re.escape(selector) + r"[^}]*\}", html)
        require(rule is not None and "font-size:var(--fs-main)" in rule.group(0), f"主要テキストのフォントサイズが統一されていません: {selector}")
    require("select{" in html and "font-size:var(--fs-main)}" in re.search(r"\nselect\{[^}]*\}", html).group(0), "選択リストのフォントサイズが統一されていません")

    for required in [
        "CLAUDE.md",
        "AGENTS.md",
        "GEMINI.md",
        "PROJECT_RULES.md",
        "Docs/ARCHITECTURE.md",
        "CHANGELOG.md",
    ]:
        require((ROOT / required).is_file(), f"必須文書がありません: {required}")

    node = shutil.which("node")
    if node:
        inline_scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, re.DOTALL)
        require(bool(inline_scripts), "インラインJavaScriptがありません")
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as script:
            script.write("\n".join(inline_scripts))
            script.flush()
            subprocess.run([node, "--check", script.name], check=True)
        print("PASS: JavaScript syntax")
        mask_test = "\n".join(
            [
                extract_js_function(html, "fillEnclosedSubjectHoles"),
                extract_js_function(html, "includeAttachedOtherRegions"),
                "const width=9,height=9,mask=new Uint8Array(width*height);",
                "for(let y=2;y<=6;y++)for(let x=2;x<=6;x++)if(x===2||x===6||y===2||y===6)mask[y*width+x]=1;",
                "const filled=fillEnclosedSubjectHoles(mask,width,height);",
                'if(!filled[4*width+4])throw new Error("人物内部の分類抜けを補修できません");',
                'if(filled[0])throw new Error("外周背景まで人物として補修しています");',
                "const categories=new Uint8Array(width*height);categories[4*width+2]=5;categories[4*width+1]=5;",
                "const attached=includeAttachedOtherRegions(mask,categories,width,height);",
                'if(!attached[4*width+1])throw new Error("人物へ接する小物カテゴリを救済できません");',
            ]
        )
        subprocess.run([node, "-e", mask_test], check=True)
        print("PASS: enclosed person-mask hole repair")

        owl3d_math_test = "\n".join(
            [
                extract_js_function(html, "normalizeRelativeDepth"),
                extract_js_function(html, "facePointAverage"),
                extract_js_function(html, "robustFaceMeasurement"),
                "const normalized=normalizeRelativeDepth(new Float32Array([0,1,2,3,1000]));",
                'if(normalized[0]!==0||normalized[3]!==255||normalized[4]!==255)throw new Error("Depth percentile normalization failed");',
                "const lm=Array.from({length:468},()=>({x:.5,y:.5}));",
                "for(const i of [33,133,159,145])lm[i]={x:.4,y:.45};",
                "for(const i of [263,362,386,374])lm[i]={x:.6,y:.45};",
                "lm[1]={x:.5,y:.5};lm[234]={x:.35,y:.52};lm[454]={x:.65,y:.52};",
                "const face=robustFaceMeasurement(lm);",
                'if(!face||Math.abs(face.x-.5)>.001||face.scale<.19)throw new Error("Robust face measurement failed");',
            ]
        )
        subprocess.run([node, "-e", owl3d_math_test], check=True)
        print("PASS: OWL3D depth normalization and multi-landmark face measurement")

        rig_fixture = {
            "format": "P3D-PseudoLive2D-Rig",
            "version": 1,
            "parts": [
                {
                    "id": "body",
                    "role": "body",
                    "tag": "01",
                    "label": "読込胴体",
                    "color": "#69f0ae",
                    "region": [0.5, 0.55, 0.22, 0.32],
                    "motionEnabled": True,
                    "preset": "body",
                    "strength": 1,
                    "gravity": -0.00006,
                    "stiffness": 32,
                    "damping": 9.8,
                    "parentId": None,
                    "inheritMotion": False,
                    "inheritAmount": 0,
                },
                {
                    "id": "custom-chest",
                    "role": "custom",
                    "tag": "05",
                    "label": "読込胸部",
                    "color": "#b79cff",
                    "region": [0.5, 0.43, 0.13, 0.1],
                    "motionEnabled": True,
                    "preset": "chest",
                    "strength": 1.1,
                    "gravity": -0.00032,
                    "stiffness": 15,
                    "damping": 6.2,
                    "parentId": "body",
                    "inheritMotion": True,
                    "inheritAmount": 0.72,
                },
            ],
            "bonePoints": [
                {
                    "id": "import-root",
                    "tag": "B01",
                    "label": "読込起点",
                    "type": "root",
                    "x": 0.5,
                    "y": 0.82,
                    "parentId": None,
                    "partId": "body",
                    "followAmount": 0,
                },
                {
                    "id": "import-chest",
                    "tag": "B02",
                    "label": "読込胸部点",
                    "type": "end",
                    "x": 0.5,
                    "y": 0.43,
                    "parentId": "import-root",
                    "partId": "custom-chest",
                    "followAmount": 1,
                },
            ],
        }
        rig_test = "\n".join(
            [
                "const MAX_RIG_PARTS=24,MAX_BONE_POINTS=24,RIG_PROJECT_VERSION=1;",
                'const RIG_PARTS={body:{},head:{},material:{},prop:{}};',
                'const EXTRA_PART_COLORS=["#b79cff","#ff9b72","#84f7d1","#ffca72"];',
                'const BONE_TYPE_LABELS={root:"起点",joint:"関節",branch:"分岐",end:"終点"};',
                "const MOTION_PRESETS={body:{strength:1,gravity:-.00006,stiffness:32,damping:9.8},soft:{strength:1,gravity:-.00045,stiffness:18,damping:6.5},chest:{strength:1.1,gravity:-.00032,stiffness:15,damping:6.2}};",
                re.search(r"^const RIG_SHAPES=.*$", html, re.M).group(0),
                re.search(r"^const FEATURE_SHAPE_KIND=.*$", html, re.M).group(0),
                re.search(r"^const DEFAULT_FEATURE_SHAPES=.*$", html, re.M).group(0),
                extract_js_function(html, "normalizeRigShape"),
                extract_js_function(html, "parentChainHasCycle"),
                extract_js_function(html, "validateRigDefinition"),
                extract_js_function(html, "boundedNumber"),
                extract_js_function(html, "normalizeRigProject"),
                f"const fixture={json.dumps(rig_fixture, ensure_ascii=False)};",
                "const normalized=normalizeRigProject(fixture);",
                'if(normalized.parts.length!==2||normalized.bones.length!==2||normalized.parts[1].parentId!=="body"||normalized.bones[1].parentId!=="import-root")throw new Error("有効なリグJSONを正規化できません");',
                "const cyclic=JSON.parse(JSON.stringify(fixture));",
                'cyclic.bonePoints.push({id:"safety-root",tag:"B03",label:"独立起点",type:"root",x:.2,y:.8,parentId:null,partId:"body",followAmount:0});',
                'cyclic.bonePoints[0].parentId="import-chest";',
                "let rejected=false;try{normalizeRigProject(cyclic)}catch(error){rejected=/循環/.test(error.message)}",
                'if(!rejected)throw new Error("循環するボーンJSONを拒否できません");',
            ]
        )
        subprocess.run([node, "-e", rig_test], check=True)
        print("PASS: rig JSON normalization and cycle rejection")
        human_rig_test = "\n".join(
            [
                'const RIG_PARTS={body:{tag:"01",label:"胴体",color:"#69f0ae"},head:{tag:"02",label:"頭部・顔",color:"#ffdf6e"},material:{tag:"03",label:"髪・耳・布",color:"#69d9ff"},prop:{tag:"04",label:"付属部位",color:"#ff86c8"}};',
                'const EXTRA_PART_COLORS=["#b79cff","#ff9b72","#84f7d1","#ffca72"];',
                "const MOTION_PRESETS={body:{strength:1,gravity:-.00006,stiffness:32,damping:9.8},soft:{strength:1,gravity:-.00045,stiffness:18,damping:6.5},face:{strength:.55,gravity:0,stiffness:34,damping:10.5},eyes:{strength:.28,gravity:0,stiffness:42,damping:12.5},mouth:{strength:.34,gravity:0,stiffness:38,damping:11.2},cloth:{strength:1,gravity:-.0004,stiffness:12,damping:5},hair:{strength:1,gravity:-.001,stiffness:13,damping:5.5},hand:{strength:.62,gravity:-.00018,stiffness:30,damping:10.2},chest:{strength:1.15,gravity:-.00032,stiffness:15,damping:6.2},propRigid:{strength:.72,gravity:-.00018,stiffness:35,damping:11.5}};",
                "const rigSprings={};",
                extract_js_function(html, "newRigSpring"),
                re.search(r"^const RIG_SHAPES=.*$", html, re.M).group(0),
                re.search(r"^const FEATURE_SHAPE_KIND=.*$", html, re.M).group(0),
                re.search(r"^const DEFAULT_FEATURE_SHAPES=.*$", html, re.M).group(0),
                extract_js_function(html, "normalizeRigShape"),
                extract_js_function(html, "poseMidpoint"),
                extract_js_function(html, "poseDistance"),
                extract_js_function(html, "humanPoseBones"),
                extract_js_function(html, "orientedRigRegion"),
                re.search(r"^const HUMAN_PARTS_PARAMS=.*$", html, re.M).group(0),
                extract_js_function(html, "humanTorsoShapes"),
                extract_js_function(html, "buildHumanRigParts"),
                extract_js_function(html, "buildRigPartsFromProfile"),
                extract_js_function(html, "buildHumanBoneRig"),
                re.search(r"^const BONE_PART_LINKS=\{.*?^\};", html, re.M | re.S).group(0),
                extract_js_function(html, "boneSyncAvailable"),
                extract_js_function(html, "boneAxisAngle"),
                extract_js_function(html, "boneSyncedRegion"),
                extract_js_function(html, "syncPartToBones"),
                extract_js_function(html, "applyInitialBoneSync"),
                extract_js_function(html, "buildBoneRigFromParts"),
                'const human={rigType:"human",kind:"upright",head:[.5,.17,.14,.14],body:[.5,.48,.18,.28],material:[.5,.35,.3,.3],prop:[.7,.45,.12,.15],groundY:.9,motionRange:[.018,.012]};',
                "const humanParts=buildRigPartsFromProfile(human);",
                'const expected=["頭","二の腕 左","二の腕 右","前腕 左","前腕 右","手 左","手 右","上半身","太もも 左","太もも 右","膝下 左","膝下 右","髪","腰","目 左","目 右","眉 左","眉 右","口","首","服（なびき）"];',
                'if(JSON.stringify(humanParts.map(part=>part.label))!==JSON.stringify(expected))throw new Error("人物部位の分類・順序が不正です");',
                'if(humanParts.some(part=>part.label.startsWith("胸")))throw new Error("胸部許可のない人物へ胸部モーションを追加しています");',
                'const femaleParts=buildRigPartsFromProfile({...human,chestMotion:true});',
                'if(femaleParts.length!==23||femaleParts.find(part=>part.label==="胸 左")?.preset!=="chest"||femaleParts.find(part=>part.label==="胸 右")?.preset!=="chest")throw new Error("明示した女性デモへ左右の胸部モーションを個別に追加できません");',
                'if(femaleParts.find(part=>part.label==="腰")?.shape!=="rect"||femaleParts.find(part=>part.label==="髪")?.shape!=="ellipse")throw new Error("部位ごとの形状（腰=矩形）が設定されていません");',
                'if(humanParts.find(part=>part.label==="髪")?.preset!=="hair"||humanParts.find(part=>part.label==="手 左")?.preset!=="hand")throw new Error("人体の髪・手へ専用アルゴリズムが設定されていません");',
                'if(humanParts.find(part=>part.label==="手 左").parentId!=="forearm-left"||humanParts.find(part=>part.label==="前腕 左").parentId!=="arm-left"||humanParts.find(part=>part.label==="膝下 右").parentId!=="leg-right"||humanParts.find(part=>part.label==="太もも 右").parentId!=="upper-body")throw new Error("人物部位の親子関係が不正です");',
                "const humanBones=buildBoneRigFromParts(humanParts,human);",
                'for(const label of ["骨盤","腰","背骨","首","頭頂","肩 左","肘 左","手首 左","肩 右","肘 右","手首 右","股関節 左","膝 左","足首 左","股関節 右","膝 右","足首 右"])if(!humanBones.some(point=>point.label===label))throw new Error(`人体ボーンがありません: ${label}`);',
                'if(humanBones.length!==17)throw new Error("人物ボーンは腰を含む17ポイントである必要があります");',
                # 自動認識の直後、腕・脚・手・腰は対応するボーン上へ載り、同期ONになる（頭・目は同期しない）。
                'const bone=id=>humanBones.find(point=>point.id===id),part=id=>humanParts.find(item=>item.id===id);',
                'for(const [id,a,b] of [["arm-left","bone-shoulder-left","bone-elbow-left"],["forearm-right","bone-elbow-right","bone-wrist-right"],["leg-left","bone-hip-left","bone-knee-left"],["shin-right","bone-knee-right","bone-ankle-right"]]){const item=part(id),A=bone(a),B=bone(b);if(!item.boneSync)throw new Error("同期の既定がONではありません: "+id);if(Math.hypot(item.region[0]-(A.x+B.x)/2,item.region[1]-(A.y+B.y)/2)>.002)throw new Error("部位がボーン区間の中央にありません: "+id);const ax=-Math.sin(item.angle),ay=Math.cos(item.angle),dx=B.x-A.x,dy=B.y-A.y,n=Math.hypot(dx,dy);if(Math.abs(ax*dx/n+ay*dy/n)<.999)throw new Error("部位の長軸がボーンと平行でありません: "+id);if(item.region[3]<n/2)throw new Error("部位がボーン区間より短いです: "+id)}',
                'if(part("head").boneSync||part("eye-left").boneSync)throw new Error("頭・目はボーン同期の対象外です");',
                'if(Math.hypot(part("waist").region[0]-bone("bone-waist").x,part("waist").region[1]-bone("bone-waist").y)>.002)throw new Error("腰の部位が腰ボーン上にありません");',
                'bone("bone-elbow-left").x+=.05;bone("bone-elbow-left").y+=.04;part("arm-left").boneSync=true;syncPartToBones(part("arm-left"),humanBones);if(Math.hypot(part("arm-left").region[0]-(bone("bone-shoulder-left").x+bone("bone-elbow-left").x)/2,part("arm-left").region[1]-(bone("bone-shoulder-left").y+bone("bone-elbow-left").y)/2)>.002)throw new Error("ボーン移動後に同期した部位が追従しません");',
                'if(humanBones.length>24)throw new Error("人体ボーンが上限を超えています");',
                'const generic={kind:"wide",head:[.5,.2,.2,.2],body:[.5,.55,.3,.3],material:[.5,.4,.4,.3],prop:[.7,.5,.15,.15],groundY:.9,motionRange:[.02,.01]};',
                'if(buildRigPartsFromProfile(generic).length!==4||buildRigPartsFromProfile(generic).find(part=>part.role==="prop")?.preset!=="propRigid"||buildBoneRigFromParts(buildRigPartsFromProfile(generic),generic).length!==5)throw new Error("人物以外の小物剛体リグが不正です");',
            ]
        )
        subprocess.run([node, "-e", human_rig_test], check=True)
        print("PASS: human 10/12-part rig (waist, left/right chest) and articulated bone hierarchy")
        # 顔の傾き・半身像の体幹ボーン: 目の並びが傾いた顔の部位角度、腰が写らない画像での骨盤・背骨位置。
        face_bone_test = "\n".join(
            [
                extract_js_function(html, "faceFeaturesFromLandmarks"),
                extract_js_function(html, "poseMidpoint"),
                extract_js_function(html, "poseDistance"),
                extract_js_function(html, "humanPoseBones"),
                # 右上がり（画像左の目が低く右の目が高い）に約-22度傾いた顔を合成する。
                "const lm=[];const rot=-22*Math.PI/180,c=Math.cos(rot),s=Math.sin(rot);",
                "const put=(i,x,y)=>{lm[i]={x:.5+x*c-y*s,y:.5+x*s+y*c,z:0}};",
                "for(let i=0;i<478;i++)put(i,0,0);",
                "put(33,-.15,-.05);put(133,-.07,-.05);put(159,-.11,-.065);put(145,-.11,-.035);put(263,.15,-.05);put(362,.07,-.05);put(386,.11,-.065);put(374,.11,-.035);",
                "put(70,-.17,-.1);put(107,-.07,-.1);put(105,-.12,-.12);put(300,.17,-.1);put(336,.07,-.1);put(334,.12,-.12);",
                "put(61,-.07,.12);put(291,.07,.12);put(13,0,.115);put(14,0,.14);put(10,0,-.25);put(152,0,.3);put(234,-.2,0);put(454,.2,0);",
                "const f=faceFeaturesFromLandmarks(lm,1);",
                'if(Math.abs(f.roll-rot)>.02)throw new Error("顔の傾き（目の並び）を部位角度へ反映できません: "+f.roll);',
                'for(const key of ["eyeL","eyeR","browL","browR","mouth"])if(Math.abs(f.angles[key]-rot)>.03)throw new Error("目・眉・口の個別角度が顔の傾きと一致しません: "+key+" "+f.angles[key]);',
                'if(!f.face||f.face[2]<.18||f.face[3]<.25)throw new Error("顔の輪郭（頭範囲）を顔ランドマークから求められません: "+f.face);',
                # 半身像: 腰の視認度が低い／画面外。骨盤は肩幅から体幹下端へ置く。
                "const half={poseLandmarks:{nose:[.5,.2,1],shoulderLeft:[.62,.42,1],shoulderRight:[.38,.42,1],elbowLeft:[.7,.6,1],elbowRight:[.3,.6,1],wristLeft:[.7,.8,1],wristRight:[.3,.8,1],hipLeft:[.58,1.4,.1],hipRight:[.42,1.4,.1],kneeLeft:[.58,1.8,0],kneeRight:[.42,1.8,0],ankleLeft:[.58,2.2,0],ankleRight:[.42,2.2,0]}};",
                "const hb=humanPoseBones(half);",
                'if(!(hb.pelvis[1]<.9&&hb.pelvis[1]>.6))throw new Error("腰が写らない半身像の骨盤が画面外へ外挿されています: "+hb.pelvis);',
                'if(!(hb.neck[1]<hb.spine[1]&&hb.spine[1]<hb.waist[1]&&hb.waist[1]<hb.pelvis[1]))throw new Error("首・背骨・腰・骨盤が上から順に並んでいません");',
                'if(Math.abs(hb.spine[1]-hb.neck[1])>(hb.pelvis[1]-hb.neck[1])*.45)throw new Error("背骨が腹の高さ（胴の中央以下）にあります");',
            ]
        )
        subprocess.run([node, "-e", face_bone_test], check=True)
        print("PASS: face roll applied to eye/brow/mouth angles, half-body pelvis/spine placement")
        # 姿勢AIが見えない関節を人体比率へ置き換える（半身像で膝・足首が外挿されて部位が大きくずれる不具合）。
        pose_reg_test = "\n".join(
            [
                re.search(r"^const POSE_LIMB_RATIO=.*$", html, re.M).group(0),
                extract_js_function(html, "regularizePoseLandmarks"),
                "const m={nose:[.5,.2,1],shoulderLeft:[.62,.42,1],shoulderRight:[.38,.42,1],elbowLeft:[.7,.62,1],elbowRight:[.3,.62,1],wristLeft:[.99,.99,.1],wristRight:[.01,.99,.1],hipLeft:[.58,.99,.1],hipRight:[.42,.99,.1],kneeLeft:[.99,.99,0],kneeRight:[.01,.99,0],ankleLeft:[.99,.99,0],ankleRight:[.01,.99,0]};",
                "const n=regularizePoseLandmarks(m,1);",
                'if(n<6)throw new Error("見えていない関節が人体比率へ補正されていません: "+n);',
                'const span=Math.hypot(.24,0),len=(a,b)=>Math.hypot(m[a][0]-m[b][0],m[a][1]-m[b][1]);',
                'if(Math.abs(len("shoulderLeft","elbowLeft")-.2)>.1||Math.abs(len("elbowLeft","wristLeft")-.2)>.1)throw new Error("腕の長さが人体比率から外れています");',
                'for(const key of Object.keys(m))if(m[key][0]<.01||m[key][0]>.99||m[key][1]<.01||m[key][1]>.99)throw new Error("関節が画面外です: "+key);',
                'if(!(m.wristLeft[1]>=m.elbowLeft[1]))throw new Error("手首が肘より上にあります");',
                # 校正済み（skip）の関節は置き換えない。見えていて長さが妥当な肘は保持する。
                "const k={nose:[.5,.2,1],shoulderLeft:[.62,.42,1],shoulderRight:[.38,.42,1],elbowLeft:[.66,.55,1],elbowRight:[.34,.55,1],wristLeft:[.7,.66,1],wristRight:[.3,.66,1],hipLeft:[.58,.75,1],hipRight:[.42,.75,1],kneeLeft:[.58,.9,.9],kneeRight:[.42,.9,.9],ankleLeft:[.58,.98,.9],ankleRight:[.42,.98,.9]};",
                "const before=JSON.stringify(k);regularizePoseLandmarks(k,1,new Set(['ankleLeft','ankleRight']));",
                'if(JSON.stringify(k.elbowLeft)!==JSON.stringify([.66,.55,1])||JSON.stringify(k.ankleLeft)!==JSON.stringify([.58,.98,.9]))throw new Error("妥当・校正済みの関節を置き換えています");',
            ]
        )
        subprocess.run([node, "-e", pose_reg_test], check=True)
        print("PASS: unseen/implausible pose joints regularized to human proportions")
        # 目・眉・口の専用形状: 輪郭点のノルムが1、中心は内側、シェーダの featureNorm が同じ式を持つ。
        shape_test = "\n".join(
            [
                re.search(r"^const RIG_SHAPES=.*$", html, re.M).group(0),
                extract_js_function(html, "partShapeNorm"),
                extract_js_function(html, "partOutlineLocal"),
                'for(const shape of ["ellipse","rect","almond","brow","lips"]){if(shape!=="rect")for(let i=0;i<48;i++){const [x,y]=partOutlineLocal(shape,i/48*Math.PI*2);const n=partShapeNorm(shape,x,y);if(Math.abs(n-1)>.03)throw new Error(`${shape}の輪郭がノルム1になりません: ${i} ${n}`)}if(partShapeNorm(shape,0,0)>.2)throw new Error(shape+"の中心が範囲外です")}',
                'if(!(partShapeNorm("almond",.8,.5)>1&&partShapeNorm("ellipse",.8,.5)<1.0001))throw new Error("アーモンドの端が楕円より細くなっていません");',
            ]
        )
        subprocess.run([node, "-e", shape_test], check=True)
        require("float featureNorm(vec2 p,float kind)" in html and "featureNorm(eyePL,u_featureShape.x)" in html and "featureNorm(browPL,u_featureShape2.x)" in html and "featureNorm(mouthP,u_featureShape.z)" in html, "目・眉・口のシェーダが専用形状を使っていません")
        print("PASS: eye/brow/mouth shapes (almond, arched brow, lips) consistent across outline, hit test and shader")
        # マスク: 投げ縄（多角形の塗り・選択範囲の演算）、ペン／消しゴムのブラシ形状、魔法の棒、拡張／縮小、シェーダ連携。
        mask_test = "\n".join(
            [
                "const maskState={gw:20,gh:20,brushShape:'round',brushSize:6,sourcePixels:null};",
                extract_js_function(html, "maskFillPolygon"),
                extract_js_function(html, "maskCombine"),
                extract_js_function(html, "maskBrushRadii"),
                extract_js_function(html, "maskStamp"),
                extract_js_function(html, "maskWandRegion"),
                extract_js_function(html, "maskMorph"),
                "const sum=a=>a.reduce((x,y)=>x+y,0);",
                "const square=maskFillPolygon([[5,5],[15,5],[15,15],[5,15]]);",
                'if(sum(square)!==100)throw new Error("投げ縄の多角形塗りつぶしが不正です: "+sum(square));',
                "const data=new Uint8Array(400);maskCombine(data,square,'add');",
                "const inner=maskFillPolygon([[8,8],[12,8],[12,12],[8,12]]);",
                "const cut=data.slice();maskCombine(cut,inner,'sub');",
                'if(sum(cut)!==84)throw new Error("選択範囲の削除（減算）が不正です");',
                "const both=data.slice();maskCombine(both,inner,'intersect');",
                'if(sum(both)!==16)throw new Error("選択範囲の交差が不正です");',
                "const fresh=data.slice();maskCombine(fresh,inner,'new');",
                'if(sum(fresh)!==16)throw new Error("選択範囲の新規（置換）が不正です");',
                "for(const shape of ['round','square','diamond','wide','tall']){const d=new Uint8Array(400);maskStamp(d,10,10,shape,8,1);if(sum(d)<8)throw new Error(shape+'のブラシが塗れません');maskStamp(d,10,10,shape,20,0);if(sum(d)!==0)throw new Error(shape+'の消しゴムが消せません')}",
                "const sq=new Uint8Array(400),dm=new Uint8Array(400);maskStamp(sq,10,10,'square',8,1);maskStamp(dm,10,10,'diamond',8,1);",
                'if(!(sum(sq)>sum(dm)))throw new Error("ブラシ形状（四角>ひし形）の面積が不正です");',
                "const grown=maskMorph(square,true);if(sum(grown)<=sum(square)||sum(maskMorph(grown,false))!==sum(square))throw new Error('拡張／縮小が不正です');",
                "const px=new Uint8ClampedArray(400*4);for(let i=0;i<400;i++){const x=i%20;const v=x<10?200:20;px.set([v,v,v,255],i*4)}maskState.sourcePixels=px;",
                "const wand=maskWandRegion(2,5,20);if(sum(wand)!==200)throw new Error('魔法の棒が同色領域だけを選択できません: '+sum(wand));",
            ]
        )
        subprocess.run([node, "-e", mask_test], check=True)
        for needle, message in [
            ("vec4 applyMaskLayer(", "マスクの剛体追従（シェーダ）がありません"),
            ("riggedForegroundUV(anchor)", "マスクが親位置のリグ変位を使っていません"),
            ("foregroundTexel(foregroundUV)", "本体の変形がマスク補完画像を使っていません"),
            ("function maskBuildFill(", "背面補完画像の生成がありません"),
            ("function maskAutoAccessories(", "アクセサリの自動範囲選択がありません"),
            ("data-mask-tool=\"lasso\"", "マスクの投げ縄ツールがありません"),
            ("data-mask-tool=\"pen\"", "マスクのペンツールがありません"),
            ("data-mask-tool=\"eraser\"", "マスクの消しゴムがありません"),
        ]:
            require(needle in html, message)
        print("PASS: mask foundation (lasso/pen/eraser/wand, rigid follow, background fill, auto accessories)")
        require('const FE_PART_IDS=["eye-left","eye-right","brow-left","brow-right","mouth"]' in html and 'data-fe-part="brow-left"' in html and "function feNearestInside(" in html, "顔パーツ編集で眉を個別に選択・編集できません")
        require("float lidL=-0.30*closeL" in html and "(qL>0.0?4.5:0.9)" in html and "(0.12*mouthP.y+" in html, "瞬き（上まぶた主体）・口（上唇ほぼ固定）の人体構造に沿った処理がありません")
        print("PASS: brow selectable in face editor, anatomical blink (upper lid leads) and jaw opening")
        scene_look_test = "\n".join(
            [
                "const NEUTRAL_SCENE_LOOK={gain:[1,1,1],lightColor:[1,1,1],lightDir:[-0.4,0.6],directional:0,backlit:0,harmonize:0,shadow:0,foot:[0.5,0.05,0.1,0.8],shadowDir:[0.3,0.12],label:\"\"};",
                "const luminance=(r,g,b)=>0.2126*r+0.7152*g+0.0722*b;",
                # 合成画像を縮小せず、関数ごとの画素生成器で置き換える。
                "function sampleImagePixels(source,width){const height=Math.round(width*1.5),data=new Uint8ClampedArray(width*height*4);for(let y=0;y<height;y++)for(let x=0;x<width;x++){const c=source(x/width,y/height);data.set(c,(y*width+x)*4)}return {width,height,data}}",
                extract_js_function(html, "analyzeSceneLook"),
                # 夕景: 左上の地平線付近に小さな太陽、暖色の地面。人物は昼光の中間色で足元が下端付近。
                "const sunset=(x,y)=>Math.hypot(x-0.12,(y-0.18)*1.5)<0.05?[255,245,200,255]:y<0.35?[235,150,70,255]:y<0.55?[150,110,90,255]:[160,110,80,255];",
                "const person=(x,y)=>Math.abs(x-0.5)<0.12&&y>0.05&&y<0.96?[150,140,135,255]:[0,0,0,0];",
                "const look=analyzeSceneLook(sunset,person);",
                'if(!(look.backlit>0.3))throw new Error("画面内の夕日を逆光として検出できません: "+JSON.stringify(look));',
                'if(!(look.gain[0]>look.gain[2]*1.12))throw new Error("夕景で前景を暖色へ寄せていません: "+look.gain);',
                'if(!(look.shadowDir[0]>0.3))throw new Error("左の太陽に対して影を右（光源と反対）へ伸ばしていません: "+look.shadowDir);',
                'if(!(look.lightDir[0]<0))throw new Error("光源側（左）の輪郭光方向が不正です: "+look.lightDir);',
                'if(Math.abs(look.foot[0]-0.5)>0.02||look.foot[2]<0.02||look.foot[2]>0.06)throw new Error("足元位置の推定が不正です: "+look.foot);',
                "const stage=(x,y)=>y<0.05&&Math.abs(x-0.5)<0.1?[200,200,255,255]:[30,30,60,255];",
                "const dim=analyzeSceneLook(stage,person,{standee:true});",
                'if(dim.directional>0.15||dim.backlit!==0)throw new Error("暗い展示台を指向性の強い光と誤判定しています: "+JSON.stringify(dim));',
                "const matched=analyzeSceneLook(sunset,person,{sceneMatched:true});",
                'if(matched.harmonize!==0||matched.shadow!==0)throw new Error("同じ写真から分離した2層へ色調整・追加影を掛けています");',
            ]
        )
        subprocess.run([node, "-e", scene_look_test], check=True)
        print("PASS: background light estimate drives foreground grade and shadow direction")
    else:
        print("SKIP: nodeがないためJavaScript構文検査を省略")

    accuracy = subprocess.run(
        [sys.executable, str(ROOT / "scripts/ci/human_rig_accuracy.py")],
        check=True,
        capture_output=True,
        text=True,
    )
    accuracy_metrics = json.loads(accuracy.stdout)
    baseline_accuracy, final_accuracy = accuracy_metrics[0], accuracy_metrics[-1]
    require(final_accuracy["bone_error_percent"] <= 1.0, "人物ボーン平均誤差が1%を超えています")
    require(final_accuracy["bone_pck_5_percent"] >= 95.0, "人物ボーンPCK@5%が95%未満です")
    require(final_accuracy["part_center_error_percent"] <= 1.0, "人物部位中心誤差が1%を超えています")
    require(final_accuracy["part_iou_percent"] >= 95.0, "人物部位範囲IoUが95%未満です")
    require(final_accuracy["bone_error_percent"] < baseline_accuracy["bone_error_percent"] * .1, "人物ボーン誤差を90%以上削減できていません")
    print("PASS: fixed five-asset human rig accuracy benchmark")

    parts = subprocess.run([sys.executable, str(ROOT / "scripts/ci/human_parts_accuracy.py")], check=True, capture_output=True, text=True, cwd=ROOT / "scripts/ci")
    parts_metrics = json.loads(parts.stdout)
    parts_base, parts_final = parts_metrics[0], parts_metrics[-1]
    held_out = parts_final["splits"]["held_out"]["final"]
    require(parts_final["face"] >= 48.0 and parts_final["hair"] >= 60.0, "顔・髪の範囲IoUが基準未満です（10素材）")
    require(held_out["face"] >= 40.0 and held_out["waist"] >= 40.0, "未学習素材の顔・腰IoUが基準未満です")
    require(parts_final["hair_face_leak"] <= 10.0, "髪アニメーション範囲が顔へ10%超かかっています")
    require(parts_final["waist"] >= 45.0 and parts_final["chest"] >= 40.0, "腰・左右の胸のIoUが基準未満です")
    require(parts_final["top"] >= 45.0 and parts_final["bottom"] >= 50.0, "服（上衣・下衣）のIoUが基準未満です")
    require(parts_final["accessory_recall"] >= 40.0, "小物（足元を含む）の再現率が40%未満です")
    require(parts_final["hair_face_leak"] < parts_base["hair_face_leak"] * .2, "髪→顔の漏れを80%以上削減できていません")
    subprocess.run([sys.executable, str(ROOT / "scripts/ci/human_parts_js_parity.py")], check=True, cwd=ROOT / "scripts/ci")
    print("PASS: hair/face/waist/chest/garment/accessory part accuracy and JS-Python parity")

    require('id="rigLayerList"' in html and "function layerRowModel(" in html and "function setLayerParent(" in html, "レイヤー風の部位リスト（字下げ・親子ドラッグ）がありません")
    require("rotationFlip" in html and "guideResize" in html and "guideResize.fixed" in html, "対向点固定リサイズまたは画面外ハンドル反転がありません")
    require("u_hairWave" in html and "u_coreLayer" in html and "naturalMouthPulse" in html, "髪なびき・レイヤー前後・口の自動アニメがありません")
    print("PASS: layer-style part list, opposite-point resize, off-screen handle flip, auto hair/mouth")
    # 輪郭二重化・目の二重表示の回帰: 変位を元シルエットでマスクしない／瞬きは目の線へ向かう圧縮。
    rig_uv = extract_js_function(html, "riggedForegroundUV") if False else html[html.index("vec2 riggedForegroundUV("):html.index("float softSubjectMaskAt(")]
    require("return uv-displacement*enabled;" in rig_uv and "subjectMaskAt(uv)*enabled" not in rig_uv, "部位変位が元シルエットでマスクされ、動いた輪郭が二重になります")
    require("displacement.y-=(headPoint.y-u_faceBands.x)*eyeBand*u_live2dMotion.x" in rig_uv, "瞬きの符号が逆で、目が縦に伸びて二重にずれます")
    # デモ・取込の部位初期値: 実測シルエット解析、人物以外へ人体テンプレートを当てない、レイヤー前後関係。
    require("grid-template-rows:auto minmax(0,1fr) auto" in html, "設定パネルの行数が子要素数と合わず、タブ列が欠けます（タブ＋本文＋フッタ＝3行。グリップは絶対配置）")
    require("float eyeSides=" in rig_uv and "exp(-sq1(headPoint.x*3.2))" in rig_uv, "瞬き・口の変形が頭の幅全体に掛かり、顔が定期的に歪みます")
    require("float faceGuard=" in rig_uv and "min(1.0-headInfluence,faceGuard)" in rig_uv, "髪の動きが顔の中心（瞳・まつ毛）へ及び、目が二重にずれます")
    require("function analyzeSilhouetteParts(" in html and "analyzeSilhouetteParts(source)" in html, "シルエット実測による部位認識がありません")
    require('activeRigProfile.rigType="human";\n    activeRigProfile.rigSource="segmented-silhouette";' not in html, "取込画像へ姿勢検出前から人体リグを固定しています")
    require("visibleKeypoints<7" in html, "人物らしくない画像への人体リグ抑止がありません")
    order = 'const frontToBack=["eye-left","eye-right","brow-left","brow-right","mouth","hand-left","hand-right","forearm-left","forearm-right","arm-left","arm-right","hair","head","neck","chest-left","chest-right","waist","cloth","leg-left","leg-right","shin-left","shin-right","upper-body"];'
    require(order in html, "人物部位のレイヤー前後関係（手・腕＞髪＞頭＞胸＞腰＞脚＞胴）が崩れています")
    require("const faceUsable=" in html and "unseenParts.has(spec.id)" in html, "顔範囲の妥当性チェック／フレーム外部位の動きOFFがありません（近接ポートレートで頭が極小・存在しない脚が動く）")
    print("PASS: no double contour on part motion, blink compression sign, measured silhouette parts, layer order")
    print("PASS: image aspect ratio preservation across portrait and landscape screens")
    print("PASS: six effect modes including Depth Map layered and Trick Portal 3D")
    print("PASS: stackable effects, common contour cleanup, and near-depth hologram control")
    print("PASS: zero-parallax motion, head-distance zoom, contact shadow, and spatial window cues")
    print("PASS: draggable guides, mask-contour crop, undo/redo, and reset defaults")
    print("PASS: camera-before-MediaPipe ordering")
    require("float backgroundDepthAt(" in html, "2層背景の剛体視差用Depth関数がありません")
    require("float bd=backgroundDepthAt(uv);" in html, "背景3層視差が画素ごとの中心ガウスDepthで有機的に変形します")
    require("backgroundDepthAt(base)" in html and "float backgroundDisparity=" in html, "2層背景の視差量が画素ごとのDepthに依存しています")
    print("PASS: pinned MediaPipe dependency and CPU fallback")
    require("function withTimeout(" in html, "人物分離のタイムアウト補助関数がありません")
    require("withTimeout(createImageSegmenter()" in html or "withTimeout(createImageSegmenter(" in html, "人物分離モデル読込にタイムアウトがありません")
    require("withTimeout(personMaskWithOverlay(" in html and "segmentStillImage(imageSegmenter,image)" in html, "人物分離推論にタイムアウトがありません")
    require("async function zoomRefinePersonMask(" in html and "await zoomRefinePersonMask(" in html and "zoomArea<beforeArea*.6" in html, "人物範囲の切出し拡大再分離（失敗時は元マスクへ戻す）がありません")
    require("印刷の網点や色ムラで「平坦」判定から漏れる文字" in html and "const inkNear=dilateHoleByDistance(person" in html and "Math.max(bx1-bx0,by1-by0)<=maxDim*.2" in html, "インク色の文字成分検出（髪・暗い机の誤検出抑制つき）がありません")
    require('id="layerFixFold"' in html and "function layerFixApply(" in html and "function layerFixPaint(" in html and 'mode==="front+"' in html and "currentSubjectOverlay=frontArea>0?" in html, "レイヤー修正（手動ブラシ：手前層／人物の追加・除外と適用）がありません")
    require("function loadTextDetector(" in html and "ch_PP-OCRv3_det_infer.onnx" in html and "1cfba2e90fc938db55889873735088de210cc173" in html and "async function detectTextRegions(" in html and "console.warn(\"text detection skipped\"" in html and "textRegions.mask" in html, "文字領域検出(PP-OCRv3 det・固定版・失敗時は従来経路)の組込がありません")
    require('id="segTier"' in html and "const trimapFn=async(image,mask,overlay,band,unknown)=>" in html and "trimapFn.plain=highTier" in html and "trimapFn&&trimapFn.plain!==false" in html and "console.warn(\"trimap matting skipped\"" in html and "matteFn,textFn,trimapFn)" in html and "p3dSegTier" in html and "if(sourceImage&&subjectMaskCanvas&&!startingSegmentation)autoSegmentPerson();" in html, "人物分離モデルの切替（標準／高精度ViTMatte・文字あり画像は標準でも・切替時に再分離・失敗時は標準）がありません")
    require("outputConfidenceMasks:true" in html and "function personConfidenceCanvas(" in html and "function refinePersonMaskConsensus(" in html and "{anchor:firstConfidence}" in html and "alphas[0][i]<.25" in html and "refinePersonMaskWithMatte(zoomed,trimapAlpha,textBand,unknown)" in html, "複数判断の合意マスク（信頼度＋マッティング、文字層は保護）がありません")
    require("function loadTrimapMatting(" in html and "vitmatte-small-composition-1k" in html and "6bc1297f6140f055a227b6d2cfe8c093281f35d2" in html and "async function trimapMatte(" in html and "[...await mattes(source),trimapAlpha]" in html, "トライマップ型マッティング(ViTMatte・固定版・文字層保護)の組込がありません")
    require("function loadMattingSession(" in html and "onnxruntime-web@1.20.1" in html and "fa2fa546052fba4c08921230a26cc69a333fca12" in html and "function refinePersonMaskWithMatte(" in html and "personMaskWithOverlay(sourceImage,image=>segmentStillImage(imageSegmenter,image),matteFn,textFn,trimapFn)" in html and "console.warn(\"matting skipped\"" in html, "高精度マッティング(MODNet・固定版・失敗時は従来経路)の組込がありません")
    require("withTimeout(createPoseLandmarker()" in html, "姿勢検出モデル読込にタイムアウトがありません")
    print("PASS: segmentation/pose model load and inference timeouts")
    print("PASS: settings panel visibility toggle and accessibility")
    print("PASS: nine demos, stage-fit placement, silhouette auto-rig, and Live2D-style motion")
    print("PASS: Live2D debug layers, editable tagged rig parts, and motion-following wireframe/bones")
    print("PASS: layered scenes without portal ghost/gray band, ground shadows, color harmony, unified fonts")
    require("antialias:false" in html, "全画面1枚絵のWebGLでMSAAが有効です（GPU帯域の無駄）")
    require("MAX_RENDER_PIXELS" in html and "renderScale" in html, "描画画素数の上限／適応解像度がありません")
    require("data-src" in html and "hydrateDemoThumbs" in html, "ギャラリー縮小画像の遅延読込がありません")
    for demo in ("mascot", "heroine", "fluffy"):
        thumb = ROOT / "assets" / "demos" / f"demo-{demo}-thumb.jpg"
        require(thumb.exists() and thumb.stat().st_size < 80_000, f"{thumb.name} がない、または軽量ではありません")
        require(f'src="assets/demos/demo-{demo}.jpg" alt=""' not in html, f"ギャラリーが{demo}の原寸JPEGを参照しています")
    print("PASS: render pixel budget, adaptive resolution, MSAA off, lazy gallery thumbnails")
    require('id="autoSegmentOnPick" type="checkbox" checked' in html, "画像選択後の自動分離の既定がONではありません")
    require("autoSegmentPerson({closePanelOnSuccess:true})" in html and "autoSegmentOnPickEnabled()" in html, "画像選択後の自動分離が接続されていません")
    require("p3d.autoSegmentOnPick.v1" in html, "自動分離の設定が保存されません")
    print("PASS: auto person segmentation after image pick (opt-out, failure keeps manual path)")
    for element_id in ("layoutToggle", "mainMenu", "menuSettings", "menuNewProject", "gripW", "gripH"):
        require(f'id="{element_id}"' in html, f"レイアウト／ヘルプUIがありません: {element_id}")
    require("function applyPanelLayout(" in html and "p3d.panelLayout.v1" in html, "パネル配置（左右ドック／フロート／幅高さ）の処理・保存がありません")
    require("canvas.clientWidth" in html and "innerWidth*dpr" not in html, "canvas寸法がドック配置後の実寸ではなくウィンドウ寸法です")
    require("function initHelpDots(" in html and 'class="hint">' in html, "項目別ヘルプ（?アイコン）がありません")
    require('id="appInfo"' in html and html.index('id="mainMenu"') < html.index('id="appInfo"') < html.index('id="panel"'), "アプリ名・版数がメニュー内にありません")
    require('id="helpToggle"' not in html and 'id="helpDialog"' not in html and 'id="openProjectEditor"' not in html, "廃止したヘルプ／空画像作成ボタンが残っています")
    menu = html[html.index('id="mainMenu"'):html.index('id="panel" class="is-hidden"')]
    require(menu.index("新規プロジェクト作成") < menu.index(">設定<") < menu.index("<hr") < menu.index('id="appInfo"'), "メニューの表示順（新規プロジェクト作成・設定・区切り・版数）が仕様と異なります")
    require('id="help"' not in html, "常時表示のヘルプ説明が残っています")
    require("[data-tip]::after" in html and "title=" not in html[html.index('<div id="stage">'):html.index("<script>")], "アイコンのフローティング名（data-tip）が未整備、または title が残っています")
    for label in ("画像選択", "人物自動分離", "設定初期化"):
        require(label in html, f"簡潔なボタン名がありません: {label}")
    for verbose in ("画像を選択<", "スライダを初期値へ戻す", "選択後に人物を自動分離して2層化", "選択したJSONを読込"):
        require(verbose not in html, f"冗長なボタン名が残っています: {verbose}")
    require("@media (max-width:480px)" in html and "max-height:min(62dvh,540px)" in html and "flex:0 0 64px" in html, "狭い画面の省スクロール配置がありません")
    print("PASS: split/dock layout with resizable panel, help icons, tooltips, concise labels, compact mobile sheet")
    for element_id in ("previewFit", "previewZoomIn", "previewZoomOut"):
        require(f'id="{element_id}"' in html, f"プレビューの拡大縮小／フィットUIがありません: {element_id}")
    require("function applyPreviewView(" in html and "function fitPreviewView(" in html and "function zoomPreviewAt(" in html, "プレビューの表示変換（左寄せ・拡縮・フィット）の処理がありません")
    require("const leftAlign=floatQuery.matches&&panelVisible" in html, "広い画面で設定表示中にプレビューを左寄せする処理がありません")
    require("e.ctrlKey||e.metaKey||!characterMoveAvailable()" in html, "ホイール／ピンチでのプレビュー拡縮が接続されていません")
    print("PASS: preview left-aligned on wide screens with zoom, pan and fit-to-window")
    require("leftPan=e.button===0&&e.pointerType===\"mouse\"&&previewView.zoom>1.001" in html, "拡大中のマウス左ドラッグでの画面移動がありません")
    require("limX=Math.max(base.areaW,w)/2" in html and "limY=Math.max(base.areaH,h)/2" in html, "拡大時に画像の端まで移動できるパン範囲になっていません")
    for element_id in ("viewAssistToggle", "viewAssist", "viewAssistCanvas"):
        require(f'id="{element_id}"' in html, f"画像ミニビュー／拡大鏡のUIがありません: {element_id}")
    require(html.index('id="previewZoomIn"') < html.index('id="viewAssistToggle"') < html.index('id="previewFit"'), "虫めがねボタンが拡大ボタンの右にありません")
    require('VIEW_ASSIST_MODES=["mini","loupe","off"]' in html, "ミニビュー→拡大鏡→OFF の切替順になっていません")
    require("function centerPreviewOn(" in html and "function drawViewAssist(" in html, "ミニビューでの表示位置選択／拡大鏡の描画がありません")
    for element_id in ("faceEditor", "feCanvas", "openFaceEditor", "feCells", "fePlay"):
        require(f'id="{element_id}"' in html, f"顔パーツ拡大編集のUIがありません: {element_id}")
    require("#faceEditor[hidden]{display:none}" in html, "顔パーツ編集ウィンドウのhiddenがIDセレクタのdisplayに負けます")
    require("ArrowRight" in html and "FE_FRAMES" in html and "facePose" in html, "矢印キーのコマ送り（瞬き・口・表情）がありません")
    require("uniform vec4 u_featureAngle;" in html and "u_featureAngle" in html[html.index("gl.uniform4f(U.u_featureAngle"):html.index("gl.uniform4f(U.u_featureAngle")+80], "目・口の角度がシェーダへ渡されていません")
    require("e.target instanceof Element&&e.target.closest" in html, "キー操作でdocumentが対象のとき例外になります")
    print("PASS: left-drag pan to image edges, mini-view/magnifier toggle, face-part zoom editor with frame stepping and angle")
    require('e.target.value=""' in html[html.index('$("#file").addEventListener("change"'):html.index('$("#file").addEventListener("change"')+400], "画像選択後に入力値を消しておらず、同じファイルを再選択しても表示されません")
    for element_id in ("pjEditor", "pjCanvas", "menuNewProject", "pjNew", "pjSave", "pjLoadFile", "pjAddFile", "pjPaste", "pjApply"):
        require(f'id="{element_id}"' in html, f"プロジェクト／レイヤ編集のUIがありません: {element_id}")
    require("#pjEditor[hidden]{display:none}" in html, "プロジェクト編集ウィンドウのhiddenがIDセレクタのdisplayに負けます")
    require('document.addEventListener("paste"' in html and "clipboardData" in html, "⌘/Ctrl+Vでのレイヤ貼付がありません")
    require("function pjConstrain(" in html and "e.shiftKey" in html[html.index('pjCanvas.addEventListener("pointermove"'):html.index('pjCanvas.addEventListener("pointermove"')+500], "Shift押下での垂直／水平固定移動がありません")
    require('format:"P3D-Project"' in html and "function pjLoad(" in html, "プロジェクトの保存／読込がありません")
    print("PASS: file re-select fix, project editor (new/save/load, clipboard paste, image import, shift-axis-lock move)")
    # 2026-11-05 部位／ボーン編集UIの修正と改善
    require("function paintPartWire(" in html and html.count("paintPartWire(") >= 3, "部位範囲の描画がメイン画面と顔パーツ編集で共通化されていません")
    fe_tick = html[html.index("function feTick("):html.index('window.addEventListener("pagehide"')]
    require("paintPartWire(ctx" in fe_tick and "partOutlineLocal(" not in fe_tick, "顔パーツ編集が独自の範囲描画を持っています（表示差の原因）")
    require("function syncMotionFieldState(" in html and 'classList.toggle("off",!on)' in html, "動作OFF時のグレーアウトがありません")
    require("select:disabled,input:disabled" in html and "#maskFold[open]{gap:" in html, "無効状態のグレー表示またはマスク欄の行間がありません")
    require("function regularizePoseLandmarks(" in html and "regularizePoseLandmarks(mapped" in html, "姿勢の人体比率補正がありません")
    require("const BONE_PART_LINKS=" in html and "function syncLinkedPartsToBones(" in html and "applyInitialBoneSync(parts,bones)" in html, "ボーンと部位範囲の同期がありません")
    require("syncLinkedPartsToBones();" in html[html.index('guideDragTarget.startsWith("bone:")'):html.index('guideDragTarget.startsWith("resize:")')], "ボーンのドラッグが同期中の部位へ反映されません")
    layer_fn = html[html.index("function renderLayerList("):html.index("function setLayerParent(")]
    require("layerParentTag" not in layer_fn and "親:" not in layer_fn, "レイヤー行に「親:〜」表示が残っています")
    require("beginInlineRename(" in layer_fn and "attachDoubleTap(" in layer_fn and "layerShape" in layer_fn and "UI_ICONS.eyeOff" in layer_fn and "UI_ICONS.link" in layer_fn, "レイヤー行の直接名前編集・形状プルダウン・目アイコン・同期アイコンがありません")
    require(html.count("makeEdgeScroller(container") >= 2 and html.count("initListResizeGrip(container") >= 2, "リストのドラッグ自動スクロール／高さ変更がレイヤーとボーンの両方にありません")
    require('id="boneTreeList"' in html and "function renderBoneList(" in html and "function setBoneParent(" in html, "ボーン一覧のツリー表示・ドラッグ編集がありません")
    require("ワイヤー表示切替" in html and "ワイヤー表示の切替" not in html, "ワイヤー表示切替の名称が仕様と異なります")
    # ボーン→部位の向き: ボーンの表示位置は部位の動きに依存せず、部位がボーンの動きへ寄る
    bone_state = html[html.index("function bonePointSourceDisplayState("):html.index("function bonePointDisplayState(")]
    require("rigPartSourceDisplayState(" not in bone_state and "bonePointMotionState(" in bone_state, "ボーンの表示位置が部位の動きに依存しています（向きが部位→ボーン）")
    require("function rigPartBoneInfluence(" in html and "rigPartBoneInfluence(partId,nowSeconds)" in html[html.index("function rigPartSourceDisplayState("):html.index("function bonePointMotionState(")], "部位がボーンの動きへ追従していません")
    require("function effectiveBoneMotion(" in html and "function updateBoneSprings(" in html and "parent.x*BONE_SPRING_PARAMS.inherit" in html, "ボーン独自のばね／親ボーンからの継承がありません")
    require("updateBoneSprings(seconds,strength,deltaSeconds" in html and "effectiveBoneMotion(point.id)" in html[html.index("function bonePointMotionState("):html.index("function rigPartBoneInfluence(")], "ボーンのばねが動きの更新・表示へ接続されていません")
    print("PASS: part/bone editor UI (shared wire painter, motion gray-out, pose regularization, bone-part sync, tree lists)")
    # レビュー(R261122-01)で確認した不具合の回帰検査
    require("pow(" not in html[html.index("float eyeSides="):html.index("float mouthBand=")] and "float sq1(" in html, "シェーダで負の底の pow() が使われています（GLSL未定義動作）")
    render_fn = html[html.index("function render(now){"):html.index("function render(now){") + 400]
    require("requestAnimationFrame(render);" in render_fn and "try{renderFrame(now)" in render_fn, "render の例外で描画ループが止まります（rAF 再登録が先頭にありません）")
    demo_fn = html[html.index("const poseProfile=await inferHumanPoseProfile("):html.index("const poseProfile=await inferHumanPoseProfile(") + 420]
    require(demo_fn.index("loadSerial!==demoLoadSerial") < demo_fn.index("activeRigProfile=poseProfile"), "古いデモ読込の姿勢結果が新しい読込を上書きします")
    require("pose[name]&&Math.hypot(" in html, "アクセサリ自動選択が欠けた足首ランドマークで例外になります")
    require("hit>=0?pjSelLayer():null" in html, "プロジェクト編集で空白タップが選択中レイヤーのドラッグを始めます")
    require("layerFixApplying" in html and html.count("setTimeout(()=>URL.revokeObjectURL(url),30000)") == 2, "適用の二重実行または保存URLの早期解放が残っています")
    color_fn = html[html.index("const extraPartColor="):html.index("const extraPartColor=") + 160].split("\n")[0]
    color_js = "const EXTRA_PART_COLORS=['a','b','c','d'];" + color_fn + ";console.log([0,1,2,5,9].map(extraPartColor).join(','))"
    color_out = subprocess.run(["node", "-e", color_js], capture_output=True, text=True, check=True).stdout.strip()
    require("undefined" not in color_out and color_out == "d,a,b,a,a", f"追加部位の色インデックスが負数になります: {color_out}")
    print("PASS: review R261122-01 regressions (shader pow, render loop, demo race, ankle null, project drag, apply re-entry, color index)")
    # R261122-02: 高・中の残課題の回帰検査
    start_cam = html[html.index("async function startCamera("):html.index("async function createFaceLandmarker(")]
    require("session!==cameraSession" in start_cam and "cameraCancelled()" in start_cam, "カメラ開始中に停止された場合の取り消し処理がありません（停止後にカメラが起動し続けます）")
    require("function stopCamera(" in html and "cameraSession++" in html[html.index("function stopCamera("):html.index("function stopCamera(") + 120], "stopCamera が進行中の開始を無効化していません")
    detect_fn = html[html.index("function detect(now){"):html.index("let dragging=false;")]
    require("catch(e){}" not in detect_fn and "detectFailStreak" in detect_fn, "顔検出の例外を握りつぶしています")
    require('addEventListener("pageshow"' in html and 'addEventListener("ended"' in html, "bfcache復帰／カメラ中断時の状態復旧がありません")
    require("tiltNeedBaseline" in html, "傾きの基準値が最初のセンサー値で取られていません")
    require("const epoch=imageEpoch()" in html and "pendingAutoSegment" in html, "人物分離が古い画像の結果を新しい画像へ適用します")
    require("const layered=await createLayeredSceneFromMask();" in html and "if(!layered" in html, "2層化に失敗しても成功表示になります")
    require("try{prog=buildMainProgram()}" in html and "webglcontextlost" in html, "シェーダ失敗／コンテキスト喪失時に原因を表示しません")
    require("guideDragPointerId" in html and 'event.type!=="pointercancel"' in html, "ガイドのドラッグが別の指やキャンセルで壊れます")
    require("MAX_TEXTURE_SIZE" in html and "const mySerial=++loadUrlSerial" in html, "画像読込の順序競合／サイズ検証がありません")
    require("aria-pressed" in html[html.index("const TOGGLE="):html.index("const TOGGLE=") + 700], "状態クラスと aria-pressed の同期がありません")
    require(start_cam.count("session!==cameraSession") >= 3, "enumerateCameras 後にもセッション確認が必要です（停止後のUI上書き）")
    require("sceneEpoch!==imageEpoch()" in html and "releaseStaleDrags" in html and "imageSegmenter=null;" in html, "2層化の画像世代確認／ドラッグ状態の解除／bfcache後のモデル再読込がありません")
    require('else if(!$("#faceEditor").hidden)feClose();' in html and "max(var(--dock-l),env(safe-area-inset-left))" in html, "Escapeで前面の編集窓を閉じる処理／dockのsafe-area二重加算の回避がありません")
    # R261123-01: 残りの中・低の課題の回帰検査
    require("const mapEpoch=imageEpoch()" in html and "stuckTimer" in html, "遅れて届く深度/マスクの破棄、またはモデル読込タイムアウト後の再試行がありません")
    require("compArea[label]++" in html and "if(!pose[name])continue;" in html, "アクセサリ検出が成分ごとの全画素走査／足首ランドマーク欠落の保護を失っています")
    require("atlasNow-(maskState.atlasBuiltAt||0)>80" in html, "マスク編集中のグリッド再計算が間引かれていません")
    require("viewDragPointerId" in html and "characterDragPointers.clear()" in html, "視点・キャラ移動のドラッグが別の指やモード切替で壊れます")
    require("const facePoseActive=Boolean(facePose&&activeRigProfile)" in html and "u_featureExpr,facePoseActive" in html, "リグが無い間も顔の手動ポーズが uniform に残ります")
    require("closeLayerFixModal" in html and "lfPreviousFocus" in html and ":focus-visible{outline:2px solid #79e7ff" in html, "レイヤー修正のフォーカス管理／pjCanvas のフォーカス表示がありません")
    require(html.index("@media (max-width:480px){#viewAssist,#pjEditor,#faceEditor") > html.index("#faceEditor{top:calc("), "狭幅用の浮動ウィンドウ位置の上書きが基本ルールより前にあり効きません")
    require("top:62px" not in html, "浮動ウィンドウの top が safe-area を考慮していません")
    # R261125-02: 文字のない画像でも精密化マスク（拡大再分離＋合意マスク）を人物領域に使う
    require("personMapsFromResult(separated.result,separated.maskCanvas);" in html and "separated.overlay?separated.maskCanvas:null" not in html, "文字のない画像で精密化した人物マスクが捨てられています")
    # R261125-04 (B10): 目・眉の縦半径の下限が縦横比を考慮する（縦長写真で縦に膨らまない）
    require("width*.42*aspect" in html and "width*.16*aspect" in html and "mouthWidth*.18*aspect" in html, "目・眉・口の縦半径の下限が縦横比を掛けていません")
    # R261202-02: OWL3D Shift分析から取り入れた品質改善
    for element_id, label in [
        ("autoDepth", "端末内Depth自動生成"),
        ("depthComfort", "立体感プリセット"),
        ("enableMesh", "2.5Dメッシュ切替"),
        ("meshStrength", "2.5Dメッシュ強度"),
        ("saveHalfSBS", "Half-SBS画像保存"),
        ("saveFullSBS", "Full-SBS画像保存"),
        ("sbsEyeSeparation", "SBS眼間視差"),
        ("calibrateFace", "顔追跡中央合わせ"),
    ]:
        require(f'id="{element_id}"' in html, f"{label}のUIがありません")
    require("depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model_quantized.onnx" in html, "Depth Anything V2 Smallの固定版モデルURLがありません")
    require("function normalizeRelativeDepth(" in html and "function generateDepthOnDevice(" in html, "端末内Depth推論または外れ値に強い正規化がありません")
    require('withTimeout(ort.InferenceSession.create(DEPTH_MODEL_URL' in html and 'withTimeout(session.run(feeds),120000,"Depth推論")' in html, "Depthモデル読込／推論のタイムアウトがありません")
    require("function applyDepthComfortPreset(" in html and "comfort:" in html and "standard:" in html and "pop:" in html, "Comfort／Standard／Popプリセットがありません")
    require("attribute float a_meshDepth;" in html and "uniform float u_meshStrength;" in html and "gl.drawElements(gl.TRIANGLES" in html, "Depthグリッドの2.5Dメッシュ描画がありません")
    require("function updateDepthMesh(" in html and "function createDepthGrid(" in html, "Depth Mapを2.5Dメッシュへ反映していません")
    require("function saveSBSImage(" in html and "readWebGLFrame(" in html, "左右眼を別視点で描画するSBS画像保存がありません")
    require("function robustFaceMeasurement(" in html and "function updateFaceTracking(" in html, "複数ランドマークと外れ値抑制を使う顔追跡安定化がありません")
    require("FACE_LOSS_HOLD_MS" in html and "faceCalibrationSamples" in html, "顔消失時のホールド／再センタリングまたは再較正がありません")
    require('APP_VERSION="2026.12.02"' in html and 'APP_BUILD="owl3d-quality r15"' in html, "OWL3D品質改善版のバージョンが不正です")
    print("PASS: OWL3D-derived depth generation, stabilized tracking, comfort presets, 2.5D mesh, SBS output")
    print("PASS: review R261122-02 regressions (camera session token, detect errors, stale segmentation, shader/context errors, drag pointer ids, aria sync)")
    print("PASS: Cross-AI governance documents")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, ValueError, subprocess.CalledProcessError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
