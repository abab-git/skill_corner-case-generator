# 与 Agent 配合使用 Corner Case Data Generator

这份指南适用于以下目标：你提供参考图和可选的 Markdown 说明，Agent 帮你整理难点、实现生成器，并最终交付一个经过冒烟测试的 Python、PowerShell 或 Bash 脚本。默认不会直接生成或交付批量图像与 GT。

## 1. 准备输入

首次使用时先准备本机配置：

```powershell
Copy-Item .env.example .env
```

编辑 `.env`：

```dotenv
CORNER_CASE_PARENT_DIR=D:/data/corner_case
CORNER_CASE_CONDA_ENV=corner-case-data-generator-mvp
```

`.env` 只保存本机路径和环境名，不提交 Git；分享技能时提交 `.env.example`，接收者复制后填写自己的路径。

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
- Page：A4 竖版，150 DPI
- Fill target：可用内容区的 82%-96%
- Difficulty placement：基于 seed 的受约束随机位置，覆盖页面上部、中部、下部

## Deliverable

- Type: python
- Entry point：`generate.py`
- Formats：png

## Exclusions

- 不复用参考图中的姓名、证件号、地址和签名。
````

完整格式见 [intake-format.md](intake-format.md)。

## 2. 发起任务

默认情况下，每次新增参考图或新增一组难点都建立独立的 case 目录。只有用户明确说“合并到已有项目”时，才复用旧目录。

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

Agent 应把信息分成两类：

- 你在 Brief 中明确给出的内容：视为权威约束；
- Agent 从参考图观察到的内容：只能作为候选项。

重点检查以下问题：

- 哪些结构才是真正的 corner case；
- 哪些值应该进入 GT；
- 哪些视觉字段必须排除；
- 动态行、动态列、嵌套结构应如何表达；
- 哪些变体必须被生成器覆盖；
- 需要 Python、PowerShell 还是 Bash 入口。

如果 Agent 的归一化结果正确，可以直接回复：

```text
确认 difficulty_spec、GT 结构和排除项，请继续实现 Python 生成器。
```

如果不正确，直接指出具体修改，不必重新描述全部需求：

```text
修改两点：
1. 页码不能进入 GT；
2. history 必须使用 [{date, value}]，不能使用两个平行数组。
其余内容确认。
```

## 4. Agent 实现生成器

默认推荐 Python。生成脚本应支持：

```text
generate.py --output-dir PATH [--count N] [--seed N] [--formats png,pdf] [--smoke-test]
```

脚本应保证：

- 同一个 canonical record 同时驱动渲染内容和 GT；
- 相同 seed 可重复得到相同数据；
- 默认输出符合 A4 纸张比例，通常使用 210×297 mm 的竖版页面；
- 正文尽可能填满可用内容区，避免无原因的大块留白，同时不能裁切或溢出；
- 困难结构的位置由 seed 决定并合理随机化，不应在所有样本中固定在同一区域；
- canonical 和 manifest 记录困难结构的归一化纵向位置及 `top`、`middle`、`bottom` 标签；
- GT 符合约定的 schema；
- 排除字段不会泄漏到 GT；
- 参考图中的隐私标识不会被复用；
- 缺少依赖或渲染器时给出清晰错误。

除非你明确要求，否则 Agent 不应运行 100–200 条正式生成任务。

## 5. 先保留 Review Preview，再检查冒烟测试

生成器实现后，先用最小代表性样本生成并保留 review 结果，不要把它放进 smoke-test 临时目录：

```powershell
.\scripts\run_with_env.ps1 generate.py --output-dir review/preview-output --count 4 --seed 20260730 --formats png,pdf
```

应在 `review/preview-report.json` 中记录命令、seed、覆盖的结构变体和视觉检查结果。`review/preview-output/` 是小规模验收证据，应保留在 case 中；它不等同于正式批量数据集。

## 6. 检查冒烟测试

Agent 应实际运行最终交付的脚本，而不只是做语法检查。标准测试命令类似：

```powershell
.\scripts\run_with_env.ps1 scripts/smoke_test_runner.py CASE/generate.py --workdir CASE --report CASE/smoke-test-report.json
```

冒烟测试应至少覆盖：

- 依赖导入；
- 最小 canonical record 生成；
- GT schema 校验；
- 固定 seed 的重复性；
- canonical-to-GT 对齐；
- 如果脚本负责渲染，至少完成一次真实渲染；
- 页面宽高比符合 A4 方向；
- 内容填充率达到配置目标，或有参考图驱动的明确例外；
- 冒烟样本至少出现两个不同的困难结构位置，review preview 覆盖上部、中部、下部；
- 位置标签与实际渲染坐标一致；
- 输出文件存在且非空。

测试产生的图像和 GT 位于临时目录，结束后应被清理。最终保留 `smoke-test-report.json`，其中应显示：

- `status` 为 `passed`；
- `returncode` 为 `0`；
- `temporary_output_cleaned` 为 `true`；
- 测试命令、运行时间和临时文件清单。

## 7. 验收最终成果

典型交付结构：

```text
case/
  intake.md
  references/
  case_spec.json
  difficulty_spec.json
  schema.json
  gt.example.json
  generator_config.json
  template/
  review/
    preview-output/
    preview-report.json
  generate.py
  smoke-test-report.json
```

验收时确认：

- 难点和 GT 与你的 Brief 一致；
- 生成器入口可以在目标环境运行；
- 命令行参数满足使用习惯；
- 冒烟测试真实通过；
- review 中保留最新代表性 preview，并完成视觉检查；
- 页面接近 A4 比例且内容充分占用整页；
- 困难结构在不同预览中出现在合理的不同位置，而不是固定模板槽位；
- 没有附带不需要的批量图像、PDF 或 GT；
- 临时测试数据已经清理。

## 8. 之后如何生成数据

收到脚本后，由你决定何时生成正式数据。例如：

```powershell
.\scripts\run_with_env.ps1 generate.py --output-dir output --count 150 --seed 20260730 --formats png,pdf
```

如果后续需要调整分布或新增结构变体，可以继续让 Agent 修改 `generator_config.json` 和生成脚本，并要求它重新执行冒烟测试。
