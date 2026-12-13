# Project-local skill reuse

EngOmar 0.5.1 discovers immediate `.agents/skills/<id>/SKILL.md` packages in the current Git project, including from a nested working directory. It indexes names only, maps conventional skill names to existing roles, and includes the enabled names in the principal's context and the native child task context. The agent loads relevant skills on demand via native Hermes skill_view (plain name, including native references). EngOmar does not bypass Hermes trust or quarantine. From the trusted repository run `hermes skills trust` once after reviewing its contents. Config can display local skill text only upon explicit user request; it is not a model-facing tool. Unknown names are available to the principal. No skill content or references are copied to the public EngOmar repository, plugin tree, or local database. Project skills remain read-only to the EngOmar integration, not a sandbox against other Hermes tools.

Inside the project:
```text
Config EngOmar
show skills
show agents
show skill project:solution-architect
disable skill project:solution-architect
enable skill project:solution-architect
done
Ask EngOmar
```
The examples require that the named skill exists in the project. Disable preferences are project scoped. The model loads only relevant skills; role suggestions are not an execution guarantee. Verify actual native skill_view and delegate_task receipts. New skills appear when the local project changes; no clone or external directory is needed. Preserve repository skill references, licensing and instructions. Do not move private skills into the public EngOmar repository.

## PowerShell commands

After a successful native update, explicitly import the reviewed module (example default Windows Hermes home):
```powershell
Import-Module "$env:LOCALAPPDATA\hermes\plugins\engomar\EngOmar.psm1" -NoClobber
Get-Command Install, Update
Update EngOmar
```
If a command already exists, use Install-EngOmar / Update-EngOmar instead. To persist, add the same Import-Module line to your PowerShell profile after reviewing it. No execution policy changes or automatic profile writes. Native commands remain the initial bootstrap. An install from owner/repo is correctly marked custom until a reviewed catalog listing is accepted.
