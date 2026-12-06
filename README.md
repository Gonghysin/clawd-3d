# Clawd 3D · 角色版

![全员合照](docs/lineup.png)

用体素方块给 Claude Code 的吉祥物 Clawd 换上 14 个角色的造型。形状和眼睛位置保持 Clawd 原样，只用平涂色块、黑色方块眼睛加各自的标志特征。所有方块都是轴对齐的，并且做过两两相交检查，**没有穿模**。

| 组 | 角色 |
|---|---|
| VOCALOID | 初音未来 · 洛天依 · 重音Teto |
| MyGO!!!!! | 高松灯 · 千早爱音 · 要乐奈 · 长崎爽世 · 椎名立希 |
| Ave Mujica | 丰川祥子 · 三角初华 · 若叶睦 · 八幡海铃 · 祐天寺若麦 |
| 原创 | kagami（白毛黑耳猫，一只手和一条腿带灰色渐变） |

## 本地预览

```bash
python3 -m http.server 8765
# 浏览器打开 http://127.0.0.1:8765/
```

- 拖动旋转、滚轮缩放、右键平移，点一下角色会跳
- 地址后缀：`#clawd` 原版，`#all` 全员合照，`#group:MyGO!!!!!` 乐队合照，`#miku` 等单人
- `?dbg=1` 把穿模检查结果写进页面标题，`?back=1` 从背后看

three.js 0.160 通过 jsdelivr 加载，不需要构建。

## 文件

| 路径 | 内容 |
|---|---|
| `parts.js` | 全部角色的几何和配色（单位 mm，+Z 朝前，Y 朝上） |
| `index.html` | 预览页：阴影、呼吸、眨眼、点击跳跃、合照台阶 |
| `print/clawd_<id>.3mf` | 每个角色的 Bambu Studio 多色 3MF，每个方块一个零件，按颜色分配耗材 |
| `export_3mf.py` | 从 `parts.js` 重新生成 `print/`（需要 node） |
| `3mf/`、`models/` | Clawd 原版模型，来自 [clawd-mochi](https://github.com/yousifamanuel/clawd-mochi) |

`print/` 里的 3MF 是按预览造型直接导出的。部分配件较薄、悬空，打印前请在切片软件里检查并加支撑。

## 许可

代码和角色模型用 MIT 协议，见 [LICENSE](LICENSE)。Clawd 原版模型来自 Yousuf Amanuel 的 clawd-mochi（MIT），原许可声明见 [NOTICE](NOTICE)。

Clawd 是 Anthropic 的吉祥物；初音未来、洛天依、重音Teto、MyGO!!!!!、Ave Mujica 的角色版权归各自权利方所有。本项目是非官方同人作品，MIT 只覆盖本仓库的代码和模型文件，不授予任何角色或商标的权利。
