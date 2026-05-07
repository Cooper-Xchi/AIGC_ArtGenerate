# AIGC Art Generate

这是一个面向 Unity 美术资产生产的 AIGC 工作流工程。

项目目标不是只“生成一张图”，而是建立一条可复用的生产链路，把需求、提示词、ComfyUI 出图、人工筛选、后处理、Unity 导入和资产追踪串起来。

## 当前技术假设

- 本地已安装 `ComfyUI`
- 本地已有至少一个可用模型
- 第一阶段以 `2D Unity 美术资产` 为主
- 先做人可控的半自动流程，再逐步自动化

## 项目目标

- 统一资产需求输入格式
- 固定 `brief -> workflow -> output -> manifest` 主链路
- 支持批量生成、版本追踪和人工审核
- 为 Unity 导入保留元数据和自动配置能力
- 后续可扩展到自动切图、Atlas 分组、批处理导入

## 核心流程

1. `brief`
   用结构化需求单定义资产用途、风格、尺寸、背景和导入要求。
2. `prompt`
   把需求单映射成稳定提示词和负面提示词。
3. `workflow`
   选择 ComfyUI 工作流模板并注入参数。
4. `generate`
   调用本地 ComfyUI 批量生成候选资产。
5. `review`
   进行人工筛选，记录采用版本和修图意见。
6. `postprocess`
   做去背景、尺寸统一、切图和格式转换。
7. `import`
   将图片和元数据导入 Unity。
8. `track`
   保存模型、工作流、提示词、种子和审核记录。

## 项目结构

- `docs/`
  设计文档、架构说明、规划和规范。
- `config/`
  本地环境配置模板，例如 ComfyUI 地址、输出目录和默认模型。
- `pipeline/briefs/`
  资产需求输入。
- `pipeline/manifests/`
  资产生成与审核记录。
- `pipeline/templates/`
  需求单、产物清单和配置模板。
- `workflows/comfyui/`
  ComfyUI 工作流 JSON 模板，按资产类型拆分。
- `assets/generated/`
  原始生成结果。
- `assets/approved/`
  审核通过、准备给 Unity 使用的结果。
- `scripts/`
  后续用于连接 brief、ComfyUI、manifest 和导入处理的脚本。

## 建议阶段

### Phase 1

先打通最小链路：

`brief -> ComfyUI workflow -> output -> manifest`

推荐从 `道具 icon` 或 `场景小物件` 开始。

### Phase 2

增加：

- prompt 组装
- 结果归档
- 审核状态流转
- 基础后处理

### Phase 3

接入 Unity：

- Sprite 导入规则
- 命名校验
- Atlas 分组
- Editor 自动导入

## 关键文档

- 总体流程：[docs/workflow-overview.md](/Users/chenhongchi/Desktop/Github/AIGC_ArtGenerate/docs/workflow-overview.md)
- 项目架构：[docs/project-architecture.md](/Users/chenhongchi/Desktop/Github/AIGC_ArtGenerate/docs/project-architecture.md)
- 开发路线：[docs/roadmap.md](/Users/chenhongchi/Desktop/Github/AIGC_ArtGenerate/docs/roadmap.md)

## 下一步建议

仓库现在已经适合继续做两类工作：

1. 接入本地 ComfyUI
   先把工作流模板和本地配置约定下来。
2. 写最小脚本
   从 `brief` 生成一次任务描述，并落一份 `manifest`。

## 快速开始

直接运行：

```bash
./start
```

脚本会在终端里询问你：

- 要生成什么
- 属于 `icon / ui / 概念图 / 道具 / 角色 / 场景`
- 风格标签
- 分辨率
- 是否走快速测试模式

然后自动创建 brief、提交给 ComfyUI，并把结果收集到 `asset_output/` 下对应分类目录。
