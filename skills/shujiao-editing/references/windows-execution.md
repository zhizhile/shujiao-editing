# Windows 执行说明

先按 [版本与短段验证](compatibility.md#版本与短段验证) 核对实际安装环境。首次或环境变化时，先完成独立短段的读写、重开播放和改字保存验证，再执行整片制作。

剪辑判断与 Mac 完全共用；本页只替换本机执行办法。此入口已做代码和媒体样本检查，尚未在 Windows 剪映完成真机验收。第一次先完成短段的保存、重开与播放验证，分别记录各步结果。

## 1. 检查与一次准备

使用当前 Codex 可提供的 64 位 Python 3.10–3.12，运行 `python -X utf8 scripts/preflight.py`。确认剪映当前安装版本、草稿位置、字体候选和本地工具缺项。从运行中的剪映路径确认当前版本，再测试该版本的实际草稿读写。默认安装位置候选由 preflight 列出，自定义位置再询问用户。

第一次向用户说明需在 Skill 自己的 `.runtime` 文件夹下载运行依赖和 Whisper small 模型（模型通常数百 MB，需要网络，下载完成后本地识别）。用户同意后执行：

```text
python -X utf8 scripts/setup_portable.py --download-model
```

之后 `<py>` 一律指该 Skill 下 `.runtime/venv/Scripts/python.exe`，重新运行 `<py> -X utf8 scripts/preflight.py`。使用已有本地 Whisper 模型时设置 `SHUJIAO_WHISPER_MODEL` 为目录，不额外下载。下载失败或版本不合时记录准确缺项并停止该准备步骤，不反复更换模型、系统或安装来源。

源码已固定依赖版本及 Windows 草稿读写库的具体版本；不复制剪映的程序库。Windows 草稿兼容性依赖用户实际安装版本。

## 2. 先验证一个新的空白草稿

有实际电脑操作工具时，在剪映首页新建准确命名的“薯角试剪-视频名”草稿，保存并回到首页。没有该工具时请用户做这一步并提供草稿位置。由剪映新建操作生成首页登记，保留正式稿及其身份。

所有命令的路径用独立参数传入并正确引用；`<安装目录>` 是含 `videoeditor.dll` 的当前剪映版本目录。

```text
<py> -X utf8 scripts/draft_windows.py --install-dir <安装目录> init <新草稿目录> --exact-name <准确目录名> --closed --receipt ready.json
<py> -X utf8 scripts/draft_windows.py --install-dir <安装目录> read <新草稿目录> blank.json
```

初始化只接受空白草稿，并先在内存中核对读写是否一致，记录唯一身份与恢复副本。失败就停在这里，不开始整片制作。第二条命令输出当前文件指纹，后面写入必须使用它。

## 3. 原片、声音与画面

`<py> -X utf8 scripts/analyze_media.py <原片> <分析目录>` 直接使用 Windows 本地识别，输出 source.json、audio.pcm、audio.wav、words.jsonl、transcript.txt。预检分析和后续剪辑使用同一目录。续跑时由 `progress.json` 校验原片与已完成产物，跳过已完成且有效的步骤；旧目录缺少该记录时保留作参考，需重新分析时使用新目录。

画面用 `<py> -X utf8 scripts/portable_media.py frames <视频> <输出目录> <秒数...>`；输出记录请求时间与实际画面时间。图片拼图用 `portable_visuals.py contact <输出.png> <图片...>`。波形使用同一 `waveform.py` 与 `audit_breaths.py`；需要看放大的波形图时使用 `portable_visuals.py waves <输入.json> <输出.png> --font <本机中文字体>`，输入格式与 wave_sheet.swift 相同。简单图形分层使用 `portable_visuals.py shapes <输入.json> <输出.png>`，与 draw_shapes.swift 的底部原点坐标一致。

转写仅定位，仍按 breath-cuts.md 检查真正字头、尾音和无意义等待。Windows 识别结果可能与 Mac 不同，不继承旧词时间或剪点。声音解码按原始时间放回对应位置，遇到缺失时间戳就停止，不能把起始空白挪掉再切视频。手机旋转画面先抽帧肉眼检查再使用。

## 4. 同一套剪辑判断与生成工具

选段、字幕对齐、景别与重点字、真实素材、声音及额外调用的MG使用同一套规则及脚本：`select_takes.py`、`apply_cuts.py`、`align_captions.py`、`compose_beats.py`、`layout_captions.py`、`assemble.py`。`check_cut_audio.py` 和 `sound_inventory.py` 自动走 Windows 声音入口。所有命令使用 `<py> -X utf8`，中文内容为 UTF-8。

在 plan 中显式填写本机实际存在的 `font` 和需要的 `title_font`，不要写 Mac 字体路径。核心生成器不会替你猜 Windows 字体。无个人字体时使用 starter-assets.md 的随包字体，资源准备脚本可在 Windows 运行；声音按 favorite-sounds.md 查找。Windows 查找同款的完整流程待本机验证。音效来自随包或用户许可的素材，正常音量默认 1.0，未找到的素材不能编造。

```text
<py> -X utf8 scripts/assemble.py blank.json plan.json candidate.json
<py> -X utf8 scripts/draft_windows.py --install-dir <安装目录> install <新草稿目录> candidate.json --plan <当前最终计划.json> --expected-sha <刚读取的指纹> --exact-name <准确目录名> --closed --receipt saved.json
```

写入要求存在初始化记录，草稿身份一致、期间没有变化、已关闭；先验证候选再写入，保留恢复副本。保护检查通过后，只写该新草稿的主文件及唯一时间线，正式稿和首页登记保持原样。

## 5. 核对同一次短段测试，继续本次制作

首次用 [版本与短段验证](compatibility.md#版本与短段验证) 的约 6 秒测试，覆盖两段视频、可编辑中文字幕、一处景别变化，以及改字保存和重开。已有当前环境的通过记录时直接复用。

保存后重新打开，让当前实际工具或用户确认画面、时长、中文字体、音画同步、字头和尾音。若没有电脑操作工具，明确请用户打开播放；按实际看到、听到的范围记录结果。短段通过后按 [分阶段交付](local-execution.md#分阶段交付) 制作本次所需版本。

文件读写不兼容、程序报错或素材无法定位时，保留提示和新草稿，不要求用户降级、修改正式稿或继续耗费整片时间。

写入候选草稿时同样传 `--plan 当前最终计划.json`，沿用本包执行入口的最终气口报告与决策记录；Windows桥接在写入前和读回后核对主轨源区间、帧率和关联包袱。离线通过不代表Windows实机播放已验证。

本机兼容补丁：若剪映原生保存省略默认 30 fps，先在该草稿设置界面实际核对 30.00 帧/秒。可将观察写入本次工作目录 JSON（schema_version:1、fps:30、content_id、install_dir、videoeditor_sha256、observed_in_native_settings:true、observation），在 draft_windows.py 的子命令前传 `--native-fps-evidence 文件路径`。仅对内容 ID 和程序库指纹匹配、确实缺少 fps 的读回对象，在内存中还原已观察默认值；不改原生文件，不覆盖显式 fps，不改变源素材探测、剪点、音频或项目身份核验。没有实际界面观察时不得生成该凭据。

## 待审预览与正式保存
首次审看或仍有真实未决气口时，生成用 `assemble.py ... --pending-preview`，保存用本页 `draft_windows.py install ... --pending-preview`。两步都必须明确选择；保留完整未决清单，不批量改为保留。默认不加该参数的流程要求未决项全部处置且正常速度听审通过。详见 [最终气口检查](local-execution.md#最终气口检查必须跟着最终剪点走)。

生成的 `candidate.json.breath-review.json` 保存在本次工作目录、剪映工程目录之外。保存时默认读取它，也可传 `--review`；当前项目登记不在工程父目录时，用 `--project-meta` 指定实际 `root_meta_info.json`。外部凭据绑定工程、主文件及唯一时间线，不依赖剪映会删除的内嵌字段。原生保存关闭后运行：

```text
<py> -X utf8 scripts/draft_windows.py --install-dir <安装目录> verify <新草稿目录> --plan plan.json --review candidate.json.breath-review.json --receipt native-review.json --pending-preview
```

正式验收去掉 `--pending-preview`，要求完整处置与真实正常速度听审记录。中断或错配不能靠重命名标签通过；需要恢复本次写入前的文件时，确认准确草稿关闭后运行 `draft_windows.py --install-dir <安装目录> recover <新草稿目录> --review <外部记录> --exact-name <准确目录名> --closed --receipt recovery.json`。恢复核对和并发保护与 Mac 共用，见 [外部复核记录与中断恢复](local-execution.md#外部复核记录与中断恢复)。本包自动测试中的 Windows 编解码替身不构成 Windows 真机保存或播放验收。
