# 在这里剪片或维护工具

做一条片子时从 [SKILL.md](SKILL.md) 选方案。剪辑工程在创作者选择的目录中。仓库本身存放工具、可复用风格和示例。

- 作者原版的执行步骤在 [references/ORIGINAL_WORKFLOW.md](references/ORIGINAL_WORKFLOW.md)，当前设计与验收依据在 [references/requirements.md](references/requirements.md) 和 [references/qa-rubric.md](references/qa-rubric.md)。已有工程以其 `spec.py` 为准。
- 新风格先在独立目录实现，按 [references/creator-profiles.md](references/creator-profiles.md) 打包。共享脚本的默认值须兼容已有工程。改动默认行为时，用同一输入与上一个版本对照。
- 修改后运行 `python3 -m unittest discover -s tests` 和 `zsh scripts/setup.sh --check`。涉及生成器或音画处理时，再用一条有权使用的片段走实际构建或渲染。
- 示例使用可分发的素材或合成测试输入。原片、工程、凭据和用户自己的评论留在其工程内。
