# Corner Case Data Generator Skill

该技能接受参考图、Markdown brief，或两者组合。默认成果是经过冒烟测试的 `generate.py`、`generate.ps1` 或 `generate.sh`，不会直接交付批量图像和 GT。默认页面采用 A4 比例、尽量填满可用内容区，并让困难结构以可复现的受约束随机方式出现在页面不同位置。

中文协作指南见 `references/quick-start-zh.md`，Markdown 输入格式见 `references/intake-format.md`。初始化案例：

```powershell
conda run --name corner-case-data-generator-mvp python scripts/init_case.py my-case ./cases/my-case --brief ./brief.md --reference ./reference.png
```

校验输入：

```powershell
conda run --name corner-case-data-generator-mvp python scripts/check_intake.py ./cases/my-case/intake.md
```

测试最终生成脚本：

```powershell
conda run --name corner-case-data-generator-mvp python scripts/smoke_test_runner.py ./cases/my-case/generate.py --workdir ./cases/my-case --report ./cases/my-case/smoke-test-report.json
```

冒烟输出位于临时目录，测试后自动清理；最终保留测试报告。只有用户明确要求数据集时，才进入预览、审批和批量生成流程。
