# CHANGELOG

## 0.55.0 · 2026-12-07　全书收卷

- 新增**全书目录页** `docs/mulu.html`：七卷四十八题，一题三入口（章／注音／书幅），附编八种与总目并列；首页、纲目接线。
- 首页加「全书收卷」一节，说明三入口与「此后增补只入附编」之约。
- 出**安卓离线包** `daokedao-maoshi-v0.55.0.apk`（5.0 MB，versionCode 55000）：全站 110 页＋49 幅书幅＋50 页注音本＋8 页总图内嵌，五款字体内嵌宋体两档，零权限；release 证书签名。
- SHA-256 `a6cf419c2b23800004bab71b98a726cdab80dad024fa705bdd6d43b145b93d2a`。包内断链 0，`aapt2 badging` / `apksigner verify` / `zipalign -c 4` 三项通过，dex 含 `MainActivity` 实体。

## 0.54.0

- 七卷总图加「数」带：按年计数着色，色深即多；卷六 1961 年最深（五首并出）。图例移带下左端。

## 0.53.0

- 新建 `scripts/gen_niantu.py` 与 `docs/nian/` 七幅「境·诗·年」长卷，总览页 + 各卷首章嵌图。
