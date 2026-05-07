# ComfyUI 接入说明

这个项目默认把 `ComfyUI` 作为本地生成引擎，通过“工作流模板 + 参数渲染”的方式接入。

## 推荐接入方式

1. 在 ComfyUI 中调好一个能稳定出图的工作流
2. 使用 API 格式导出 workflow JSON
3. 把 workflow 放到 `workflows/comfyui/`
4. 将固定值替换成占位符
5. 用脚本渲染出最终提交给 `/prompt` 的 JSON

## 占位符约定

脚本会递归替换 JSON 里的字符串占位符，格式如下：

- `{{checkpoint_name}}`
- `{{positive_prompt}}`
- `{{negative_prompt}}`
- `{{seed}}`
- `{{width}}`
- `{{height}}`
- `{{steps}}`
- `{{cfg}}`
- `{{sampler}}`
- `{{scheduler}}`
- `{{batch_size}}`
- `{{filename_prefix}}`

你也可以添加自定义字段，只要在渲染时提供对应参数即可。

## 推荐文件命名

- `workflows/comfyui/prop_icon_basic.template.json`
- `workflows/comfyui/scene_prop_basic.template.json`

## 推荐执行顺序

1. 准备好 `config/local.yaml`
2. 在 `pipeline/briefs/` 新建一个资产需求 YAML
3. 运行 `build_manifest.py`
4. 准备一个带占位符的 ComfyUI workflow 模板
5. 运行 `render_workflow.py`
6. 如需直接提交，再运行 `submit_prompt.py`

当前这台机器上已探测到的本地设置是：

- ComfyUI 地址：`http://127.0.0.1:8000`
- 输出目录：`/Users/chenhongchi/Documents/ComfyUI/output`
- 默认模型：`sd_xl_base_1.0.safetensors`

## 示例命令

```bash
python3 scripts/pipeline/build_manifest.py \
  --brief pipeline/briefs/prop_lantern_001.yaml \
  --config config/local.yaml
```

```bash
python3 scripts/comfyui/render_workflow.py \
  --manifest pipeline/manifests/prop_lantern_001/latest.json \
  --template workflows/comfyui/prop_icon_basic.template.json \
  --output output/prop_lantern_001/workflow.json
```

```bash
python3 scripts/comfyui/submit_prompt.py \
  --config config/local.yaml \
  --prompt-file output/prop_lantern_001/workflow.json
```

```bash
python3 scripts/comfyui/run_from_manifest.py \
  --manifest pipeline/manifests/prop_lantern_001/run_demo.json \
  --template workflows/comfyui/prop_icon_basic.template.json \
  --config config/local.yaml \
  --seed 42 \
  --start-server
```

## 关于模板来源

不同 ComfyUI 工作流的节点 id 不一样，所以仓库里不预置“强绑定节点 id”的模板。

这样做是为了避免你替换模型或节点流后，工程结构反而变成障碍。这个项目只规定模板位置、占位符命名和渲染方式，不限制你具体怎么搭 ComfyUI 图。
