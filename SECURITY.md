# Reporting a security issue

Email [hello@fatcat.finance](mailto:hello@fatcat.finance) with the subject
`vlm-eval security report`. Keep sensitive details out of public issues and
pull requests.

Include the affected version or commit, operating system, Python version,
likely impact and a minimal synthetic reproduction when safe. If detailed
evidence is sensitive, send a short description first and ask to arrange a
suitable transfer method. Leave out secrets, personal records and raw reports.

Please indicate whether the issue also affects the
[latest stable release](https://github.com/piskooooo/vlm-eval/releases/latest)
if you already know. You can report issues on earlier releases without
reproducing them on a live service.

## Handling data

Use a fresh virtual environment and install this project from its GitHub
source or release files. Review prompts, images and embedded metadata before
calling a provider. Use trusted inputs for offline comparisons. Check exports
for identifying information before sharing them.
