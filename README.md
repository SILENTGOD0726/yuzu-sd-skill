# 柚子社风格 SD 小人

**v1.0.0** · Codex 技能，以《千恋＊万花》的 SD 小剧场为主要画法参考。

| 你提供 | 技能会做 |
|---|---|
| 人名，可附作品 | 主动查官方资料和造型。能核实唯一对象就开始，遇到重名或缺关键信息时先问。 |
| 动漫图或原创设定 | 根据图片或设定直接制作 SD。 |
| 真人照 | 先生成并检查普通比例二维动漫稿，再用该稿制作 SD。默认自动衔接，交付两张图。 |

默认做一张方形透明 PNG，全身入画。可指定同框、分张、头像、白底和小剧场背景。

## 安装和使用

将整个 `skills/yuzu-sd` 目录复制到 Codex 的技能搜索目录，如 `~/.agents/skills/` 或项目的 `.agents/skills/`。已使用 `~/.codex/skills/` 的环境可沿用该目录。[Codex Skills 文档](https://developers.openai.com/codex/skills/)

- `$yuzu-sd 庄方宜`
- 上传动漫图后发 `$yuzu-sd 画成白底小人，表现她刚发现信封拿反了`。
- 上传真人照后发 `$yuzu-sd 做成透明贴纸，保留眼镜和外套`。
- `$yuzu-sd 庄方宜和祀同框自拍，只给提示词`。

查姓名需要联网。成图需要可用的生图工具。真人流程还需要工具支持参考图输入和引用中间稿。工具能力不足时，技能会说明完成到哪一步，并提供可复制的提示词和配图顺序。可选本机画风图库位置见[素材与身份](skills/yuzu-sd/references/identity.md)。

## 检查成图

两个脚本需要 Python 3.10+ 和 Pillow。从仓库根目录执行。

```sh
python skills/yuzu-sd/scripts/check_png.py "图.png"
python -B skills/yuzu-sd/scripts/pad_square.py "图.png" "留白版.png"
python -B -m unittest discover -s tests -v
```

检查器核对格式、尺寸、透明像素和留白。补边适用于轮廓完整且允许扩大画布的透明图。人物辨识度、画法和背景残留需看图核对。详见[验收与修正](skills/yuzu-sd/references/review.md)与[行为测试记录](tests/scenarios.md)。
