# Unity 美术资产 AIGC 工作流

## 1. 输入层

输入不是一句自然语言，而是一份结构化需求。

每个资产至少需要这些字段：

- `asset_id`
- `asset_type`
- `usage_scene`
- `style_tags`
- `target_resolution`
- `background`
- `variation_count`
- `unity_import_type`
- `notes`

这样做的价值：

- 减少提示词漂移
- 方便批量生成
- 方便导入 Unity
- 方便后续做复现和审计

## 2. 生成层

建议把生成层拆成两部分：

- `prompt builder`
  把需求单转成统一风格的正向/负向提示词
- `image generator`
  对接具体模型或节点流

如果后续接 ComfyUI，这层可以直接映射到工作流节点参数。
如果后续接 OpenAI Images，这层可以映射成 API 请求参数。

## 3. 评审层

AI 出图不等于可生产。

至少需要记录：

- 是否采用
- 采用哪一版
- 是否需要二次修复
- 是否满足透明背景/尺寸/风格一致性

建议在 `manifest` 中保存：

- 模型名
- 提示词
- 负面提示词
- 种子
- 生成时间
- 审核结论

## 4. 后处理层

这一层决定素材能否真正进入 Unity。

常见动作：

- 去背景
- 超分放大
- 修复边缘瑕疵
- 统一尺寸
- 切分 sprite
- 输出 PNG/WebP

## 5. Unity 接入层

接入 Unity 时建议不要只拷贝图片，而是配套元数据：

- `Pixels Per Unit`
- `Sprite Mode`
- `Mesh Type`
- `Filter Mode`
- `Compression`
- `Pivot`
- `Packing Tag` 或 Atlas 分组

后续可以在 Unity Editor 中写导入器，自动读取 `manifest` 并设置资源导入参数。

## 6. 最小可行版本

建议第一版先只打通下面这一条链路：

`道具需求单 -> 批量出图 -> 人工筛选 -> 产出 PNG + manifest -> Unity 导入`

这个范围小、验证快，也最容易发现命名规范、尺寸规范和 Sprite 导入规则的问题。

