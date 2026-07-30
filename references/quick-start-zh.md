# 与 Agent 配合使用 Corner Case Data Generator

这份指南适用于以下目标：你提供参考图和可选的 Markdown 说明，Agent 帮你整理难点、实现生成器，并最终交付一个经过冒烟测试的 Python、PowerShell 或 Bash 脚本。默认不会直接生成或交付批量图像与 GT。

## 1. 准备输入

最少提供以下一种材料：

- 一张或多张参考图；
- 一份 Corner Case Brief；
- 参考图和 Corner Case Brief。

建议同时提供参考图和 Brief。参考图负责说明视觉版式，Brief 负责说明真正需要解决的抽取难点。

Brief 使用固定的英文二级标题，正文可以全部使用中文。最小示例：

````markdown
# Corner Case Brief

## References

- `sample-1.png`：主参考图，包含动态列和跨行表头。

## Difficulties

- `dynamic-columns`：历史结果列的数量不固定。
  - Include：日期和值的对应关系
  - Exclude：医院名称、页码
  - Variations：0、1、2、3 个历史列
  - GT paths：`report.items[].history[]`

## GT Example

```json
{
  "report": {
    "items": [
      {
        "name": "示例项目",
        "history": [
          {"date": "2026-07-01", "value": "5.2"}
        ]
      }
    ]
  }
}
```

## Generator

- Count：150
- Seed：20260730
- Required variants：无历史列、多历史列、长文本换行
- Rendering：HTML/CSS 转 PNG

## Deliverable

- Type: python
- Entry point：`generate.py`
- Formats：png

## Exclusions

- 不复用参考图中的姓名、证件号、地址和签名。
````

完整格式见 [intake-format.md](intake-format.md)。

## 2. 发起任务

把材料放在同一个工作目录中，或直接在对话中附加文件。推荐使用下面的开场提示：

```text
请使用 corner-case-data-generator。

参考图和 brief 已附上。请以图片作为视觉依据，以 brief 作为难点、GT 和生成器约束的语义依据。

最终只交付一个 generate.py 和必要的配置、模板、smoke-test-report.json，不要直接生成完整数据集。请在 corner-case-data-generator-mvp Conda 环境中完成真实冒烟测试。
```

如果只有参考图，可以这样说：

```text
请使用 corner-case-data-generator 分析这些参考图。
先帮我起草 intake.proposed.md，把你观察到的难点明确标为“候选项”，等我确认后再实现生成器。
最终交付经过冒烟测试的 generate.py，不要生成完整数据集。
```

## 3. 与 Agent 确认难点

Agent 应把信息分��n4����k�w��l ensure_ascii=False, indent=2)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    raise SystemExit(0 if result["status"] == "valid" else 1)


if __name__ == "__main__":
    main()
