# 薯角的剪辑 skill

![瓶子举起教鞭，旁边是彩色的「薯角的剪辑 SKILL」标题。](docs/images/pingzi-cover.png)

**把口播和录屏，剪成你能继续改的剪映草稿。**

![六项功能。剪气口，收紧两句话之间的空白；加字幕，让文字跟上原声；插 B-roll，讲到操作时切入录屏；加动画，用图形演示概念；配音效，对准动作落点；切景别，从人物中景切到近景。](docs/images/features.webp)

## 拖入原片，说一句就开剪

> 用薯角的剪辑 skill 剪这条教程。删掉重说，剪紧气口，字幕用我的。讲到操作时插入录屏，最后给我剪映草稿。

**只改一处也可以**　“从我最新的草稿继续，把 00:23 的字幕改成‘导出’，给我看改后的这一段。”

## 剪辑工具箱

<table>
<tr><td width="38%" valign="middle"><img src="docs/images/toolbox.webp" alt="瓶子指向剪辑时间线上的画面、字幕、波形和关键帧。"></td>
<td valign="middle">
<table>
<tr><th align="left">工具</th><th align="left">能帮你做什么</th></tr>
<tr><td><b>ChatGPT</b></td><td>梳理口播，把抽象概念画成分镜参考图。</td></tr>
<tr><td><b>Codex</b></td><td>调用 skill，读取本机素材，执行剪辑指令。</td></tr>
<tr><td><b>ChatCut</b></td><td>多段口播粗剪，把可编辑时间线交给剪映。</td></tr>
<tr><td><b>剪映</b></td><td>精剪、套字幕、调音效，保存草稿或导出成片。</td></tr>
<tr><td><b>Whisper</b></td><td>本地转写，标出每个词说在第几秒。</td></tr>
<tr><td><b>Remotion</b></td><td>把图解做成可复用的 React 动画。</td></tr>
<tr><td><b>HyperFrames</b></td><td>把网页式演示卡做成时间线动画。</td></tr>
<tr><td><b>FFmpeg / ffprobe</b></td><td>读音视频参数、转码、导出审片小样。</td></tr>
</table>
</td></tr>
</table>

<details>
<summary>取参考片、读素材和测速用什么？</summary>

| 工具 | 用途 |
| --- | --- |
| Shot Notes / yt-dlp | 小红书优先用 Shot Notes。其他支持的链接可用 yt-dlp 获取获准使用的参考片。 |
| PyAV | 在本地读取视频帧和音频，供抽帧和波形分析使用。 |
| hyperfine | 比较同一小样在不同解码或渲染方式下的耗时。 |

</details>

按项目选用工具。首次使用可查看[使用方法](skills/shujiao-editing/使用方法.txt)和[剪映兼容说明](skills/shujiao-editing/references/compatibility.md)。
