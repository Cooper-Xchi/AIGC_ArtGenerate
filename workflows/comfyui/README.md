# Workflow 模板目录

这里存放从 ComfyUI 导出的 API workflow 模板。

## 使用方式

1. 在 ComfyUI 中调好一个稳定工作流
2. 导出 API JSON
3. 把固定值替换成占位符
4. 保存到这个目录
5. 用 `scripts/comfyui/render_workflow.py` 渲染

## 占位符示例

```json
{
  "3": {
    "inputs": {
      "ckpt_name": "{{checkpoint_name}}"
    },
    "class_type": "CheckpointLoaderSimple"
  },
  "6": {
    "inputs": {
      "text": "{{positive_prompt}}"
    },
    "class_type": "CLIPTextEncode"
  },
  "7": {
    "inputs": {
      "text": "{{negative_prompt}}"
    },
    "class_type": "CLIPTextEncode"
  },
  "8": {
    "inputs": {
      "seed": "{{seed}}",
      "steps": "{{steps}}",
      "cfg": "{{cfg}}",
      "sampler_name": "{{sampler}}",
      "scheduler": "{{scheduler}}"
    },
    "class_type": "KSampler"
  },
  "9": {
    "inputs": {
      "filename_prefix": "{{filename_prefix}}"
    },
    "class_type": "SaveImage"
  }
}
```

节点 id 只是示意，不要求和你的工作流一致。

