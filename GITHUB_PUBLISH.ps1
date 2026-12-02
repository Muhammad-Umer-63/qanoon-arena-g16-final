[CmdletBinding()]
param([switch]$Stage, [string]$CleanRemoteUrl)
$ErrorActionPreference = 'Stop'
$allow = @(
  '.gitignore'
  'README.md'
  'requirements.txt'
  'requirements-train.txt'
  'MEMORY.md'
  'MODEL_CARD.md'
  'DEVIATIONS.md'
  'COLAB_STATUS.md'
  'PUBLIC_REPRODUCTION.md'
  'GITHUB_PUBLISH.ps1'
  'notebooks/finetune_qlora.ipynb'
  'notebooks/g16_training_procedure.ipynb'
  'report/section.tex'
  'report/effect_values.tex'
  'report/dashboard.png'
  'report/training_loss.png'
  'scripts/chat.py'
  'scripts/run_all.sh'
  'scripts/pre-push'
  'scripts/regression-course.yml'
  'agent/__init__.py'
  'agent/cite_check.py'
  'agent/graph.py'
  'agent/memory/__init__.py'
  'agent/memory/base.py'
  'agent/memory/m0_window.py'
  'agent/memory/m1_summary.py'
  'agent/memory/m2_facts.py'
  'agent/memory/m3_temporal.py'
  'harness/FORMAT.md'
  'harness/__init__.py'
  'harness/answer.py'
  'harness/backends.py'
  'harness/build_sft_data.py'
  'harness/common.py'
  'harness/config.yaml'
  'harness/evaluate.py'
  'harness/leakage_check.py'
  'harness/metrics.py'
  'harness/paper/section_template.tex'
  'harness/retriever.py'
  'harness/smoke.py'
  'harness/summarize.py'
  'harness/trace_export.py'
  'harness/tracing.py'
  'harness/validate_sessions.py'
  'tests/test_memory_and_citations.py'
)
$expectedOrigin = 'https://github.com/Muhammad-Umer-63/qanoon-arena.git'
$here = (Get-Item -LiteralPath $PSScriptRoot).FullName
$repo = git -C $here rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $repo).FullName -ne $here) {
    throw 'Run the script from the root of the G16 repository.'
}
Set-Location -LiteralPath $here
$branch = git branch --show-current
if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw 'Expected branch main.' }
$remote = git remote get-url origin
if ($LASTEXITCODE -ne 0) { throw 'Configure origin before continuing.' }
$expected = if ($CleanRemoteUrl) { $CleanRemoteUrl } else { $expectedOrigin }
if ($remote -ne $expected) { throw "origin mismatch. Found $remote" }
$prohibited = '^(harness/(corpus|data)/|results/|traces/|submission[^/]*/|review/|contrib/|adapters/|\.?venv/)|(^|/)(secret[^/]*|[^/]+\.(zip|safetensors|pt|bin|log)|\.env[^/]*|credentials[^/]*)$'
function Assert-Staged {
    $staged = @(git diff --cached --name-only)
    if ($LASTEXITCODE -ne 0) { throw 'Unable to inspect the staged diff.' }
    $bad = @($staged | Where-Object { $_ -match $prohibited -or $_ -notin $allow })
    if ($bad.Count) { throw "Outside the explicit allowlist in the index: $($bad -join ', ')" }
}
Assert-Staged
$tracked = @(git ls-files | Where-Object { $_ -match $prohibited })
$history = @(git log --all --format= --name-only | Where-Object { $_ -match $prohibited } | Sort-Object -Unique)
"Branch $branch, origin $remote"
if ($tracked.Count -or $history.Count) {
    Write-Warning "Restricted tracked paths or history detected. Use the clean source ZIP and a new repository."
    $history
    if ($Stage) { throw 'Staging blocked in a repository with restricted data history.' }
}
if ($Stage) {
    if (!$CleanRemoteUrl -or $CleanRemoteUrl -eq $expectedOrigin) { throw 'Supply the new clean repository URL.' }
    foreach ($p in $allow) { if (!(Test-Path -LiteralPath $p -PathType Leaf)) { throw "Missing allowlisted file $p" } }
    git add -- @allow
    if ($LASTEXITCODE -ne 0) { throw 'Selective staging failed.' }
    Assert-Staged
}
git --no-pager diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Staged diff check failed.' }
git --no-pager diff --cached --stat
git --no-pager diff --cached
