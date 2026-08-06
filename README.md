# Corner Case Data Generator Skill

该技能接受参考图、Markdown brief，或两者组合。默认成果是经过冒烟测试的 `generate.py`、`generate.ps1` 或 `generate.sh`，不会直接交付批量图像和 GT。默认页面采用 A4 比例、尽量填满可用内容区，并让困难结构以可复现的受约束随机方式出现在页面不同位置。

中文协作指南见 `references/quick-start-zh.md`，Markdown 输入格式见 `references/intake-format.md`。初始化案例：

```powershell
Copy-Item .env.example .env
# 编辑 .env 中的 CORNER_CASE_PARENT_DIR 和 CORNER_CASE_CONDA_ENV
.\scripts\run_with_env.ps1 scripts/init_case.py my-case --brief ./brief.md --reference ./reference.png
```

校验输入：

```powershell
.\scripts\run_with_env.ps1 scripts/check_intake.py ./cases/my-case/intake.md
```

如果参考图用红色矩形明确标出了重点内容，先提取高优先级区域和裁剪图：

```powershell
.\scripts\run_with_env.ps1 scripts/extract_priority_regions.py --image ./reference.png --output ./cases/my-case/priority-regions.proposed.json --crops-dir ./cases/my-case/review/priority-region-crops
```

检测结果只负责定位红框，默认状态为 `proposed`；应结合裁剪图和整页上下文确认字段、选项、选中值及困难结构。红框是用户标注，默认不会出现在生成文档或业务 GT 中。

测试最终生成脚本：

```powershell
.\scripts\run_with_env.ps1 scripts/smoke_test_runner.py ./cases/my-case/generate.py --workdir ./cases/my-case --report ./cases/my-case/smoke-test-report.json
```

冒烟输出位于临时目录，测试后自动清理；最终保留测试报告。只有用户明确要求数据集时，才进入预览、审批和批量生成流程。
