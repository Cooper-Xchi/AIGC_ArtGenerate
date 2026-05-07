# 项目架构

## 目标

这个工程的重点是把 `ComfyUI` 变成 Unity 美术资产生产线中的一个生成节点，而不是把整个项目绑死在单次手工出图上。

所以架构上需要把下面几层拆开：

- `需求层`
- `编排层`
- `生成层`
- `审核层`
- `产物层`
- `Unity 接入层`

## 分层说明

### 1. 需求层

目录：

- `pipeline/briefs/`
- `pipeline/templates/asset-brief.template.yaml`

职责：

- 记录每个资产的业务意图
- 控制资产类别、风格、尺寸、背景和变体数量
- 作为后续 prompt 和 workflow 参数化的唯一输入

原则：

- 不直接写模型参数
- 不依赖具体工作流节点 id
- 只描述资产需求，不描述技术实现

### 2. 编排层

目录：

- `scripts/`
- `config/`

职责：

- 读取 brief
- 选择合适的 ComfyUI workflow 模板
- 注入模型名、提示词、尺寸、种子和批次参数
- 生成一次可追踪任务

这一层后续可以做成：

- `build_prompt`
- `build_workflow`
- `submit_job`
- `write_manifest`

### 3. 生成层

目录：

- `workflows/comfyui/`

职责：

- 保存可复用的 ComfyUI JSON 工作流模板
- 按资产类型划分模板
- 区分最小工作流和精修工作流

建议最少准备两类：

- `prop_icon_basic`
- `scene_prop_basic`

后续再扩展：

- `character_portrait`
- `ui_ornament`

### 4. 审核层

目录：

- `pipeline/manifests/`
- `assets/generated/`
- `assets/approved/`

职责：

- 保存生成记录
- 区分候选图与采用图
- 记录审核人、状态、修改意见和最终版本

建议状态字段：

- `draft`
- `generated`
- `reviewing`
- `approved`
- `rejected`
- `imported`

### 5. 产物层

目录：

- `assets/generated/`
- `assets/approved/`

职责：

- 分开保存原始候选图和最终采用图
- 为 Unity 导入提供干净输入

建议路径规则：

- `assets/generated/{asset_id}/{run_id}/`
- `assets/approved/{asset_id}/`

### 6. Unity 接入层

当前先不把 Unity 工程直接放进这个仓库，但设计上要提前兼容。

后续接入方式建议有两种：

1. 这个仓库负责生产和归档，Unity 工程负责导入
2. Unity 工程作为子目录或相邻目录，通过 Editor 工具读取 manifest

Unity 接入至少需要这些信息：

- 图片路径
- 纹理类型
- Sprite 模式
- PPU
- 压缩方式
- Pivot
- Atlas 分组

## 推荐目录结构

```text
AIGC_ArtGenerate/
├── README.md
├── .gitignore
├── config/
│   ├── local.example.yaml
│   └── model-registry.example.yaml
├── docs/
│   ├── workflow-overview.md
│   ├── project-architecture.md
│   └── roadmap.md
├── pipeline/
│   ├── briefs/
│   ├── manifests/
│   └── templates/
├── scripts/
│   ├── comfyui/
│   ├── pipeline/
│   └── unity/
├── workflows/
│   └── comfyui/
├── assets/
│   ├── generated/
│   └── approved/
└── output/
```

## 为什么这样拆

- `brief` 稳定，便于策划和美术协作
- `workflow` 可替换，便于模型和节点流升级
- `manifest` 可追踪，便于复现和审核
- `assets/approved` 清晰，便于 Unity 只接最终资源

这会让项目从一开始就更像“生产管线”，而不是“试验脚本堆”。

